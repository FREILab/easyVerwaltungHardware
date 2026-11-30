# Antennen-Footprints RFID-Board

13,56-MHz-Leseschleife, erzeugt mit [KiCoil](https://jaseg.de/projects/kicoil)
und automatisch nachbearbeitet + verifiziert über `postprocess_and_verify.py`
(3D-Neumann-Induktivität & NXP `AN11246`).
**Bestückt: `NFC_Loop_50x50_4T`** aus MyCSLib (`aa_Antennas.pretty`, Symbol
`0_Antenna:NFC_Antenna_50x50`). Die Footprints hier im Ordner sind die
Kandidaten 3/4/5 Windungen; `./generate.sh` baut die Windungszahlen aus `TURNS`.

## Geometrie

Freie Fläche **50 × 50 mm**, abzüglich 0,5 mm Randabstand und halber
Leiterbreite bleibt als Kontur (Mittellinie der äußersten Windung)
**48 × 48 mm**, Eckradius **5 mm**. Kupfer außen 49 × 49 mm.

`AREA_W`/`AREA_H`/`EDGE`/`RADIUS`/`START` in `generate.sh` sind die einzige
Stelle, an der das steht.

Die Schleife sitzt auf dem RFID-Board mit 4 Lagen. Der Keepout (3 mm rund um
die äußerste Windung, mit Aussparung am Einspeisepunkt) gilt auf **allen vier
Lagen**, sodass die GND- und Versorgungsflächen auf L2/L3 dort ausgespart sind.

Die Reduktion von ursprünglich 80 × 50 mm auf **50 × 50 mm** schafft auf dem
74,5 × 134 mm großen RFID-Board Platz für die Taster-Anschlüsse (`J600`/`J601`)
und eine durchgehende GND-Fläche unter `SPI` (`RFID-10`). Bei unveränderter
Sendeleistung und Q = 20 bleibt die Reichweite für ID-1-Karten bei ~5–6 cm
(−2,3 bis −3,3 dB Kopplung), während Schlüsselanhänger/Smartphones im Nahfeld
sogar +1 bis +3 dB gewinnen.

## Varianten

Gemeinsam: **1,0 mm Leiterbreite, 0,5 mm Abstand, einlagig, 3 mm
Keepout-Rand, Abgriff `right-bottom`**. Freie Größe ist nur die Windungszahl.

| Footprint | Wdg | Ringbreite | Innenöffnung | L (3D-Neumann) | R<sub>ac</sub> @ 13,56 MHz | `AN11246` (20 Ω, Q=20) | Z<sub>tx</sub> mit aktuellem Schaltplan |
|---|---:|---:|---:|---:|---:|---|---|
| `NFC_Loop_50x50_3T` | 3 | 4,5 mm | 39 × 39 mm | 956 nH | ~0,53 Ω | Rq=1,77 Ω, C1=55,0 pF, C2=206,3 pF | 2,1 − 46,4j Ω |
| **`NFC_Loop_50x50_4T`** | **4** | **6,0 mm** | **36 × 36 mm** | **1465 nH** | **~0,69 Ω** | **Rq=2,78 Ω, C1=47,1 pF, C2=121,1 pF** | **16,3 − 3,1j Ω *(Punktlandung)*** |
| `NFC_Loop_50x50_5T` | 5 | 7,5 mm | 33 × 33 mm | 1997 nH | ~0,83 Ω | Rq=3,84 Ω, C1=41,8 pF, C2=80,0 pF | 20,8 − 148,7j Ω |

![Vergleich](vergleich.png)

L und R<sub>ac</sub> werden von `postprocess_and_verify.py` direkt über alle
`fp_line`-Kupfersegmente (F.Cu + B.Cu-Rückweg, 35 µm Cu, 1,6 mm FR4) per
3D-Neumann-/Rosa-Grover-Integration berechnet und gegen das **NXP NFC Antenna
Tool** (Referenzspulen `80×50` 2T/3T/4T = 751 / 1430 / 2241 nH) validiert.

**Achtung KiCoil-Bug:** KiCoils eigene Induktivitätsschätzung ignoriert bei
`svg`-Spulen die eigentliche Spulengröße (es meldet z. B. für `50×50 4T` und
`80×50 4T` identische 945,5 nH). `postprocess_and_verify.py` ersetzt den Wert
im `descr`-Feld automatisch durch den verifizierten 3D-Neumann-Wert und wendet
gleichzeitig alle nötigen KiCad-Nacharbeiten (`net_tie_pad_groups "1, 2 , NC"`,
`exclude_from_bom`, 4-Layer-Via `"*.Cu"`, versteckte Texte, Keepout-Notch) an.

**Erwartungswert für die VNA-Messung: ≈ 1,47 µH (±5–10 % inkl. PCB/Gehäuse).**

## Anschlüsse

Abgriff auf der **rechten Kante der unteren rechten Ecke (`START=right-bottom`)**
am Beginn des 5-mm-Eckradius, bei **(+24,0 / +19,0 mm)** ab Footprint-Ursprung.
Die `B.Cu`-Rückleitung läuft von `NC` `(18,0 / +18,0)` direkt waagerecht nach
rechts zum Einspeisepunkt.

| Pad | Art | Bedeutung |
|---|---|---|
| `1` | SMD auf F.Cu | äußeres Ende der Schleife `(+24,0 / +19,0)` |
| `2` | SMD auf B.Cu, **gleiche Koordinate wie Pad 1** | inneres Ende `(+24,0 / +19,0)` |
| `NC` | Durchkontaktierung (`*.Cu`, ungenutzte Innenlagen entfernt) | Übergang auf die Rückseite bei `(+18,0 / +18,0)` |

Die Spirale läuft auf F.Cu von außen nach innen, fällt über die
Durchkontaktierung auf B.Cu und kehrt dort zum Einspeisepunkt zurück. Dieser
Rückweg ist das einzige Kupfer unter der Schleife. Im Footprint ist
`(net_tie_pad_groups "1, 2 , NC")` gesetzt, damit KiCad DRC die bewusste
Verbindung der Spule zwischen `ant+` und `ant-` sauber akzeptiert.

## Matching

Reader **CLRC663**, Q = 20, Zielimpedanz 20 Ω, EMV-Eckfrequenz 21 MHz
(berechnet nach **NXP AN11246 v1.0** / **AN11019 Rev. 1.5**).
Jeder Wert kommt **zweimal** vor, einmal je Zweig (TX1 / TX2).

| Position | Bauteile | Bestückung | Anmerkung |
|---|---|---|---|
| L₀ | L200 / L201 | 470 nH, **300 mA** ohne Sättigung | AN11019 |
| C₀ | C212 / C213 | 120 pF C0G | EMV-Tiefpass (~21 MHz) |
| C₁ | C215 / C216 | 47 pF C0G | Serie (`AN11246`: 47,0 pF) |
| C₂ | C217 / C218 | 120 pF C0G | parallel (`AN11246`: 120,1 pF) |
| C₂<sub>trim</sub> | C219 / C220 | **DNP** (0603 C0G Pad) | optionale parallele Trimm-Pads für VNA-Feinabgleich (AN11019) |
| R<sub>S</sub> | R208 / R209 | 2,49 Ω (1206) | Dämpfung auf Q ≈ 21–22 (`AN11246`: 2,79 Ω für Q=20) |

Die Werte aus dem Schaltplan passen für `NFC_Loop_50x50_4T` (1,47 µH) direkt
ohne Umbestückung (`Z_tx ≈ 17,4 − 1,0j Ω`). Über `C219`/`C220` (DNP) kann nach
der VNA-Messung im fertigen Gehäuse bei Bedarf bequem nachgetrimmt werden.

- **C0G/NP0, kein X7R** (AN11019). Nur C3 im Empfangszweig darf X7R sein.
- **Toleranz unter ±1 %** für die Anpassbauteile.
- Beide Zweige mit **demselben Bauteil**; Symmetrie vor Einzelgenauigkeit.
- R<sub>S</sub> führt den vollen Antennenstrom: nicht drahtgewickelt.

### Empfangszweig

RXP (12) und RXN (13) bilden einen **differentiellen Empfänger**, ein Zweig
je Antennenseite. Werte aus AN11019 Fig. 17:

| Position | Bauteile | Wert | Funktion |
|---|---|---|---|
| R1A / R1B | R206 / R207 | **12 kΩ** | Serienwiderstand vom EMV-Filter-Knoten |
| C3A / C3B | C207 / C209 | **1 nF** | Koppelkondensator, X7R genügt |
| RV1 / RV2 | R204 / R205 | **1 kΩ** | gegen VMID |
| C<sub>vmid</sub> | C208 | **100 nF** X7R | VMID gegen GND, dicht an Pin 14 |

Reihenfolge je Zweig: Knoten hinter L₀ → R1 → C3 → RXP bzw. RXN, RV vom Pin
gegen VMID. C<sub>vmid</sub> ist nirgends beziffert, 100 nF ist der Wert der
Bauteilfamilie.

Abgleich über den **Serienwiderstand**: zulässig 7 bis 15 kΩ, Startwert
12 kΩ. Spannung an RXP/RXN mit Aktivtastkopf (< 3 pF) messen, Spitzenwert
**1,2 bis 1,7 V, optimal 1,5 V**, mit Referenzkarte im Feld. Zu hoch →
größer, zu niedrig → kleiner.

Die Dokumente benennen dieselben Bauteile verschieden:

| | Serien-R 12 k | gegen VMID 1 k | Koppel-C 1 n |
|---|---|---|---|
| AN11019 Fig. 17 | R1A / R1B | RV1 / RV2 | C3A / C3B |
| AN11019 Text 4.4.1 | R2A / R2B | — | — |
| Datenblatt Fig. 36 | R2 / R4 | R1 / R3 | C<sub>RXN</sub> / C<sub>RXP</sub> |

## Was das Werkzeug nicht kann

KiCoils SVG-Import liest nur das erste `<path>` und darin nur
`M x y L x y … Z` — keine Bögen, keine `H`/`V`, keine Kommas. `shape_svg.py`
löst runde Konturen deshalb vorher in Strecken auf (Pfeilhöhe 0,03 mm) und
legt den Abgriff ans **Ende** des Pfades, wo KiCoil ihn erwartet.

`--annular-width` muss `Windungen × (Leiterbreite + Abstand)` sein, sonst
bricht der Lauf mit „Actual clearance … is lower than the given clearance"
ab; `generate.sh` rechnet das. Ab 7 Windungen passt der Ring nicht mehr in
die 48 mm Höhe.

Die Warnung „Polygon looks not centered" ist ein Fehler in KiCoils
Bounding-Box-Prüfung. Der Schwerpunkt ist (0, 0), verschoben wird nichts.

## Umgebung

KiCoil fordert Python ≥ 3.13, KiCads Interpreter ist 3.9. `generate.sh` legt
deshalb beim ersten Aufruf `~/.cache/kicoil-venv` an. Das Vergleichsbild
braucht `rsvg-convert` (Homebrew: `librsvg`).

## Offen

- Abstimmung gilt erst im fertigen Gerät: das RFID-Board sitzt im Deckel,
  das I/O-Board in der unteren Schale, einige Zentimeter unter der Antenne.
- Nach dem ersten Prototyp L und R am VNA messen und bei Bedarf über
  `C219`/`C220` (DNP) nachjustieren. Maßgeblich ist **AN11019** / **AN11246**
  für CLRC663/MFRC630/MFRC631/SLRC610, nicht AN1445.
