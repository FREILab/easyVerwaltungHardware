# Machine Node / RFID_BOX

> **Sicherheit geht vor Kosten, Baugröße und Bauteilzahl.** Das Gerät
> schaltet Netzspannung in einer Werkstatt, in der ungeschulte Personen
> daneben stehen. Wo Ziele kollidieren, gewinnt die Sicherheit.
>
> Vier Festlegungen sind bindend und werden nicht aufgeweicht:
>
> - Die Barriere Netz ↔ SELV beträgt **8 mm Luft- und Kriechstrecke** und
>   wird nicht auf den Normwert von 5 mm reduziert. Maßgeblich sind die
>   Bauteile, die sie queren, nicht das Minimum der Norm.
> - Bauteile über der Barriere brauchen **verstärkte oder doppelte
>   Isolierung** bei 250 V Arbeitsspannung. Eine hohe Prüfspannung in kV
>   allein genügt nicht — sie sagt über die Isolationsklasse nichts aus.
> - **Ein Einzelfehler darf nicht nach außen wirken.** Neue Schaltungsteile
>   werden gegen die [FMEA](FMEA.md) geprüft, bevor sie ins Layout gehen.
> - **Beim geöffneten Gerät ist nichts Netzführendes berührbar.** Feste
>   Abdeckplatten über dem I/O-Board geben nur die Feldterminals und den
>   Sicherungshalter frei. Das RFID-Board führt kein 230 V und darf
>   angefasst werden.
>
> Breiten, Abstände und Domänen stehen in
> [Layoutregeln.md](Layoutregeln.md), die Anforderungen in
> [Anforderungen.md](Anforderungen.md). Wo das Gerät teuer ist und was eine
> Alternative kosten würde, führt [Kostenoptimierung.md](Kostenoptimierung.md)
> mit — keine der Positionen dort hebt eine der vier Festlegungen auf.
> Material- und Leiterplattenkosten je Board stehen in [Kosten.md](Kosten.md).

## Einleitung

Dies ist der **RFID Node**: ein kompaktes Steuergerät, das elektrische
Geräte und Maschinen in der Werkstatt (z.B. Standfräse, Drehmaschine, FKS)
per RFID-Karte freischaltet. Er prüft die Karte einer Nutzerin oder eines
Nutzers gegen easyVerwaltung, gibt bei gültiger Berechtigung die Maschine
frei und schaltet sie beim Stopp oder bei Kartenentzug wieder ab.

Technisch besteht der Node aus zwei Platinen — I/O-Board mit Netzteil und
Schaltausgang, RFID-Board mit Controller, Bedienoberfläche und
RFID-Frontend — ergänzt um optionale Erweiterungsboards für Maschinen mit
zusätzlichem Bedarf.

## Aufbau

Das Gehäuse ist 3D-gedruckt und staubdicht ausgeführt. Display und
LED-Streifen sind von aussen sichtbar und durch eine Plexiglasscheibe
geschützt; der Streifen selbst sitzt innerhalb des Gehäuses. Der Stopp-Knopf
ist von aussen erreichbar.

Das Display sitzt nicht auf der Platine, sondern in einem eigenen
3D-gedruckten Träger, der von innen hinter die Plexiglasscheibe geklippt
wird. Die Verbindung zum RFID-Board läuft über das FPC des Displays.

Die Mechanik — Gehäuse, Display-Träger, Abdeckplatten — lebt in Fusion, nicht
in diesem Repo. Von dort kommen auch die Platinenumrisse als DXF
(`PCB_outline/`).

Die beiden Platinen sitzen in verschiedenen Gehäusehälften: das
**RFID-Board am Deckel**, das **I/O-Board an der unteren Schale**. Verbunden
werden sie über ein **Kabel** — für einen Board-to-Board-Stecker ist der
Abstand zu groß. Der Deckel hängt beim Öffnen damit am Kabel.

Alle Kabel werden einseitig über Kabeldurchführungen ins Gehäuse geführt,
von links nach rechts: Netz-Eingang 230 V, Schaltausgang (geschaltete 230 V
oder Steuerleitung für ein externes Schütz), optionale Notaus-Schleife,
optionales Extension-I/O. Nicht verwendete Durchführungen werden
verschlossen.

### Berührschutz

Das Gerät wird im Servicefall geöffnet, während es unter Umständen noch am
Netz hängt. Deshalb:

- Über dem I/O-Board sitzen **fest installierte, 3D-gedruckte
  Abdeckplatten**. Sie geben nur die Feldterminals und den Sicherungshalter
  frei — beide sind berührsichere Bauformen (WAGO Hebelklemme, WR-FSH mit
  Shocksafe PC2/IP20). Alles andere Netzführende bleibt abgedeckt.
- Die Platten sind kein Deckel, der beim Öffnen mitkommt: sie bleiben am
  Board bzw. am Gehäuseunterteil und lassen sich nur mit Werkzeug lösen.
- **Das RFID-Board führt kein 230 V** und darf im geöffneten Zustand
  berührt werden. Das ist eine bindende Randbedingung — es darf kein
  netzführendes Netz auf dieses Board wandern.

Alle Boards werden **lackiert**, damit Sägemehl und Feuchtigkeit über die
Lebensdauer keine Kriechpfade bilden. Vom Lack ausgenommen bleiben
Feldterminals, Sicherungskontakte und die Steckverbinder. Der Lack
ersetzt keine Abstände: Kriech- und Luftstrecken werden bemessen, als wäre
kein Lack vorhanden.

## Elektronik

Zwei Leiterplatten, in verschiedenen Gehäusehälften:

- **RFID-Board (im Deckel):** ESP32-S3, NFC-Controller CLRC663 mit der
  RFID-Antenne, Display, LED-Streifen, Buzzer, Stopp-Taster und eine
  USB-C-Buchse für Erstprogrammierung und Debug. MCU- und RFID-Teil lagen früher getrennt
  und sind zusammengelegt.
- **I/O-Board (in der unteren Schale):** 230-V-Netz, Schaltausgang und die
  Extension-Header.
  Hiervon gibt es **zwei getrennte Boards mit eigenem Layout**, von denen
  pro Gerät genau eines bestückt wird:
  - **I/O-Board 230V** — Lastrelais und Lastmessung zum direkten Schalten
    von Lasten bis 8 A.
  - **I/O-Board 24V** — potentialfreier Kontakt für ein externes Schütz.
    Ohne Lastpfad und Lastmessung, dadurch deutlich einfacher und ohne
    Bedarf an 70 µm Kupfer.

  Beide haben denselben Formfaktor und denselben Kabelstecker zum
  RFID-Board.

Dazu kommen zwei optionale, steckbare Erweiterungsboards auf dem I/O-Board:

- **Extension Board:** generisches Zusatzboard mit zwei Bestückvarianten —
  **NAMUR** (zwei optoisolierte Ausgänge, ein galvanisch getrennter Eingang)
  oder **Digital-I/O** (noch nicht spezifiziert). Ein Node trägt höchstens
  eine Variante.
- **E-Stop Extension Board:** Relais (24 V / 100 mA), dessen Kontakt in die
  Notaus-/Interlock-Schleife oder Bremsversorgung der Maschine eingeschleift
  wird. Fail-safe: stromlos = Schleife unterbrochen. Es öffnet bei Stopp
  oder Kartenentzug sofort, während die Hauptversorgung erst nach der
  Nachlaufzeit trennt.

## Energieversorgung

Die gesamte Versorgung kommt aus dem Netz-Eingang 230 V auf dem I/O-Board
und teilt sich dort in zwei Pfade:

- **Lastpfad (nur I/O-Board 230V):** Netz-Eingang → Ausgangssicherung (F300)
  → Lastrelais (K300) → Schaltausgang. Der Shunt (R307) liegt im
  **N-Rückweg vor dem Relais**, damit die Messung unabhängig vom
  Schaltzustand betriebsbereit bleibt. K300 trennt L und N gemeinsam, weil
  die N/L-Zuordnung an der Werkstatt-Steckdose nicht garantiert eindeutig
  ist.
- **Steuerpfad:** Netz-Eingang → Sicherung F302 → Gleichtaktdrossel (L300) →
  Y-Kondensatorpaar (C305/C308, Mittelabgriff an PE) → isoliertes
  AC/DC-Modul (U300, 24 V) → Regler auf 5 V (U302). Über das Kabel geht nur
  die 5-V-Schiene zum RFID-Board; **die 3,3 V erzeugt jede Platine selbst** —
  IC304 auf dem I/O-Board für die Eingangsseite des Isolators, IC102 auf dem
  MCU-Board für ESP32, NFC-Frontend und Display. Der DC-DC im Isolator zieht
  seinen Strom damit lokal und nicht über das Verbindungskabel. Die 24-V-Schiene
  versorgt die Relaisspule und geht zusätzlich über J302 Pin 2 (J102 Pin 13)
  für beleuchtete Taster zum RFID-Board; zur Überwachung geht außerdem ein
  Teilersignal (V24_SENSE) hinüber. LED-Leiste und Buzzer laufen direkt auf 5 V.
- **USB-C:** Das RFID-Board lässt sich auch allein über USB versorgen. VBUS
  (D401) und die 5 V vom Kabel (D100) laufen über je eine Schottky-Diode
  STPS1L30A (Vf max. 0,395 V bei 1 A) auf +5V; keine Quelle speist in die andere
  zurück. Die Schiene liegt damit rund 0,3–0,4 V unter der Quelle. U302 hat
  ±3 % Toleranz: im ungünstigsten Fall sind es ≈ 4,46 V und damit knapp unter
  dem Minimum des 74AHCT125 (4,5 V), typisch liegt sie darüber.

Die **Lastmessung** liegt auf Netzpotential. Versorgung und UART laufen über
den Digitalisolator U301 (ISOW7721) mit integriertem DC-DC-Wandler, gespeist
aus der SELV-Seite — die Insel führt keinen eigenen Netzzweig. Über `ISO_EN`
nimmt die Firmware der Insel die Versorgung und startet das Mess-IC U303 neu.

Die Erweiterungsboards stecken auf dem I/O-Board und werden aus dem
Steuerpfad versorgt;
ihre Feldseite bleibt galvanisch getrennt und wird extern gespeist.

PE wird unverändert vom Netz-Eingang zum Schaltausgang durchgeschleift und
trägt den Mittelabgriff von C305/C308. Das Gehäuse ist Kunststoff, es gibt
keine Gehäusemasse.

**Sicherungen.** Die Lastausgangssicherung (F300) ist gesockelt und nach dem
Öffnen des Gehäuses ohne Löten tauschbar; eine Ersatzsicherung wird im
Gehäuse mitgeführt. Die Gerätesicherung (F302) ist als dokumentierte
Ausnahme fest verlötet (siehe [Anforderungen.md](Anforderungen.md), S5). Vor
F302 liegt R303, ein Sicherungswiderstand mit 10 Ω, der den Kurzschlussstrom
im Steuerzweig auf rund 25 A begrenzt — unter das Ausschaltvermögen von 35 A
der MRT.

**EMV.** Am Netz-Eingang liegen RV300 als Überspannungsschutz und C300 als
X2-Kondensator; eine Entladekette aus drei Widerständen bringt die
Steckerstifte in 0,17 s unter 60 V. Das Gleichtaktfilter aus L300 und
C305/C308 sitzt im Steuerzweig direkt vor U300, also an der Störquelle;
der Lastpfad trägt kein Filterbauteil. Auslegungspunkt ist 150 kHz bei 20 dB
Dämpfung. Drei Grenzen gelten dabei:

- Der Mittelabgriff nach PE ist zwingend — ohne ihn hat der Gleichtaktstrom
  im Kunststoffgehäuse keinen Rückweg, und die Drossel wirkt nur noch über
  ihre Streuinduktivität.
- Cy ist nach oben durch den Ableitstrom begrenzt; mehrere Nodes hängen am
  selben FI-Kreis.
- L nominal im Fenster 3–10 mH: nach unten setzt die Eckfrequenz die Grenze,
  nach oben die Eigenresonanz der Drossel.

**Bewusst nicht vorhanden:** eine Kontakt-Schutzbeschaltung am Lastrelais —
der Node ist Lastschalter, das Entkoppeln der Lastgeräte vom Netz ist nicht
seine Aufgabe. Eine Einschaltstrombegrenzung im Lastpfad — den Anlauf
tragen die träge Ausgangssicherung und das Einschaltvermögen von K300
(30 A, AgCdO-Kontakte). Ein thermisch geschützter Varistor (ThermoFuse) vor
RV300 (nicht wirtschaftlich), auftrennbare Netzbrücken (Platzbedarf) und
dedizierte Testpunkte (bei den Bauteilgrößen und PCBite nicht nötig).

## Signalfluss

Der Signalfluss beginnt an der RFID-Karte und endet am Schaltausgang. Vier
Aussagen, die man kennen muss:

- Der Stopp-Taster wirkt **nur über die Firmware** auf den ESP32. Einen
  hardwareseitigen Bypass gibt es nicht, weder am E-Stop-Relais noch am
  Relaistreiber der Hauptversorgung.
- Das Enable bleibt vollständig auf der SELV-Seite. Die Relaisspule hängt an
  der isolierten 24-V-Schiene und wird von **zwei Schaltern in Reihe**
  geführt: Low-Side-NMOS (Q301) und High-Side-PMOS (Q300) an getrennten
  GPIOs. Beide gehen im Ruhezustand sicher auf, und ein durchlegierter
  Schalter lässt sich über den anderen noch abschalten.
- Die Hauptversorgung wird ausschliesslich vom ESP32 nach Ablauf der
  Nachlaufzeit abgeschaltet; das E-Stop-Relais öffnet sofort.
- Die Isolationsbarriere quert nur die UART der Lastmessung, über U301 — er
  führt zugleich die Versorgung der Insel hinüber.

```mermaid
flowchart TB
    Antenne([RFID-Antenne])
    NFC["NFC-Controller CLRC663<br/>[3V3]"]
    ESP["ESP32<br/>[3V3]"]
    STOP["Stopp-Taster<br/>[3V3]"]
    TREIBER["Relaistreiber<br/>Low-Side NMOS + High-Side PMOS<br/>Gate [3V3] / Spule [24V]"]
    REL["Lastrelais<br/>Spule [24V] / Kontakt [230V]"]
    OUT([Terminal: Schaltausgang])

    MESS["Lastmessung<br/>Steuerseite<br/>Signal [3V3_ISO], netzbezogen"]
    OPTO_FB["Digitalisolator<br/>UART und Versorgung der Insel"]

    EXT["Extension Board<br/>[5V]"]
    ESTOP["E-Stop Relais<br/>[5V]"]
    OLED["OLED (ggf.)<br/>[3V3]"]

    Antenne -->|RF-Feld| NFC
    NFC -->|SPI| ESP
    ESP -->|Enable| TREIBER
    TREIBER -->|Ansteuerung| REL
    REL --> OUT

    STOP -->|I/O| ESP

    MESS <-->|UART| OPTO_FB
    OPTO_FB <-->|UART, isoliert| ESP

    ESP -->|I/O| EXT
    ESP -->|Enable| ESTOP
    ESP -->|I2C| OLED

    classDef term230 fill:#1565c0,color:#fff,stroke:#0d47a1
    classDef part230 fill:#ff9800,color:#000,stroke:#e65100
    classDef partSELV fill:#81c784,color:#000,stroke:#2e7d32
    classDef iso fill:#fff,color:#000,stroke:#6a1b9a,stroke-width:3px
    classDef touch230 fill:#fdd835,color:#000,stroke:#f57f17

    class OUT term230
    class REL part230
    class Antenne,NFC,ESP,STOP,EXT,ESTOP,OLED,TREIBER partSELV
    class MESS touch230
    class OPTO_FB iso
```

Abgerundet = Terminal oder Eingabe, eckig = Funktionsblock. Grün =
Kleinspannung, orange = 230-V-führend, blau = 230-V-Terminal, gelb =
Signalpegel isoliert, Bauteil berührt aber die Netzseite, weiss mit
violettem Rahmen = Isolationsbarriere. `[…]` nennt den Signalpegel.

## Kernbauteile

Nur die Teile, die das Gerät bestimmen. Dazu die Sicherung: **im Servicefall
wird nur sie getauscht**, alles andere ist fest verlötet. Denkbar wäre noch
das Display, das über sein FPC steckbar ist.

Die vollständige Liste steht im Schaltplan und in
`ECAD/IO_Board/IO_Board.csv`, die Preise in `MyCSLib/KiCad/parts_db.json`.

| Funktion | Hersteller / Teilenummer | Warum dieser |
|---|---|---|
| Mikrocontroller | Espressif<br>ESP32-S3-WROOM-1-N16R8 | WLAN/BLE, 16 MB Flash, 8 MB PSRAM |
| Lastrelais (K300) | TE Connectivity<br>T92S11D12-24 | 2-polig (N+L), 30 A Einschaltvermögen, verstärkte Isolation Spule/Kontakt 8 mm / 9,5 mm / 4 kVrms. Bauhöhe 30,7 mm |
| Potentialfreier Kontakt, E-Stop (K2, K3) | Omron<br>G5V-1-2 DC24 | 100 mA / 24 V, Spule 24 V |
| Display | EastRising<br>ER-TFT020-3 | 2" IPS, 240×320, 4-Wire SPI. Ersetzt das DT010ATFT bei gleichem Bustyp, 5,3-fache aktive Fläche. Nacktes Panel, Anschluss über steckbares FPC 14-pol / 0,5 mm |
| Lastausgangssicherung + Ersatz (F300) | Bel Fuse<br>5HT 10-R | 10 A / 250 V träge, Keramik sandgefüllt, **Ausschaltvermögen 1500 A**. Die Glasrohrtype mit 100 A reicht nicht. Die VDE-Lizenz der Baureihe deckt nur 1–6,3 A, die 10 A laufen über UL, CSA und CCC |
| Gerätesicherung (F302) | Bel Fuse<br>MRT 500-BULK | 500 mA / 250 V träge, IEC 60127-3. Fest verlötet, dokumentierte Ausnahme zu S5 |

## TODO

- **Delta-Review I/O-Board (Marc Ihle):** Alle 9 Punkte aus
  [Review_IO_Board.md](Review_IO_Board.md) umgesetzt, Exporte erzeugt und
  Rückmeldung in [Review_Marc_Ihle.xlsx](Review/Review_Marc_Ihle.xlsx)
  eingetragen — bereit zur Delta-Review.
- **Review RFID-Board (Marc Ihle):** Stand in
  [Review_RFID_Board.md](Review_RFID_Board.md) nachgezogen (2026-12-08) —
  RFID-04, -07, -10, -12, -13, -14 umgesetzt; offen bzw. nicht umgesetzt
  sind RFID-01 (Buzzer an zwei GPIOs), RFID-03 (keine Stroko) und RFID-08;
  RFID-02, -09 und -11 teilweise bzw. durch Umbauten überholt.
- **Review vor Bestellung:** Befunde in
  [Review_2026-12-08.md](Review_2026-12-08.md).

### Offen aus der Bauteilplanung

- **LDO `AP2114H-3.3TRG1` ist fast ausverkauft** (IC102 auf dem RFID-Board,
  IC304 auf dem I/O-Board): Mouser 11 Stück, Digi-Key 0 (Stand
  2026-12-08 19:06). Zehn Geräte brauchen 20 Stück. Vor der Bestellung
  einen pinkompatiblen Ersatz im SOT-223 suchen, der bei beiden
  Distributoren lagernd ist, oder sofort kaufen. Als IC läuft das nicht über
  `alternates.json`, sondern braucht ein eigenes Symbol in `0_IC`.
- **Piezo PKLCS1212E40A1-R1 ist bei Digi-Key Last Time Buy** (Mouser 27.236
  Stück). Alternative mit aktivem Status wäre `CMT-1203-SMT-TR` von Same
  Sky — dafür ohne fertiges KiCad-Footprint und 3 dB leiser.
- **I/O-Board 24V planen & zeichnen (`ECAD/IO_Board_24V/`):** Variante für
  Maschinen mit externem Schütz — ohne 230-V-Lastpfad (`K300` T92, `F300`,
  `J301`), ohne Strommessung/ISO-Insel (`U301`, `U303`, `R307`), ohne
  3,3-V-LDO (`IC304`); 2 Lagen, **35 µm Kupfer**, gleicher Formfaktor
  (`94 × 98,5 mm`) und gleicher FFC-Stecker `J302`. 230-V-Eingangsklemme
  `J300` (WAGO `2604-1103`) + EMV-Filter + `U300` (`IRM-10-24`) + `U302`
  (`R-78K5.0-2.0`) wie beim 230V-Board (`RV300` hinter `R303` + `F302`
  platzieren); 8-mm-Barriere Primär↔SELV/FELD und 2-mm-Barriere SELV↔FELD;
  FELD-Leiterbahnen 1,5–2,0 mm für 2 A Dauerstrom.
  - **Drei kleine Relais** (≥ 1 A @ 24 V DC und ≥ 2 A @ 12 V DC, 24-V-Spule):
    3 × **Omron `G5Q-1-DC24`** (SPDT, NO 5 A / NC 3 A @ 30 V DC, 400 mW,
    Mouser `653-G5Q-1-DC24`, ~1,43 €/Stk.) — Gleichteile für alle drei Kanäle:
    1. **Schütz (`K300`):** Schließer (`C / NO`), Treiber **redundant HS+LS**
       (`J302.13` / GPIO 8 + `J302.4` / GPIO 5) wie auf dem 230V-Board.
    2. **Notaus (`K301`):** Schließer (`C / NO`, fail-safe), Treiber
       **redundant HS+LS** (`J302.9` / GPIO 17 + `J302.7` / GPIO 15; getrennt
       durch unbeschaltetes `J302.8`, sicher gegen versehentliche 230V-FW).
    3. **Aux (`K302`):** Wechsler (`C / NO / NC`), Treiber **Low-Side**
       (`J302.5` / GPIO 6).
    Alle Spulen mit Freilaufdiode `BAS16LT1G` und 47-kΩ-Gate-Pulldown.
  - **Steuerklemme (`J301`):** 7-polige Hebelklemme **WAGO `2601-1107`**
    (3,5 mm Raster, horizontal, ~26,5 mm breit, Mouser `1089-2601-1107` /
    Digi-Key `2946-2601-1107-ND`, ~4,70 €):
    `1: REL_C`, `2: REL_NO`, `3: ESTOP_C`, `4: ESTOP_NO`,
    `5: AUX_C`, `6: AUX_NO`, `7: AUX_NC`.
  - **Schutzbeschaltung Ausgänge:** je Kanal 1 × Polyfuse **Bourns `MF-R250`**
    (30 V DC, 2,5 A hold / 5 A trip, alternativ `MF-R300` bei hoher
    Gehäusetemperatur) in Reihe im `C`-Pfad (`Klemme_C` → PTC → `Relais_C`)
    plus 4 × bidirektionale 600-W-TVS **`SMBJ33CA`** über den Kontakten
    (`Relais_C ↔ NO` für Schütz, Notaus, Aux und `Relais_C ↔ NC` für Aux);
    Restrisiko TVS-Kurzschluss in [FMEA.md](FMEA.md) aufnehmen.
  - **Status-LEDs** (0603, High-Efficiency, 3–5 mA):
    - Schütz: Bi-Color Rot/Grün **`LTST-C19HE1WT`** (schon in `MyCSLib`;
      Grün = Schütz EIN an Spule, Rot = Schütz AUS / Standby).
    - Notaus: Grün **Würth `150060GS75000`** (parallel zur Notaus-Spule).
    - Aux: Blau **Würth `150060BS75000`** (parallel zur Aux-Spule).
  - **Doku nachziehen:** [Anforderungen.md](Anforderungen.md),
    [Layoutregeln.md](Layoutregeln.md), [FMEA.md](FMEA.md) und
    [Pinbelegung_ESP32.md](Pinbelegung_ESP32.md) auf die 24V-Variante
    angleichen; neue Bauteile in `MyCSLib` anlegen.
- **Board-ID über Single-Wire-EEPROM auf allen I/O-Boards (`EXT_IO` / `J302.10`):**
  **Microchip `AT21CS01-STUM10-T`** (SOT-23-3, parasitär versorgt, CRC,
  Mouser `556-AT21CS01STUM10T` / Digi-Key `AT21CS01-STUM10-TCT-ND`, ~0,23 €)
  an `EXT_IO` (GPIO 18) auf **beiden** I/O-Boards (230V: 4,7 kΩ Pull-up an
  `+3V3`; 24V: Teiler 4,7 kΩ / 6,8 kΩ an `+5V_IO` → 3,0 V). Ermöglicht
  einzelfehlersichere Erkennung beliebiger I/O-Board-Varianten (Kabelbruch /
  CRC-Fehler sperrt alle Ausgänge); Erstbeschreibung einmalig beim Inbetriebnahme-Test
  über USB-C.
- **PDF-Erstellung beschleunigen:** Tool bzw. Setup für Schaltplan-, Layout-
  und Doku-PDFs und den Bau der Review-Pakete; das Erzeugen dauert bisher
  jedes Mal lange.
