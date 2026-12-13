# DOOR — easyVerwaltung

Arduino-Firmware für RFID-gesteuerte Türverriegelung mit easyVerwaltung-Backend-Integration.

> **Status: In Entwicklung.** Basis ist `DOOR_legacy` — die Legacy-API wird durch den easyVerwaltung-Login-Contract ersetzt.

## Hardware

| Komponente | Detail |
|---|---|
| Mikrocontroller | Arduino UNO R4 WiFi |
| RFID-Leser | MFRC522 (SPI) |
| Antrieb | Schrittmotor via A4988/DRV8825 |
| Shift-Register | 74HC595 — LEDs, Buzzer, Motor-Enable |
| Sensoren | Reed-Kontakt, Endschalter |

## Pin-Belegung (UNO R4 WiFi)

| Signal | Pin | Hinweis |
|---|---|---|
| RFID RST / SS | 5 / 6 | MFRC522 (SPI) |
| STEP / DIR | 2 / 3 | Schrittmotor-Treiber |
| SR SER / RCLK / SRCLK | 7 / 8 / 9 | 74HC595 |
| Endschalter, Reed, Abschließen, Terrasse | A0, A1, A2, A3 | INPUT_PULLUP, aktiv LOW |

74HC595 (aktiv LOW): Q0 Motor-Enable, Q1 Buzzer, Q2 grün, Q3 gelb, Q4 rot.

## Ablauf

```
STANDBY ──Karte──► IDENTIFICATION ──Auth OK──► DOOR_OPEN
                                  └─Fehler───► RESET ──► STANDBY
STANDBY / DOOR_OPEN ──Schließ-Taster──► CLOSING ──► STANDBY
```

| State | LEDs |
|---|---|
| STANDBY | gelb |
| IDENTIFICATION | gelb + grün |
| DOOR_OPEN | grün |
| CLOSING | rot + gelb + grün |
| RESET | rot (2 s) |

Dieselbe Karte zweimal: `openDoor(forceOpen=true)` öffnet auch ohne Heimposition am Endschalter (manuell verschobener Riegel).

## OTA auf dem UNO R4

`renesas-ra` hat kein `espota`. Firmware nutzt `jandrassy/ArduinoOTA` (WiFiS3, InternalStorage), Upload über `upload_ota.py` (HTTP, Port 65280). Software-mDNS ist in verwalteten Netzen unzuverlässig (Multicast); im Zweifel DHCP-Reservation und IP in den Secrets.

## Offene Punkte

- Reed-Kontakt-Logik verifizieren (welcher Pegel heißt offen?)
- Terrassen-Taster in die State Machine
- Custom-PCB statt Breadboard

## Konfiguration

Credentials kommen aus `platformio.secrets.ini` (nicht in Git):

```ini
[secrets]
wifi_ssid     = ...
wifi_password = ...
server_ip     = dashboard.intern
auth_token    = ...
```

## Flashen

```bash
# Erstmaliges Flashen per USB
pio run -e door_01_usb --target upload

# OTA (danach immer so, kein USB nötig)
pio run -e door_01_ota --target upload
```

OTA läuft via mDNS-Hostname `tuer-01.local`. Für Tür 02: `door_02_*`.

## Debugging

```bash
# Serial Monitor (USB, 115200 Baud)
pio device monitor -e door_01_usb
```

## API

Wird kommunizieren über `shared/easyAPI` mit:

- `POST /api/service/health`
- `POST /api/service/machine/login`
- `POST /api/service/machine/heartbeat`
