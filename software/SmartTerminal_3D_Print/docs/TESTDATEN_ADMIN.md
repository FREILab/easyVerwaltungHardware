# Testdaten für das 3D-Druck-Terminal auf easy-dev (10.30.0.65)

Diese Daten braucht das SmartTerminal 3D-Print für automatisierte Tests gegen die Testinstanz. Bitte nur auf **easy-dev (10.30.0.65)** anlegen, **nicht auf der Produktion**.

Alle Testmitglieder haben den Nachnamen **„Test“**, der Vorname benennt die Rolle. Sie dienen ausschließlich den Terminal-Tests und dürfen nicht für andere Zwecke geändert werden. Die PINs sind reine Test-PINs und gelten nur auf easy-dev.

## 1. Testmitglieder (4) und ein Zugangsprofil

| Nr | Vorname | Nachname | Konto / Mitgliedschaft | Karten | PIN | Guthaben | Negativsaldo beim Mitglied | Einweisungen |
|---|---|---|---|---|---|---|---|---|
| T1 | Jürgen-Normalfall | Test | aktiv / aktiv | **Karte A** aktiv, ohne Ablauf; **Karte B** widerrufen | **4711** | 50,00 € | erlaubt | **3D Printer Basic: ja** |
| T2 | OhneEinweisung | Test | aktiv / aktiv | 1 Karte, aktiv | **1234** | 20,00 € | erlaubt | **3D Printer Basic: nein** (keine Einweisung) |
| T3 | WenigGuthaben | Test | aktiv / aktiv | 1 Karte, aktiv | **keine PIN** | **1,00 €** | **abgeschaltet** | **3D Printer Basic: ja** |
| T4 | KontoInaktiv | Test | **Konto deaktiviert** / Mitgliedschaft aktiv (nicht beendet) | 1 Karte, aktiv, ohne Ablauf | keine PIN | 10,00 € | erlaubt | **3D Printer Basic: ja** |
| T5 | Zugangsprofil | Test | Zugangsprofil, kein Mitglied | 1 Karte, aktiv | – | – | – | – |

Bitte die **Kartennummern** (T1 Karte A und B, T2 bis T5) an Marius zurückmelden.

## 2. Warum genau diese fünf

Ein Testmitglied trägt so viele Fälle, wie sich gegenseitig nicht stören. Getrennt ist nur, was sich ausschließt.

| Nr | Fälle | Warum ein eigenes Mitglied |
|---|---|---|
| T1 | Normalfall (anmelden, bezahlen, drucken), Anmeldung mit PIN, einmal falsche PIN, Umlaute in der Anzeige; mit Karte B: widerrufene Karte | Der Normalfall braucht Einweisung und viel Guthaben. Eine widerrufene Zweitkarte stört die aktive Karte nicht. |
| T2 | Einweisung fehlt; Kartensperre nach 5 falschen PINs | Fehlende Einweisung schließt den Normalfall aus. Die Sperre gilt nur für PIN-Anmeldungen, nicht für die Einweisungsprüfung per Karte, und kann deshalb hier mitlaufen, ohne T1 zu blockieren. |
| T3 | Guthaben reicht nicht; „PIN nicht eingerichtet“ | Wenig Guthaben ohne Minus-Spielraum schließt den Normalfall aus. Ein Mitglied ohne PIN wird ohnehin gebraucht. |
| T4 | Konto inaktiv bei gültiger Karte | Ein deaktiviertes Konto lässt sich mit keinem anderen Fall kombinieren. |
| T5 | Zugangsprofil darf nicht bezahlen | Das ist kein Mitglied, sondern ein eigener Objekttyp. |

Bewusst weggelassen, weil das Terminal sie genauso behandelt wie einen Fall oben: abgelaufene Karte und beendete Mitgliedschaft (gleiche Antwort wie die widerrufene Karte), Abbuchung am Minuslimit (gleiche Antwort wie „Guthaben reicht nicht“), widerrufenes Token und inaktiver Zahlungsdienst (testbar mit einem ungültigen Token und dem bestehenden inaktiven Dienst `svc_inst_008`), stillgelegte Sachkonten (testbar mit einer nicht existierenden Kontonummer).

## 3. Vorhandene Dienste und Finanzen (nichts neu anzulegen)

| Was | Stand |
|---|---|
| 3D-Druck-Terminal-Test (`svc_inst_006`), Maschinenzugang, aktiv, Voraussetzung „3D Printer Basic“ | vorhanden |
| 3D-Druck-Terminal-Abrechnung (`svc_inst_007`), Zahlungsdienst, aktiv, referenziert `svc_inst_006` | vorhanden |
| Deaktivierter-Dienst-Test-Maschinenzugang (`svc_inst_008`), inaktiv | vorhanden |
| Sachkonto 4100 „Materialverkauf“; Defaults 4000 / 100 | vorhanden |

`svc_inst_006` und `svc_inst_007` bitte nicht ändern und ihre Tokens nicht rotieren.

## 4. Schutz vor Löschung

Mitglieder kommen aus EasyVerein. Das Reset-Werkzeug `easyverein_demo_setup.py` löscht beim Zurücksetzen alle Mitglieder außer denen in `PROTECTED_EMAILS`. Bitte T1 bis T4 mit eigenen Adressen anlegen, z. B. `terminal-test+t1@freilab.de`, und sie schützen, entweder über diese Liste oder über einen anderen Mechanismus, den ihr nutzt.

## 5. Bitte zusätzlich mitteilen

1. Läuft easy-dev mit **derselben easyVerwaltung-Version** wie die Produktion?
2. Kommt für die Produktion **HTTPS mit gültigem Zertifikat**? Das Zertifikat von easy-dev lautet nur auf die interne Docker-IP 172.18.0.2.
3. Wird easy-dev regelmäßig zurückgesetzt? Wenn ja, wann?

---
*Bis zur Anlage nutzen die Tests vorhandene Karten von easy-dev: CARD-6016 (Normalfall), CARD-6035, CARD-7021 (widerrufen), CARD-6044, CARD-6057 (ohne Einweisung). Danach werden sie nicht mehr verwendet.*
