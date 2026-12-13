# Testkonzept SmartTerminal 3D-Print

Stand: 13.12.2026 · Geltungsbereich: `software/SmartTerminal_3D_Print` (Backend, UI, Device-Agent) und seine Anbindung an easyVerwaltung und PrusaLink.

## 1. Ziel und Grundsätze

Kein Release erreicht die Produktion (`10.30.0.66`), ohne dass jeder Aufruf, den das Terminal an easyVerwaltung schicken kann, vorher gegen die Testinstanz geprüft wurde. Das gilt für lesende und schreibende Aufrufe sowie für alle Fehler- und Grenzfälle.

1. **Vier Stufen, jede ist ein Gate.** Fällt eine Stufe aus, läuft die nächste nicht.
2. **Geschrieben wird nur auf der Testinstanz.** Gegen die Produktion laufen vor dem Release ausschließlich `health` und `metadata`. Das Testwerkzeug sichert das technisch ab, nicht nur per Absprache (Abschnitt 7).
3. **Übersprungen heißt nicht bestanden.** Ein Testfall, der mangels Testdaten nicht laufen kann, blockiert das Release.
4. **Reproduzierbar.** Jeder Lauf erzeugt einen Bericht mit Versionsstand (Git-SHA Terminal, Server-Version easyVerwaltung), Zeitstempel und Correlation-IDs.
5. **Keine Geheimnisse in Logs oder Berichten.** Tokens, PINs und vollständige Karten-UIDs werden nie ausgegeben.

### Ausgangslage (13.12.2026)

- Es gibt 8 Unit-Tests in `services/backend/tests/test_phase1.py`: Parser, Preislogik, JobStore, PrusaLink-Statusmapping, Cashbox-Provider. Für `ev_guard`, den Live-Provider und die Terminal-API existieren noch keine Tests.
- Der einzige CI-Workflow `smart-terminal-3dprint.yml` baut und verteilt Images, ist aber deaktiviert (`if: false`) und führt keine Tests aus.
- Manuell erfolgreich gegen .65 geprüft: health, metadata, authorize (`rfid`, `machine_session`, unbekannte Karte), charge 0,10 € mit Idempotenz-Retry, zweiter Charge auf eine verbrauchte Autorisierung (409), cancel, Stack-Login und -Abbruch mit `PAYMENT_MODE=live`.
- Gefunden: `/api/session/cancel` antwortet auch bei leerer oder unbekannter Session-ID mit `cancelled:true`. Das braucht einen Integrationstest, das Verhalten ist zu entscheiden.

## 2. Umgebungen

| Name | Adresse | Zweck | Schreiben erlaubt |
|---|---|---|---|
| Mock | im Backend (`PAYMENT_MODE=mock`) | Entwicklung, CI | ja (nur im Speicher) |
| Test | `http://10.30.0.65` = `easy-dev.freilab.de` | Integrations- und Abnahmetests | ja |
| Produktion | `10.30.0.66` | Betrieb | nur der Betrieb selbst, keine Tests |

Die Testinstanz muss vor Stufe 3 **denselben easyVerwaltung-Release** fahren wie die Produktion. Stufe 3 prüft das (Abschnitt 5.1).

## 3. Stufe 1: Während der Entwicklung (lokal und CI, offline)

Läuft bei jedem Push und jedem PR in GitHub Actions (`smart-terminal-3dprint.yml`) und lokal per `pytest`. Ohne Netzzugriff, Laufzeit unter 2 Minuten.

### 3.1 Unit-Tests

| Bereich | Was geprüft wird |
|---|---|
| `ev_guard` | Default `readonly=true`, Allowlist (`health`, `metadata`), Pfadnormalisierung (`/x/`, `?query`), Schalter `false`, Log enthält nur Payload-Keys |
| `EasyVerwaltungPaymentProvider` | Request-Aufbau je Aufruf (Pfad, Header `X-Service-Token`, `Idempotency-Key`, `X-Correlation-Id` ≤ 80 Zeichen, Body-Felder), Übersetzung jeder Server-Antwort in das Terminal-Format, Timeout/Netzfehler, nicht-JSON-Antworten, Kontierung (Sachkonto/Kostenstelle aus Konfiguration, Override pro Item) |
| Fehlerübersetzung | Jeder `error.code` aus `payment-service.md` (Tabelle in 3.3) ergibt einen definierten Terminal-Reason und eine definierte UI-Meldung |
| Parser `.gcode`/`.bgcode` | Gewicht, Zeit, Preis aus Referenzdateien je Druckermodell (MINI, MK3S, MK3.5, MK4, XL), kaputte/abgeschnittene Dateien, fehlende Felder → Fallback |
| Preislogik | Untergrenze pro Job, Mindestpreis/g, Fallback `filament_used_g × Preis/g`, Rundung auf ganze Cent, `amount == Σ totalPrice` |
| Konfiguration | Pflichtwerte bei `PAYMENT_MODE=live`, Fallback Payment- auf Maschinendienst, Produktions-Schutz (Abschnitt 7) |

Den HTTP-Verkehr ersetzen die Tests durch `httpx.MockTransport`. Die Antworten stammen wörtlich aus `payment-service.md` (Branch `test` des easyVerwaltung-Repos).

### 3.2 Integrationstests (Backend gegen Mock-Provider)

FastAPI-`TestClient`, alle Abläufe über die Terminal-API (`/api/...`), Drucker über `MockPrinterClient`:

- Slicer-Upload → Queue → Auswahl → Login per Karte → Charge → Übergabe an Drucker
- Abbruch durch Nutzer, Session-Timeout, Job-TTL (5 min) läuft ab
- Doppelklick bzw. Retry auf „Bezahlen“ bucht genau einmal (gleicher Idempotency-Key)
- Drucker nicht `IDLE`: Es wird nicht abgebucht
- Charge erfolgreich, Upload zum Drucker scheitert: Der Fall wird protokolliert und als Fehldruck mit Nachdruck-Option markiert
- Vereinsdruck und „Bereits bezahlt“ (PIN-Pfade)
- Cashbox-Modus unverändert lauffähig

### 3.3 Vertragstest gegen die Doku

Ein Test liest die Fehlertabelle aus `payment-service.md` und prüft, dass der Provider jeden dort genannten Code kennt. Ändert easyVerwaltung die Doku, schlägt der Test an. Die Doku-Datei wird dafür mit festem Commit-SHA ins Testverzeichnis übernommen und bei jedem easyVerwaltung-Release aktualisiert.

**Gate Stufe 1:** alle Tests grün, Coverage für `payment/`, `ev_guard.py` und `jobs/parser.py` mindestens 90 %.

## 4. Stufe 2: Gegen die Testinstanz .65

Werkzeug: `tools/ev_contract_suite.py` (neu). Es läuft vom Mac oder vom Terminal-Pi im VPN und nutzt den echten Provider-Code, keine eigene HTTP-Implementierung. Laufzeit etwa 8 Minuten, davon 5 Minuten Warten auf eine ablaufende Autorisierung.

### 4.1 Testdaten auf .65

| Objekt | Zweck | Stand |
|---|---|---|
| Maschinendienst `svc_inst_006` „3D-Druck-Terminal-Test“ | health/metadata, `machine_session` | vorhanden |
| Payment-Dienst `svc_inst_007` „3D-Druck-Terminal-Abrechnung“, referenziert `svc_inst_006` | alle Payment-Aufrufe | vorhanden |
| Karte A `CARD-6016` (Brigitta Farnstein), Guthaben ≥ 20 € | Normalfall | vorhanden (38,90 €) |
| Karte B `CARD-6035` (Anselm Farnstein), Saldo −22,80 € | authorize gelingt (geprüft 13.12.), `INSUFFICIENT_BALANCE` erst beim Charge über das Minuslimit hinaus; Anzeige negativer Saldo | vorhanden |
| Karte C mit gesetzter PIN | `rfid_pin`, `PIN_INVALID`, Sperre | **fehlt, ausgenommen** (A06, A07, A09 vorerst übersprungen; siehe Hinweis unten) |
| Karte D `CARD-7021` (Anselm Farnstein), widerrufen | `RFID_INACTIVE` | vorhanden |
| Karte D2 `CARD-6044` (Emil Wolkenstein), Mitgliedschaft beendet | `RFID_INACTIVE` (geprüft 13.12.: Kartenablauf folgt dem Mitglied) | vorhanden |
| Mitglied E inaktiv, Karte noch aktiv | `USER_INACTIVE` | **fehlt** (über beendete Mitgliedschaft nicht erreichbar) |
| Karte F eines Zugangsprofils | `ACCESS_PROFILE_NOT_ALLOWED` | **fehlt** |
| Deaktivierter Dienst `svc_inst_008` (Maschinenzugang), Token in `config/testdata.env` | health `inactive_service_instance`, metadata `403 service_inactive` (geprüft 13.12.) | vorhanden |
| Maschinendienst `svc_inst_006` verlangt Einweisung „3D Printer Basic“ | `machine/login` → `QUALIFICATION_MISSING` | aktiv. `CARD-6016` und `CARD-6035` haben die Einweisung (6016 seit 13.12., Normalfall im Stack geprüft). Ohne Einweisung: `CARD-6057` (Maximilian Rabenwiese) für Q02/Q03 |
| Widerrufenes Token des Payment-Dienstes | `service_token_revoked` | **fehlt** |
| Sachkonto 4100, Kostenstellen laut metadata, ein stillgelegtes Konto | Kontierung | teilweise |

**Hinweis PIN-Fälle:** Das Terminal nutzt `rfid_pin` für „Vereinsdruck“ und „Bereits bezahlt“. Solange A06, A07 und A09 übersprungen sind, sind diese beiden Pfade gegen den echten Server ungetestet. Abweichend von Grundsatz 3 dürfen sie nur dann ein Release nicht blockieren, wenn beide Funktionen im Release abgeschaltet sind. Ein Schalter dafür fehlt noch und ist einzubauen.

Guthaben aufladen erfolgt nur über die easyVerwaltung-Oberfläche. Die Suite prüft vor dem Lauf, ob Karte A genug Guthaben hat, und bricht sonst mit klarer Meldung ab.

### 4.2 Testfälle

**Vertrauen und Konfiguration**

| # | Fall | Erwartung |
|---|---|---|
| T01 | health, gültiges Token | 200, `active:true`, `service_token_accepted` |
| T02 | health ohne Token | 401 `authentication_required` |
| T03 | health, falsches Token | 200, `unknown_service_token` |
| T04 | health, `serviceId` gehört nicht zum Token | `service_id_mismatch` |
| T05 | metadata | 200, Typ `svc_type_payment`, `machineServices` enthält `svc_inst_006`, Konto 4100 existiert |
| T06 | metadata ohne `serviceId` | 400 `invalid_query_parameter` |
| T07 | authorize mit Token des Maschinendienstes | 403 `service_type_mismatch` |
| T08 | authorize mit widerrufenem Token / inaktivem Dienst | 401 `service_token_revoked` / 403 `service_inactive` |
| T09 | Service-Aufruf per HTTPS mit Zertifikatsprüfung | dokumentiert das aktuelle TLS-Verhalten; schlägt fehl, solange das Zertifikat nicht passt |

**Autorisierung**

| # | Fall | Erwartung |
|---|---|---|
| A01 | `rfid`, Karte A | `authorized:true`, Nutzer und Saldo plausibel, `expiresInSeconds` 300 |
| A02 | unbekannte Karte | `RFID_NOT_FOUND` |
| A03 | Karte D | `RFID_INACTIVE` |
| A04 | Mitglied E | `USER_INACTIVE` |
| A05 | Karte F | `ACCESS_PROFILE_NOT_ALLOWED` |
| A06 | `rfid_pin` richtige PIN, Karte C | `authorized:true` |
| A07 | `rfid_pin` falsche PIN | `PIN_INVALID` |
| A08 | `rfid_pin` Karte ohne PIN (A) | `PIN_NOT_CONFIGURED` |
| A09 | 5× falsche PIN, danach richtige | `CREDENTIAL_LOCKED`; Hinweis: Karte C ist danach 15 min gesperrt, deshalb läuft der Fall als letzter |
| A10 | `machine_session` ohne Login | `no_user` / `NO_ACTIVE_USER` |
| A11 | `rfid` ohne `rfid`, `rfid_pin` ohne PIN, unbekannter Modus | 400 `rfid_required` / `pin_required` / `payment_authorization_mode_invalid` |
| A12 | Kleinschreibung bzw. Leerzeichen in der UID | Verhalten dokumentiert, Terminal normalisiert |

**Einweisung (Maschinendienst `svc_inst_006`)**

| # | Fall | Erwartung |
|---|---|---|
| Q01 | `machine/login` single, Karte mit „3D Printer Basic“ | `authorized:true` |
| Q02 | `machine/login` single, Karte ohne Einweisung | `authorized:false`, `QUALIFICATION_MISSING`; Terminal bucht nicht ab und zeigt „Einweisung fehlt“ |
| Q03 | Payment-`authorize` mit Karte ohne Einweisung | `authorized:true` (geprüft 13.12.): Der Payment-Dienst prüft die Einweisung nicht |
| Q05 | `machine/login` mit inaktiver/widerrufener Karte | `RFID_NOT_FOUND` (andere Reason als bei Payment: `RFID_INACTIVE`) |
| Q06 | Jeder `machine/login` legt eine Session an | Terminal nutzt Modus `single`; keine offenen Heartbeat-Sessions nach dem Test |
| Q04 | Einweisungsdienst nicht erreichbar | Terminal bucht nicht ab (fail-closed) |

**Abbuchung**

| # | Fall | Erwartung |
|---|---|---|
| C01 | 1 Item, Default-Kontierung | `paid:true`, Saldo sinkt exakt um den Betrag |
| C02 | Sachkonto 4100 aus Konfiguration | `paid:true`, Buchung in easyVerwaltung auf 4100 (Prüfung über Admin-Export oder Sichtprüfung) |
| C03 | Gleicher Key, gleicher Body (Retry) | identische Antwort, kein zweiter Abzug |
| C04 | Gleicher Key, anderer Body | 409 `idempotency_payload_mismatch` |
| C05 | Neuer Key, verbrauchte Autorisierung | 409 `payment_authorization_consumed` |
| C06 | Charge nach cancel | 409 `payment_authorization_cancelled` |
| C07 | Charge nach 301 s | 409 `payment_authorization_expired` |
| C08 | Karte B, Betrag > Saldo | `paid:false`, `INSUFFICIENT_BALANCE`, Autorisierung bleibt nutzbar |
| C09 | `amount` ≠ Σ `totalPrice` / `totalPrice` ≠ qty × unitPrice | 400 `amount_total_mismatch` / `item_total_mismatch` |
| C10 | `amount` 0 oder negativ, Währung ≠ EUR, leere Items | 400 `amount_invalid` / `currency_invalid` / `items_invalid` |
| C11 | ohne `Idempotency-Key` | 400 `idempotency_key_missing` |
| C12 | unbekanntes bzw. stillgelegtes Sachkonto | 400 `general_ledger_account_invalid` |
| C13 | unbekannte Kostenstelle | 400 `cost_center_invalid` |
| C14 | unbekannte Autorisierung | 404 `payment_authorization_not_found` |
| C15 | Netzabbruch simuliert (Timeout nach dem Senden), Retry mit gleichem Key | genau eine Buchung |
| C16 | Größter realistischer Druck (z. B. XL, 2 kg Filament) | Betrag korrekt, keine Ganzzahl-Überläufe, Namen ≤ Feldgrenzen |
| C17 | Sonderzeichen und Umlaute im Dateinamen (`3D-Druck: Halterung Ø 25 mm „final“.gcode`) | `paid:true`, Text unverändert |

**Stornierung**

| # | Fall | Erwartung |
|---|---|---|
| X01 | Cancel einer offenen Autorisierung | `cancelled:true` |
| X02 | Cancel zweimal | zweimal `cancelled:true` |
| X03 | Cancel nach Charge | 409 `payment_authorization_consumed` |
| X04 | Cancel unbekannter ID | 404 `payment_authorization_not_found` |

**Robustheit**

| # | Fall | Erwartung |
|---|---|---|
| R01 | Server nicht erreichbar (falsche IP) | Terminal zeigt „Abrechnung nicht verfügbar“, kein Druck, kein Absturz |
| R02 | Langsame Antwort > Timeout | wie R01, Retry nur mit gleichem Key |
| R03 | 10 parallele Authorize-Aufrufe | alle beantwortet, keine 5xx |

### 4.3 End-to-End mit echtem Stack (.65)

Docker-Stack mit `PAYMENT_MODE=live`, `PRINTER_MODE=live` gegen einen Testdrucker (Prusa MINI), Testdatei ≤ 1 g:

1. PrusaSlicer-Upload an `:8101` → Job erscheint im Terminal mit korrektem Preis
2. Login Karte A → Anzeige Name und Saldo → Bezahlen → Saldo in easyVerwaltung sinkt um den angezeigten Betrag
3. Datei landet auf dem Drucker. Der Druckstart wird einmal pro Release echt ausgeführt (Testobjekt, unter Aufsicht).
4. Abbruch-Pfad: Login → Abbrechen → in easyVerwaltung keine Buchung, Autorisierung storniert
5. Drucker belegt → kein Abzug
6. Neustart des Backends während einer offenen Session → keine verwaisten Buchungen
7. Prüfung der Logs auf Tokens, PINs und volle UIDs (automatischer Grep)

**Gate Stufe 2:** alle Fälle T, A, C, X, R grün, 4.3 vollständig abgehakt, Bericht abgelegt unter `test-reports/<datum>-<sha>.md`.

## 5. Stufe 3: Pre-Deployment (Release-Gate vor .66)

Werkzeug: `tools/release_gate.py`. Es führt Folgendes in dieser Reihenfolge aus und bricht beim ersten Fehler ab.

### 5.1 Voraussetzungen

- Stufe 1 grün für genau diesen Git-SHA (CI-Status per GitHub-API)
- Stufe 2 grün für genau diesen SHA, Bericht nicht älter als 24 h
- easyVerwaltung-Version auf .65 und .66 identisch (aus dem `metadata`- bzw. Versions-Endpoint, sonst manuell bestätigen)
- `terminal.env` für Produktion vollständig: URL zeigt auf .66, Payment-Service-ID und Token gesetzt, `EASYVERWALTUNG_READONLY=false`, `DEV_UI_TOOLS=false`, `HARDWARE_MODE=pi`, keine Mock-Modi

### 5.2 Lesende Prüfung gegen .66

| # | Fall | Erwartung |
|---|---|---|
| P01 | health mit Produktions-Token | `active:true`, richtige `serviceId`, `serviceName` passt |
| P02 | metadata | Typ Payment, referenzierter Maschinendienst aktiv, Sachkonto 4100 und Default-Kostenstelle existieren |
| P03 | Vergleich mit .65 | gleiche Feldstruktur der metadata-Antwort (Schema-Diff), gleiche Fehlercodes auf einen absichtlich unvollständigen Request (z. B. metadata ohne `serviceId` → 400) |
| P04 | TLS | dokumentiert, ob HTTPS mit gültigem Zertifikat möglich ist; Release-Blocker, sobald entschieden ist, dass die Produktion HTTPS nutzt |

Ein unvollständiger Request wie in P03 erzeugt serverseitig nichts. Er gilt als lesend und ist als einzige Ausnahme von „nur health/metadata“ erlaubt.

### 5.3 Freigabe

Das Gate erzeugt einen Freigabebericht. Ein Mensch (Marius oder Vertretung) bestätigt das Deployment ausdrücklich. Ohne diese Bestätigung kein Rollout.

## 6. Stufe 4: Nach dem Deployment

**Smoke direkt nach Rollout (≤ 10 min):**
- Terminal-Health `/api/health`, UI erreichbar, Kiosk startet
- Admin „Verbindung testen“ zeigt „Verbunden: 3D-Druck-Terminal-Abrechnung (active)“
- Erster echter Druck unter Aufsicht: Saldo-Änderung in easyVerwaltung entspricht dem angezeigten Preis, Buchung auf 4100

**Monitoring in den ersten 7 Tagen:**
- Täglicher Abgleich Terminal-Log (SQLite-Audit) gegen easyVerwaltung-Buchungen: gleiche Anzahl, gleiche Summe
- Warnung bei jedem 4xx/5xx von easyVerwaltung und bei `paid:false` außer `INSUFFICIENT_BALANCE`

### 6.1 Rollback-Kriterien

Sofort auf die vorige Version bzw. `PAYMENT_MODE=cashbox` zurück, wenn eines davon eintritt:
- eine Doppelbuchung oder Buchung ohne Druck
- ein Druck ohne Buchung (außer Vereinsdruck und „Bereits bezahlt“)
- Abweichung zwischen angezeigtem und gebuchtem Betrag
- easyVerwaltung nicht erreichbar länger als 15 min im Betrieb
- jede 5xx-Antwort bei Charge

Der Rollback auf `cashbox` braucht nur eine Zeile in `terminal.env` und einen Neustart. Das ist vor jedem Release einmal auf .65 zu üben.

## 7. Schutz gegen Schreiben auf die Produktion

1. **Testwerkzeuge kennen die Produktion.** `ev_contract_suite.py` und `release_gate.py` enthalten eine Sperrliste (`10.30.0.66`, Produktions-Hostname). Schreibende Testfälle verweigern den Start, wenn die Ziel-URL auf diese Liste auflöst; die Prüfung geschieht nach DNS-Auflösung, damit ein Alias nicht durchrutscht.
2. **Positive Allowlist für Schreibtests.** Schreibende Fälle laufen nur, wenn die Ziel-URL auf `10.30.0.65` bzw. `easy-dev.freilab.de` auflöst und metadata den Payment-Dienst „3D-Druck-Terminal-Abrechnung“ meldet.
3. **Getrennte Tokens.** Produktions-Tokens liegen nur auf dem Terminal-Pi bzw. im Secret-Store, nie auf Entwicklungsrechnern, nie im Repo. Testtokens sind keine Produktionstokens.
4. **Guardrail im Terminal.** `EASYVERWALTUNG_READONLY` ist im Code standardmäßig `true`. Nur die Produktions-`terminal.env` setzt `false`, und das Release-Gate prüft genau diesen Wert.
5. **Kein Testkarten-Hardcode.** Testkarten stehen in einer separaten Datei `config/testdata.env` (gitignored), die auf dem Produktions-Pi nicht existiert.

## 8. Rollen und Ablauf pro Release

1. Entwicklung, PR → Stufe 1 automatisch
2. Merge in `main` → Stufe 2 manuell oder per self-hosted Runner im VPN
3. Release-Kandidat taggen → Stufe 3 (`release_gate.py`) → Freigabe durch Marius
4. OTA-Rollout → Stufe 4, Rollback-Kriterien überwachen

## 9. Offene Punkte

- Einweisungsprüfung: seit 13.12. eingebaut. Nach dem Payment-`authorize` ruft das Terminal `machine/login` (single) am Maschinendienst auf und setzt `approved`, fail-closed. Gegen .65 geprüft: 6016 → nicht freigegeben, 6035 → freigegeben. Q01–Q06 gehören fest in Stufe 2.

- Testdaten B bis F, inaktiver Dienst und widerrufenes Token auf .65 anlegen
- TLS: Zertifikat der Testinstanz lautet nur auf `172.18.0.2`. Für die Produktion klären, ob HTTPS mit passendem Zertifikat kommt; dann im Provider Zertifikatsprüfung bzw. Pinning
- `/api/service/machine/power` existiert in easyVerwaltung nicht. Bis zur Klärung bleibt `POWER_MODE=mock`, die Funktion ist nicht Teil des Release-Umfangs
- Einweisungsstatus (`approved`) und Transaktionsliste liefert die echte API nicht. Entscheidung nötig, ob das Terminal darauf verzichtet oder ob easyVerwaltung es ergänzt
- Self-hosted Runner im VPN für Stufe 2 in CI (optional, sonst manueller Lauf mit Bericht)
- Klären, ob die RFID_BOX-Firmware, die auf .66 zeigt, absichtlich produktiv läuft
