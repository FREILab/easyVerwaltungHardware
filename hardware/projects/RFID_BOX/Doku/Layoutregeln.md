# Machine Node / RFID_BOX — Layoutregeln

Breiten, Via-Größen, Domänen und Abstände. Die
[Abstandsmatrizen](#3-domänen-und-abstände) sind die verbindliche Quelle;
`ECAD/IO_Board_230V/IO_Board_230V.kicad_dru` und `ECAD/IO_Board_24V/IO_Board_24V.kicad_dru`
bilden sie ab.

Was das Gerät ist und tut, steht in der [README](../README.md), die
Fehlerbetrachtung in [FMEA.md](FMEA.md).

## 1. Fertigungsbasis

| Board | Lagen | Kupfer |
|---|---|---|
| I/O-Board 230V | 2 | **70 µm (2 oz)** — wegen des 8-A-Lastpfads |
| I/O-Board 24V | 2 | 35 µm |
| RFID-Board | **4** | 35 µm außen, 17,5 µm innen — JLC **JLC04161H-3313**, Impedanzkontrolle, FR-4 TG155 |

Alle FR4, 1,6 mm. Untergrenzen: 0,2 mm Bahn/Abstand, 0,3 mm Bohrung, 0,5 mm
Via, 0,5 mm Kupfer zur Boardkante, 1,0 mm Fräsnut.

Breiten nach IPC-2221, ΔT = 5 K. Auf Innenlagen halbiert sich der Faktor:
dort braucht eine Bahn rund das Fünffache — Strom auf Innenlagen deshalb nur
als Fläche.

| Via | Pad | Verwendung |
|---:|---:|---|
| **⌀0,2 mm** | 0,45 mm | enge Bereiche mit Kleinstströmen |
| **⌀0,3 mm** | 0,6 mm | Signale, GND-Stitching |
| **⌀0,6 mm** | 1,0 mm | Versorgungsschienen |
| **⌀1,0 mm** | 1,4 mm | Lastpfad |

Restring ≥ 0,125 mm je Seite. Stückzahlen in den Tabellen mit Faktor 0,7 für
eng gesetzte Via-Felder gerechnet.

## 2. Leiterbahnbreiten

### 2.1 I/O-Boards — 2 Lagen

**P:** Primärseite, Netzpotential · **S:** SELV · **F:** Feldseite, extern
gespeist. Die ISO-Insel gehört trotz 3,3-V-Pegeln zur Primärseite.

| Klasse | Netze | Breite 230V / 24V | Vias | Board |
|---|---|---:|---|---|
| **P:** Lastpfad | `PIN_L`, `PIN_N`, `PIN_FUSED_L`, `PIN_*_SWITCHED` | 4,0 mm Polygon | kein Lagenwechsel; unvermeidbar **5 × ⌀1,0 mm** | nur 230V |
| **P:** PE | `PIN_PE` | 4,0 / 2,0 mm | wie Lastpfad / **2 × ⌀0,6 mm** | beide |
| **P:** Eingang | `PIN_L`, `PIN_N` (Klasse `230V_ext`) | 2,0 mm | **2 × ⌀0,6 mm** | nur 24V |
| **P:** Steuerzweig | `PIN_CTRL_L/N` bzw. `PIN_L_CTRL*`, `PIN_N_CTRL` (Klasse `230V_int`) | 0,6 mm | **1 × ⌀0,6 mm** | beide |
| **P:** ISO-Insel | `+3V3_ISO`, `GND_ISO`, `GND2_ISO`, UART, Shunt-Sense | 0,4 mm | **1 × ⌀0,3 mm** | nur 230V |
| **P:** GND ISO-Insel | `GND_ISO` | eigene Massefläche | Stitching ⌀0,3 mm | nur 230V |
| **S:** 24 V | `+24V` | 0,8 mm | **1 × ⌀0,6 mm** | beide |
| **S:** 5 V | `+5V` | 1,0 / 1,3 mm | **2 × ⌀0,6 mm** | beide |
| **S:** 3,3 V | `+3V3` | 0,5 mm | **1 × ⌀0,3 mm** | nur 230V |
| **S:** Signale | Enable, `ISO_EN`, UART, Kabel zum RFID-Board; auf dem 24V-Board Klasse `Signals` | 0,3 mm | **1 × ⌀0,3 mm** | beide |
| **S:** GND | `GND` | Massefläche | Stitching ⌀0,3 mm, Raster ≤ 10 mm | beide |
| **F:** Kontaktkanäle | `REL_*`, `ESTOP_*`, `AUX_*` (Klassen `F_REL`, `F_ESTOP`, `F_AUX`), 2,5 A über MF-RX250/72, Notaus 0,25 A über MF-RX025/72 | 2,0 mm | **2 × ⌀0,6 mm** | nur 24V |

- Lastpfad als Polygon ohne Lagenwechsel; an unvermeidbaren Engstellen
  mindestens 2,65 mm, Bauteilpads ausgenommen.
- R307 in Kelvin-Anbindung, Sense-Abgriffe direkt an den Pads, je ein Ferrit
  (FB302 an `PIN_N`, FB305 an `PIN_N_SHUNT`) in beiden Sense-Leitungen.
- Ferrite am Isolator: FB301 VISOOUT→`+3V3_ISO`, FB300 `GND2_ISO`→`GND_ISO`,
  FB303 in VIO, FB304 in VDD.
- Abblockung am Isolator je Versorgungspin 10 nF + 1 µF + 10 µF, **die 10 nF
  weniger als 1 mm vom Pin**, 0603.
- Entladekette an C300 aus drei Widerständen in Reihe, je mit Grenzspannung
  ≥ 150 V.
- Keine ISO-Insel auf dem 24V-Board. Relaistreiber mit High- und Low-Side:
  K300 (Q300/Q301), K700 (Q700/Q701), K701 (Q702/Q703). K702 (Aux) hat nur
  den High-Side-Schalter Q704.
- Die 8-mm-Barriere gilt auch auf dem 24V-Board, dort um Eingangsbereich und
  U700 herum und zwischen Netzteil und Kontaktkanälen.
- Die Abschnitte F302 → L300 und Shunt → Lastrelais tragen kein eigenes
  Netzlabel.

### 2.2 RFID-Board — 4 Lagen

Lagen: **L1** Signal + Bauteile · **L2** GND durchgehend · **L3** Flächen
`+3V3` / `+5V` · **L4** Signal + Kabelstecker.

| Klasse | Netze | Breite | Vias |
|---|---|---:|---|
| 5 V | `+5V` (LED-Streifen, Buzzer; ≤ 1 A über STPS1L30A) | 0,5 mm | **2 × ⌀0,3 mm** |
| 3,3 V | `+3V3` (~285 mA Mittel, ~630 mA Spitze) | 0,5 mm | **2 × ⌀0,3 mm** |
| Antennentreiber | TX1/TX2 → Matching → Antenne | ≥ 0,8 mm, symmetrisch | **keine** |
| Antennenschleife | — | 1,0 mm, 0,5 mm Abstand | **keine** |
| LED-Daten | Single-Wire nach 74AHCT125, 5 V | 0,2 mm | **1 × ⌀0,3 mm** |
| Signale | SPI, I2C, UART, GPIO, IRQ/RST | 0,2 mm | **1 × ⌀0,3 mm** |
| USB D+/D− | Service-Buchse J400 | 0,2 mm, 0,2 mm Abstand, 90 Ω diff | möglichst keine, paarweise |
| GND | `GND` | Lage L2, **unter der Antenne ausgespart** | Stitching ⌀0,3 mm, ≤ 5 mm am Modulrand |

- Strom auf L2/L3 nur als Fläche, nie als Bahn.
- L2 nicht aufschneiden — **außer unter der Antenne**, dort muss die Fläche
  auf allen vier Lagen weg. Signale dürfen die Aussparung nicht queren.
- **Zwei Keepouts auf allen vier Lagen:** WROOM-Modul und die 80 × 50 mm der
  RFID-Antenne. Auslegung der Antenne in
  `ECAD/RFID_Board/antenna/README.md`.
- TX1/TX2 symmetrisch und gleich lang, Matching dicht am CLRC663, keine Vias
  im TX-Pfad.
- **Kupferfläche am Tab des 3V3-Reglers**, mindestens 100 mm² auf der
  3,3-V-Fläche. Ohne sie schaltet der Regler bei Lastspitzen ab.
- USB Full Speed, **90 Ω differenziell** auf L1 gegen L2: 0,2 mm Breite,
  0,2 mm Abstand (gerechnet ca. 87 Ω, mit Lötstopplack ca. 84 Ω; Toleranz
  USB FS ±15 %). Symmetrisch, paarweise parallel, durchgehend über L2.
  **Länge < 150 mm:** das ESP32-S3 kann nur Full Speed (12 Mbit/s, Flanken
  ≥ 4 ns), damit ist die Leitung bis etwa 150 mm elektrisch kurz. Vias und
  kurze Stichleitungen stören dabei nicht. Die oft zitierten 50 mm gelten für
  High Speed (480 Mbit/s). Vor dem Routen im JLC-Impedanzrechner bestätigen.
- TX-Pfad ohne Impedanzkontrolle — bei 13,56 MHz elektrisch kurz, die
  Anpassung macht das Matching.

## 3. Domänen und Abstände

Betrifft nur die I/O-Boards; das RFID-Board liegt vollständig in SELV
(0,2 mm durchgehend).

### 3.1 I/O-Board 230V

| Domäne | umfasst |
|---|---|
| **L**, **N** | Netzpole vor und hinter dem Relais, Netzklassen über `/PIN_L*` und `/PIN_N*` |
| **PE** | Schutzleiter, über C305/C308 mit dem Steuerzweig gekoppelt — die beiden sind deshalb zwingend Y2 |
| **ISO-Insel** | `+3V3_ISO`, `GND_ISO`, `GND2_ISO`, UART zu U301, Shunt-Sense. Isoliert **gegen SELV**, nicht berührsicher: hängt über R307 am Lastpfad und über NT300 auf N-Potential |
| **SELV** | 24 V / 5 V / 3,3 V, Logik, Relaistreiber, gesamtes RFID-Board |
| **FELD** | extern gespeiste Seite der Erweiterungsboards |

Normbasis IEC 60664-1, 250 V AC, Überspannungskategorie II,
Verschmutzungsgrad 2, Werkstoffgruppe IIIa.

Abstandsmatrix, Luft- **und** Kriechstrecke:

| | L | N | ISO-Insel | SELV | PE | FELD |
|---|---:|---:|---:|---:|---:|---:|
| **L** | 0,5 mm | 3,0 mm | 3,0 mm | 8,0 mm | 3,0 mm | 8,0 mm |
| **N** | | 0,5 mm | 0,5 mm | 8,0 mm | 3,0 mm | 8,0 mm |
| **ISO-Insel** | | | 0,3 mm | 8,0 mm | 3,0 mm | 8,0 mm |
| **SELV** | | | | 0,2 mm | 0,2 mm | 2,0 mm |
| **PE** | | | | | — | 8,0 mm |

Die 0,5 mm gelten zwischen verschiedenen Netzen desselben Pols. Ausnahmen
im Regelsatz:

- Innerhalb von U301 gelten 0,2 mm, weil dort die Isolation vom Bauteil
  kommt und die Pads nur 7,25 mm auseinander liegen.
- An U303 (QFN, Raster 0,5 mm) gelten zwischen Inselkupfer und den Pads
  0,2 mm statt 0,3 mm; Bahnen verjüngen sich in der Courtyard von U303 auf
  0,25 mm.
- Die Mittelknoten der Entladekette R300–R302 und des Spannungsteilers
  R328–R306–R308 (Netzklasse `BLEEDER_MID`) halten 1,5 mm zum Gegenpol und
  zur ISO-Insel: Ein Überschlag ist dort durch mindestens 330 kΩ begrenzt.
  L gegen N und L gegen Insel bleiben bei 3,0 mm.
  Beide Ketten bestehen aus drei Widerständen in Reihe (CRCW1206-HP,
  330 kΩ, Umax 200 V), damit auch bei einem kurzgeschlossenen Widerstand
  keiner über Umax kommt.
- Über den Schutzbauteilen R303, F302 und F301 gelten zwischen beiden
  Seiten 3,0 mm statt 0,5 mm: Nach dem Auslösen liegt dort die volle
  Netzspannung an.

- Die 8,0 mm liegen über der Norm und kommen von den Bauteilen (K300, U301).
  **Nicht auf 5 mm reduzieren.**
- Die ISO-Insel wird komplett von der Barriere umschlossen, auch wo auf ihr
  nur 3,3 V liegen.
- `GND_ISO` und `GND` als getrennte Flächen mit definiertem Umriss statt
  freier Füllung — ihre Kanten sind die längste Strecke der Barriere.
- Keine Vias in der Barriere; die 8 mm gelten auf beiden Lagen.
- Die 8 mm gelten auch für das **Verbindungskabel** zum RFID-Board: Stecker
  und Kabelführung halten 8 mm zu Netzkupfer. Querschnitt und Länge des
  Kabels sind getrennt zu bemessen, die Breiten oben enden am Stecker.
- Netzkupfer inkl. ISO-Insel ≥ 2,0 mm zu Kante, Bohrungen und Fräsungen;
  SELV ≥ 0,5 mm. Fräsnuten ≥ 1,0 mm breit.
- **Im Umkreis von 4 mm um VISOOUT und GND2 von U301 (Pin 12/11) keine
  Kupferfläche und nur Bahnen von `/V_ISO_OUT`, `/GND2_ISO` und `GND_ISO`**
  (Vorgabe des Datenblatts, Bedingung für CISPR 32 Class B). Regelfläche
  `U301_4mm`, Regel `U301_4mm_converter_nets_only`.
- `GND2_ISO` und `GND_ISO` über einen Ferrit trennen; `GND_ISO` in
  Kelvin-Anbindung hart am Shunt-Knoten.
- L300 trennt die Wicklungen nur über das Rastermaß 4,0 mm ±0,5 — erfüllt
  die 3,0 mm, bei einem Typwechsel gegenprüfen.
- Lötstopplack, Bestückungsdruck und Schutzlack zählen nicht zur
  Kriechstrecke.

### 3.2 I/O-Board 24V

| Domäne | umfasst |
|---|---|
| **L**, **N** | `PIN_L`, `PIN_N`, Steuerzweig bis U700 |
| **PE** | `PIN_PE`, über C701/C702 (Y2) gekoppelt |
| **F_x**, **F_y** | Kontaktkanäle `F_REL`, `F_ESTOP`, `F_AUX` an J702: x = derselbe Kanal, y = ein anderer. Betrieb 24 V, im Fehlerfall bis 60 V; gegeneinander und gegen Signals Basisisolierung für 300 V |
| **Signals** | 24 V / 5 V, Logik, Relaistreiber, J701. Netze ohne Klasse (Default) bekommen dieselben Regeln |

Normbasis wie 3.1. Abstandsmatrix in mm, ein Wert gilt für Luft- und
Kriechstrecke, a/b = Luftstrecke a, Kriechstrecke b:

| | L | N | PE | F_x | F_y | Signals |
|---|---:|---:|---:|---:|---:|---:|
| **L** | 0,5 | 3,0 | 3,0 | 8,0 | 8,0 | 8,0 |
| **N** | | 0,5 | 3,0 | 8,0 | 8,0 | 8,0 |
| **PE** | | | — | 8,0 | 8,0 | 0,2 |
| **F_x** | | | | 1,25 | 1,5 / 3,2 | 1,5 / 3,2 |
| **Signals** | | | | | | 0,2 |

- Netzklassen werden im Schaltplan vergeben: gestrichelte Regelflächen um
  die drei Kontaktkanäle und den Logikteil, Flags an den Netznetzen. Die
  `.kicad_pro` enthält keine Muster.
- `BLEEDER_MID` (R700–R702) zum Gegenpol 1,5 mm, über R703/F700 3,0 mm.
- L/N ≥ 2,0 mm zur Kante; F_* ≥ 0,4 mm zur Kante; Vias in L, N und F_* mit
  ≥ 0,6 mm Bohrung.
- **Lackbereich `Lack`** (Regelfläche auf F.Cu/B.Cu, Lackmaske auf `F.Lack`/
  `B.Lack` = User.3/User.4): Schutzlack nach IEC 60664-3 Schutzart 1,
  darunter Verschmutzungsgrad 1. Dort gilt F_x zu F_y und F_x zu Signals
  1,5 / 1,5 (Kriechstrecke PD1 300 V 0,75 mm, auf die Luftstrecke angehoben).
  Regel `field_coated`.
- **Oben unlackiert** bleiben J702 und K700–K702, weil der Lack unter die
  Gehäuse nicht sicher hinkommt (Regelflächen `Lack_aus` auf F.Cu, in
  `F.Lack` ausgespart). Dort gelten die 3,2 mm:
  - J702: 1,0 mm breite Frässchlitze zwischen REL/E-STOP und E-STOP/AUX,
    Bahnen neben den Schlitzen 1,5 mm breit.
  - K700–K702: Bahnen anderer Kanäle unter den Relais nur auf B.Cu;
    3,5 mm lange Schlitze zwischen K700 Pin 4 / K701 Pin 3 und K701 Pin 4 /
    K702 Pin 3.
  - Pin 4 (NC) von K700/K701 liegt im Ruhezustand auf dem Common und gehört
    zu seinem Kanal (`REL_NC_K`, `ESTOP_NC_K`).
- Lackierung nach dem Bestücken und Reinigen, beidseitig; Stecker und Klemmen
  abdecken.
