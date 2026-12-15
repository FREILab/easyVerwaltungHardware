# Machine Node / RFID_BOX — FMEA

Betrachtet werden Einzelfehler, die nach aussen wirken — Brandgefahr,
Netzspannung auf berührbaren Teilen oder ein Schaltausgang, der sich nicht
mehr abschalten lässt. Reiner Funktionsverlust ohne Gefährdung ist nicht
aufgeführt.

Neue Schaltungsteile werden gegen diese Tabelle geprüft, bevor sie ins
Layout gehen — so steht es in der Sicherheitsleitlinie der
[README](../README.md).

## I/O-Board 230V

| Bauteil | Fehlerart | Auswirkung ohne Maßnahme | Maßnahme |
|---|---|---|---|
| C305/C308 (Y2) | Kurzschluss | Netzspannung auf PE → FI löst aus, Gerät und Maschine sind freigeschaltet | Y2-Klasse: für Netz gegen PE zugelassen (IEC 60384-14) und bauartbedingt offen versagend. Keine berührbaren Teile betroffen, da PE geerdet ist |
| C330 (Y2) | Kurzschluss | SELV-`GND` wird hart mit `PE` verbunden (keine Netzspannung auf SELV, nur Wegfall der Potentialfreiheit von `GND` gegenüber `PE`) | Y2-Klasse (Würth `890404123001CS`, 1 nF / 300 VAC, IEC 60384-14), bauartbedingt offen versagend; 8-mm-Barriere zur Netzseite bleibt unberührt |
| F300 (Lastpfad) | Kurzschluss hinter der Sicherung | Prospektiver Strom mehrere hundert Ampere; über dem Ausschaltvermögen bleibt der Lichtbogen stehen → Brandgefahr | Bel 5HT 10-R, Keramik, **1500 A** bei 250 VAC (IEC 60127-2 Blatt 5). Vorher 100 A |
| F302 (Steuerzweig) | wie oben, MRT trennt nur bis 35 A | wie oben | **R303 begrenzt auf 25 A.** Sicherungswiderstand mit definierter Abschaltcharakteristik, flammgeschützt, versagt offen |
| C300 (X2) | Entladekette offen | bis 325 V auf den Steckerstiften | 100 nF an der Ausnahmegrenze, Ladung 5,3 mJ. R300/R301/R302 als zweite Ebene: unter 60 V in 0,17 s |
| RV300 (Varistor) | Alterung nach Überspannungsimpulsen (Leckstrom steigt) oder Kurzschluss | RV300 liegt direkt an L-N **vor** F302, abgesichert nur durch den Leitungsschutzschalter der Installation. Ein hochohmig gealterter Varistor erwärmt sich unterhalb der Auslöseschwelle → Brandgefahr. Ein harter Kurzschluss löst den Leitungsschutzschalter aus, kann den Varistor vorher aber aufplatzen lassen | **Akzeptiertes Restrisiko** (Entscheidung 2026-12-08). Thermisch geschützter Varistor bzw. Thermosicherung als nicht wirtschaftlich verworfen (README, EMV). Alternative ohne Mehrkosten wäre RV300 hinter F302 — schützt dann nur den Steuerzweig, nicht den Lastpfad |
| Q300 (High-Side) | Linearbetrieb bei eingebrochener 24 V | Verlustleistung über P_tot 350 mW → Überhitzung | Gate-Teiler stellt V_GS = −V_CC/2, an der Schwelle nur 6 mW. U300 im Hiccup-Modus |
| U301 (ISOW7721) | Isolationsdurchschlag | Netzpotential auf der SELV-Seite | verstärkte Isolierung (VDE 0884-17, 5 kVrms nach UL 1577) **und** 8 mm Barriere auf der Leiterplatte — zwei unabhängige Ebenen |
| Relaistreiber | ein Schalter durchlegiert | Relais dauerhaft angezogen, Firmware kann nicht mehr abschalten | **Zwei Schalter in Reihe in der Spule:** High-Side-PMOS (Q300) und Low-Side-NMOS (Q301), an getrennten GPIOs. Ein durchlegierter Schalter lässt sich über den anderen abschalten. Auf J302 trennt GND die beiden Enables, eine Lötbrücke hebt die Verriegelung nicht auf |
| Relaistreiber | beide Schalter durchlegiert | wie oben | Doppelfehler, nicht abgedeckt — Erkennung über die Lastmessung |
| K300 | Kontakt verschweisst | Schaltausgang bleibt aktiv | Lastmessung als Plausibilitätsprüfung: Strom bei kommandiertem AUS ist ein Fehler. Abschalten nicht möglich, siehe unten |
| Gate-Pulldown/Pull-up | offen | Gate floatet bei Reset/Boot, Relaiszustand undefiniert | Pulldown R316 an Q301 und R322 an Q302, Pull-up R320 an Q300, alle nahe am Gate; Prüfpunkt im Abnahmetest |
| Befestigungsschrauben Netzseite (`H1`/`H2`) | Schraubenkopf / Einschmelzmutter drückt auf Lötstopplack über 230-V-/ISO-Kupfer | Kriech-/Kurzschlusspfad über metallische M3-Schraube (auf Bottom ist der 10-mm-Ring bei `PIN_N` / `GND_ISO` eng) | Top-Kupfer > 7,2 mm frei; zusätzlich M3-Nylon-Isolierscheibe (`MP300`/`MP301`, Essentra `16MLSW030070070`, OD 7,0 mm, Dicke 1,4 mm) auf Top unter den Schraubenkopf + Silkscreen-Hinweis `Iso-Washer 1.4mm!` auf Top und Bottom |

Die Erkennung über die Lastmessung funktioniert, weil R307 **vor** dem
Relais sitzt und in Reihe dazu liegt: bei offenem Relais fliesst kein Strom.
Ein gemessener Strom im Zustand AUS ist damit eindeutig ein Fehler.

Beim Treiber kann die Firmware darauf reagieren — sie öffnet den jeweils
anderen Schalter, und das Relais fällt ab. Beim verschweissten Kontakt kann
sie nur melden: K300 lässt sich dann nur extern freischalten. Ein zweites
Lastrelais in Reihe wäre die Lösung, ist aber auf 100x100 mm nicht
unterzubringen und steht zurück — wie der fehlende Hardware-Bypass am
E-Stop-Relais (BR3).

## I/O-Board 24V

Netzeingang, Y2-Kondensatoren, Varistor und Steuerzweig entsprechen dem
230V-Board (C701/C702 = C305/C308, C703 = C330, RV700 = RV300, F700/R703 =
F302/R303); die Zeilen oben gelten sinngemäß. Zusätzlich:

| Bauteil | Fehlerart | Auswirkung ohne Maßnahme | Maßnahme |
|---|---|---|---|
| D702, D704 (SMBJ64CA, über dem Schließer von K700/K702) | Kurzschluss | Kontakt dauerhaft überbrückt: Schütz bzw. Aux-Ausgang bleibt an, Firmware kann nicht abschalten | V_WM 64 V über Betrieb (24 V) und Fehlerfall (60 V); ein Kurzschluss setzt eine Überspannung über der Belastbarkeit voraus. Keine Erkennung auf dem Board. **Akzeptiertes Restrisiko** (Entscheidung 2026-12-13) |
| D701 (SMBJ64CA, über dem Öffner von K702) | Kurzschluss | Öffner dauerhaft geschlossen, Aux-NC-Ausgang schaltet nicht mehr | wie oben |
| Notaus-Kanal K701 | TVS über dem Kontakt kurzgeschlossen | Notaus-Schleife dauerhaft überbrückt | **Kein TVS am Notaus-Kanal**, damit kein Einzelfehler die Schleife überbrückt. Schutz nur über PTC F702 |
| F701–F703 | Kurzschluss oder Überlast im Feldkreis | Kontakt, Leiterbahn und Klemme überlastet | PTC je Kanal, 72 V DC: Schütz und Aux MF-RX250/72 (2,5 A Haltestrom), Notaus MF-RX025/72 (0,25 A bei 23 °C, 0,10 A bei 85 °C, löst ab 0,5 A aus). Bahnen 2,0 mm |
| Isolation Kontaktkanäle | Fremdspannung im Feldkreis (bis 60 V im Fehlerfall) | Übertritt in einen anderen Kanal oder auf die Logik | Basisisolierung für 300 V: 1,5 mm Luft / 3,2 mm Kriech zu Signals und zwischen den Kanälen, 8 mm zu L/N/PE; Frässchlitze an J702 |
| Relaistreiber K700, K701 | ein Schalter durchlegiert | Relais bleibt angezogen | High- und Low-Side in Reihe (Q700/Q701, Q702/Q703) an getrennten GPIOs, wie K300 |
| Relaistreiber K702 (Aux) | Q704 durchlegiert | Aux-Relais bleibt angezogen, nicht erkennbar | Nur der High-Side-Schalter Q704. **Akzeptiertes Restrisiko** (Entscheidung 2026-12-13) |
| K702 (Aux) | Kontakt verschweißt | Aux-Ausgang bleibt aktiv, nicht erkennbar | **Akzeptiertes Restrisiko** (Entscheidung 2026-12-13) |
| K700 (Schütz) | Kontakt verschweißt | Schütz-Ausgang bleibt aktiv, nicht erkennbar (keine Lastmessung auf dem 24V-Board) | **Akzeptiertes Restrisiko** (Entscheidung 2026-12-13). Rücklesung nicht möglich: keine freien Pins am B2B-Stecker, und ein erkannter Fehler könnte nichts abschalten |
| K701 (Notaus) | Kontakt verschweißt | Notaus-Schleife bleibt geschlossen, nicht erkennbar. Widerspricht der bindenden Festlegung „Ein Einzelfehler darf nicht nach außen wirken“ ([README](../README.md)) | **Akzeptiertes Restrisiko**, bewusst akzeptiert am 13.12.2026. Rücklesung nicht möglich: keine freien Pins am B2B-Stecker, und ein erkannter Fehler könnte nichts abschalten |
