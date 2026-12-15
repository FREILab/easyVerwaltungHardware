# Pinbelegung ESP32-S3 (IC100)

Stand 2026-12-13, abgeglichen mit `ECAD/RFID_Board/*.kicad_sch`, J302 des I/O-Boards 230V und J701 des I/O-Boards 24V.

## Belegung

Modulpin = Pin am ESP32-S3-WROOM-1-N16R8. Seite: L = links (Pin 1–14), U = unten (15–26),
R = rechts (27–41), Antenne oben. Stand: ✓ = verdrahtet.

| Modulpin | Seite | GPIO | Netz | Richtung | Funktion | Stand |
|---|---|---|---|---|---|---|
| 1 | L | — | GND | — | | ✓ |
| 2 | L | — | +3V3 | — | | ✓ |
| 3 | L | — | EN | in | Reset, R100 10 kΩ / C101 1 µF, SW100 | ✓ |
| 4 | L | 4 | V24_SENSE | analog | J102.12, ADC1_CH3, C107 100 nF | ✓ |
| 5 | L | 5 | relay_en_LS | out | J102.11, 230V: K300 Low-Side (Q301), 24V: K700 Low-Side (Q701) | ✓ |
| 6 | L | 6 | aux_en | out | J102.10, 230V: unbeschaltet, 24V: K702 High-Side (Q707 → Q704) | ✓ |
| 7 | L | 7 | 3V3_IO_SENSE | analog | J102.9, ADC1_CH6, C105 100 nF | ✓ |
| 8 | L | 15 | UART_MCP2MCU/estop_en_LS | in / out | J102.8, 230V: UART1 RX ← U301, 24V: K701 Low-Side (Q703) | ✓ |
| 9 | L | 16 | UART_MCU2MCP | out | J102.7, UART1 TX → U301 | ✓ |
| 10 | L | 17 | ISO_EN/estop_en_HS | out | J102.6, 230V: Versorgung Messinsel, 24V: K701 High-Side (Q706 → Q702) | ✓ |
| 11 | L | 18 | BOARD_ID | i/o | J102.5, AT21CS01 auf dem I/O-Board (IC300 bzw. IC700); HIGH-Glitch beim Einschalten | ✓ |
| 12 | L | 8 | relay_en_HS | out | J102.2, 230V: K300 High-Side (Q302 → Q300), 24V: K700 High-Side (Q705 → Q700) | ✓ |
| 13 | L | 19 | ESP_USB_D- | — | J400 über D400 | ✓ |
| 14 | L | 20 | ESP_USB_D+ | — | J400 über D400 | ✓ |
| 15 | U | 3 | LCD_RST# | out | M500.6; Strapping (JTAG-Quelle, nur per eFuse aktiv) | ✓ |
| 16 | U | 46 | LCD_BL_PWM | out | Gate Q500, Pulldown R500; R501 43 Ω an 5 V → ≈ 46 mA; Strapping | ✓ |
| 17 | U | 9 | LCD_RS | out | M500.7 | ✓ |
| 18 | U | 10 | SPI_CS_LCD | out | M500.12 | ✓ |
| 19 | U | 11 | SPI_MOSI | out | SPI2 IOMUX, M500.8 + IC200.28 | ✓ |
| 20 | U | 12 | SPI_SCK | out | SPI2 IOMUX, M500.9 + IC200.29 | ✓ |
| 21 | U | 13 | SPI_MISO | in | SPI2 IOMUX, IC200.30 | ✓ |
| 22 | U | 14 | SPI_CS_NFC | out | IC200.31, Pull-up R200 | ✓ |
| 23 | U | 21 | NFC_IRQ | in | IC200.32 | ✓ |
| 24 | U | 47 | NFC_PDOWN | out | IC200.21, Pull-up R201 | ✓ |
| 25 | U | 48 | Buzzer_LS_en | out | IC101.9 (Gatter 3), gegenphasig, Pulldown R102 | ✓ |
| 26 | U | 45 | Buzzer_HS_en | out | IC101.5 (Gatter 2); Strapping | ✓ |
| 27 | R | 0 | BTN_AUX | in | R601 1 kΩ → J601.5, Pull-up R603, C601 100 nF; Strapping (Boot-Taste), R101 nicht bestückt | ✓ |
| 28–30 | R | 35–37 | — | — | Octal-PSRAM (N16R8) — nicht nutzbar | |
| 31 | R | 38 | BTN_LED_AUX_B | out | IC600.6 → J601.4 | ✓ |
| 32 | R | 39 | BTN_LED_AUX_G | out | IC600.5 → J601.3, Pulldown R605 | ✓ |
| 33 | R | 40 | BTN_LED_AUX_R | out | IC600.4 → J601.2 | ✓ |
| 34 | R | 41 | BTN_LED_STOP_B | out | IC600.3 → J600.4 | ✓ |
| 35 | R | 42 | BTN_LED_STOP_G | out | IC600.2 → J600.3 | ✓ |
| 36 | R | 44 | BTN_LED_STOP_R | out | IC600.1 → J600.2, Pulldown R606 | ✓ |
| 37 | R | 43 | BTN_STOP | in | R600 1 kΩ → J600.5, Pull-up R602, C600 100 nF | ✓ |
| 38 | R | 2 | RGB_LED_Data | out | IC101.2 (Gatter 1), RMT | ✓ |
| 39 | R | 1 | — | — | frei, ADC1_CH0 | |
| 40–41 | R | — | GND | — | inkl. Thermal-Pad | ✓ |

## Kabelstecker J102 (RFID-Board)

FFC 1,0 mm, 14-polig (SFW14S-2STE1LF). J302 (230V) und J701 (24V) sind gespiegelt belegt:
J302-/J701-Pin = 15 − J102-Pin.

| J102 | RFID (GPIO) | J302/J701 | I/O-Board 230V | I/O-Board 24V |
|---|---|---|---|---|
| 1, 14 | GND | 14, 1 | GND | GND |
| 2 | relay_en_HS (8) | 13 | K300 High-Side | K700 High-Side (Schütz) |
| 3, 4 | +5V_IO (über D100 auf +5V) | 12, 11 | +5V | +5V |
| 5 | BOARD_ID (18) | 10 | IC300 AT21CS01 | IC700 AT21CS01 |
| 6 | ISO_EN/estop_en_HS (17) | 9 | ISO_EN Messinsel | K701 High-Side (Notaus) |
| 7 | UART_MCU2MCP (16) | 8 | UART TX → U301 | unbeschaltet |
| 8 | UART_MCP2MCU/estop_en_LS (15) | 7 | UART RX ← U301 | K701 Low-Side (Notaus) |
| 9 | 3V3_IO_SENSE (7) | 6 | Teiler, 1,65 V | R729 5,1 kΩ Pulldown, 0 V |
| 10 | aux_en (6) | 5 | unbeschaltet | K702 High-Side (Aux) |
| 11 | relay_en_LS (5) | 4 | K300 Low-Side | K700 Low-Side (Schütz) |
| 12 | V24_SENSE (4) | 3 | Teiler | Teiler |
| 13 | +24V (Tasterbeleuchtung) | 2 | +24V | +24V |

Teiler auf dem I/O-Board 230V: V24_SENSE R314 47 kΩ / R315 5,1 kΩ (24 V → 2,35 V),
3V3_IO_SENSE R318 / R319 je 10 kΩ (3,3 V → 1,65 V).

Auf dem I/O-Board 24V: V24_SENSE R704 47 kΩ / R705 5,1 kΩ, 3V3_IO_SENSE nur R729
5,1 kΩ nach GND (0 V).

Status-LEDs auf dem I/O-Board 24V, alle an +24 V:

| LED | leuchtet, wenn | Ansteuerung |
|---|---|---|
| D709 Rot | K700 High-Side durchgeschaltet | Q708 über Teiler R726/R708/R727 an `Coil_RELp` |
| D709 Grün | K700 Low-Side angesteuert | Q709 am Gate von Q701 (`Coil_RELn_en`) |
| D708 Grün | Spule K701 bestromt | über R723 parallel zur Spule |
| D707 Blau | K702 High-Side durchgeschaltet | über R724 an `Coil_AUXp` |

Am Bus BOARD_ID hängt immer genau ein AT21CS01, der des angeschlossenen I/O-Boards.

## Taster J600 (Stopp), J601 (Aux)

RGB-Taster Ampul AM4692 an JST PH 6-polig (S6B-PH-SM4-TB).

| Pin | Signal | Taster |
|---|---|---|
| 1 | +24V | L (gemeinsame Anode) |
| 2 | Rot | L1 |
| 3 | Grün | L2 |
| 4 | Blau | L3 |
| 5 | BTN_*_ex | NO |
| 6 | GND | NO |

LED-Treiber IC600 TPL7407LPWR (Low-Side), COM über R604 10 kΩ / C602 100 nF an +24 V.
Tasterkontakt schaltet nach GND gegen Pull-up R602/R603 auf 3,3 V.

Gemeinsame Anode ist angenommen und am Muster noch zu messen.

## Regeln der Zuordnung

- Relaisfreigaben (GPIO 5, 8) liegen auf Pins ohne internen Pull-up und ohne Aktivität
  beim Booten (nur Low-Glitches), nicht nebeneinander am Modul. Der Ruhepegel kommt von
  den Pulldowns auf dem I/O-Board.
- Analoge Signale nur auf ADC1 (GPIO 1–10); ADC2 ist bei aktivem WLAN nicht nutzbar.
- ISO_EN und UART1 TX nicht auf GPIO 18–20 (HIGH-Glitch beim Einschalten startet die
  Messinsel).
- Display und NFC teilen SPI2 auf den IOMUX-Pins (Display bis 80 MHz, CLRC663 bis
  10 MHz, getrennte CS).
- Strapping-Pins:
  - GPIO 0 HIGH beim Reset (Pull-up R603) → Start aus dem Flash. Aux-Taster beim Reset
    gedrückt → Download-Modus.
  - GPIO 45 LOW (interner Pulldown, Buzzer_HS_en hochohmig) → VDD_SPI 3,3 V.
  - GPIO 46 LOW (R500) → Download-Modus über GPIO 0 möglich.
  - GPIO 3 ohne Wirkung, solange `EFUSE_STRAP_JTAG_SEL` nicht gebrannt ist.
- EN-Zeitkonstante (R100/C101, 10 ms) größer als die von GPIO 0 (R603/C601, 1 ms).
- GPIO 43 (ROM-Meldungen beim Booten) nur als Eingang. LED-Ausgänge nur auf Pins ohne
  Aktivität beim Booten. GPIO 39 und 44 ziehen beim Reset intern hoch (45 kΩ), R605/R606
  halten sie LOW; die übrigen hält der 1-MΩ-Eingangspulldown von IC600.
- Konsole und JTAG nur über USB-Serial-JTAG an J400; GPIO 39–42 sind normale GPIOs.

## Hinweise / Firmware

- **Board-ID:** Nach dem Start bleiben alle GPIOs am J102 Eingänge. Ausgänge erst nach
  gültig gelesener Board-ID konfigurieren; Lesefehler → alle Ausgänge aus. GPIO 15 ist auf
  dem 230V-Board Ausgang von U301 und darf dort nie getrieben werden.

- **Isolator F-Typ (`U301` = `ISOW7721FDFMR`, umgesetzt):** `R304` ist als
  Pulldown an `GND` bestückt, die Messinsel startet also erst, wenn die
  Firmware `UART1_TX` (GPIO 16) auf HIGH setzt und `ISO_EN` (GPIO 17) auf HIGH
  schaltet. Bei `ISO_EN = 0` sieht `UART1-RX` (GPIO 15) dauerhaft LOW —
  Empfänger in der Firmware abschalten bzw. nach dem Einschalten flushen.
- **Konsole:** USB-CDC über J400 (`ARDUINO_USB_CDC_ON_BOOT` bzw.
  `CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG`), UART0 ist nicht herausgeführt.
- **GPIO 43/44:** UART0 in der Firmware nicht initialisieren; GPIO 43 als Eingang,
  GPIO 44 als Ausgang konfigurieren.
