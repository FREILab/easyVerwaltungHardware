# easyVerwaltung Hardware

Firmware, Hardware-Designs, Terminal-Software und Dokumentation für die **easyVerwaltung**-Hardware des FREILab. Das System steuert Maschinenzugang, Nutzungsprotokollierung und Sicherheit via RFID-Authentifizierung gegen das easyVerwaltung-Backend.

---

## Hardware-Übersicht

### RFID-Box — Maschinenfreigabe

| Projekt | Hardware | API | Status |
|---|---|---|---|
| [RFID_BOX_legacy](firmware/projects/RFID_BOX_legacy/) | ESP32 Dev1 | Legacy | Stabil — [v1.0.0](https://github.com/FREILab/easyVerwaltungHardware/releases/tag/rfid-box-legacy%2Fv1.0.0) |
| [RFID_BOX_easyVerwaltung](firmware/projects/RFID_BOX_easyVerwaltung/) | ESP32 Dev1 | easyVerwaltung | Getestet — Server noch nicht in Production |
| [MachineNode_legacy](firmware/projects/MachineNode_legacy/) | ESP32-S3-WROOM-1-N16R8 | Legacy | Stabil |
| [MachineNode_easyVerwaltung](firmware/projects/MachineNode_easyVerwaltung/) | ESP32-S3-WROOM-1-N16R8 | easyVerwaltung | Geplant |

**Platinen (KiCad)**

| Projekt | Inhalt | Status |
|---|---|---|
| [RFID_BOX](hardware/projects/RFID_BOX/) | RFID-Board und IO-Boards (230 V, 24 V) für die neue RFID-Box | In Entwicklung |
| [RFID_BOX_Legacy](hardware/projects/RFID_BOX_Legacy/) | Platine der bestehenden RFID-Box | Im Betrieb |

### Tür-Steuerung

| Projekt | Hardware | API | Status |
|---|---|---|---|
| [DOOR_legacy](firmware/projects/DOOR_legacy/) | Arduino UNO R4 WiFi | Legacy | Scheduled for Deletion |
| [DOOR_legacy_ESPArdu](firmware/projects/DOOR_legacy_ESPArdu/) | RobotDyn UNO+WiFi R3 (ATmega328P + ESP8266) | Legacy | Stabil — [v1.0.0](https://github.com/FREILab/easyVerwaltungHardware/releases/tag/door-legacy-espardu%2Fv1.0.0) |
| [DOOR_easyVerwaltung](firmware/projects/DOOR_easyVerwaltung/) | Arduino UNO R4 WiFi | easyVerwaltung | In Entwicklung |

### Lasersaur HMI

| Projekt | Hardware | API | Status |
|---|---|---|---|
| [LASERSAUR_HMI_legacy](firmware/projects/LASERSAUR_HMI_legacy/) | Arduino Mega + Ethernet-Shield | Legacy | Stabil (nicht mit neuem Server getestet) — wird durch ESPArdu ersetzt |
| [LASERSAUR_HMI_ESPArdu](firmware/projects/LASERSAUR_HMI_ESPArdu/) | Mega2560 WiFi R3 (ATmega2560 + ESP8266) | Legacy | Implementiert, noch nicht getestet |
| [LASERSAUR_HMI_easyVerwaltung](firmware/projects/LASERSAUR_HMI_easyVerwaltung/) | Arduino Giga R1 | easyVerwaltung | In Entwicklung |

### Smart Terminal 3D-Print — Druckfreigabe und Abrechnung

| Projekt | Hardware | API | Status |
|---|---|---|---|
| [SmartTerminal_3D_Print](software/SmartTerminal_3D_Print/) | Raspberry Pi 5 + 5" DSI-Touch | easyVerwaltung | Demo-Betrieb auf dem Gerät (`main`, ohne easyVerwaltung) — easyVerwaltung-Anbindung in Entwicklung auf `feature/smartterminal-easyverwaltung-live` (Draft-PR #14) |

### Externe Projekte

| Projekt | Hardware | Anbindung | Beschreibung |
|---|---|---|---|
| [3DPrinter_Matrix_Display](https://github.com/FREILab/3DPrinter_Matrix_Display) | Adafruit MatrixPortal S3 + 64×32 RGB-LED-Matrix | OctoPrint / PrusaLink | Druckzeitanzeige: Restzeit, Fortschritt und Temperaturen der FREILab-Drucker |

---

## Repository-Struktur

```
firmware/
  projects/          # Firmware-Targets (je ein PlatformIO-Projekt)
  shared/
    easyAPI/         # Gemeinsame Backend-Kommunikation (HTTP/JSON)
hardware/
  projects/          # Platinen und Mechanik (KiCad, CAD)
software/
  SmartTerminal_3D_Print/  # Terminal-Software (Docker: Backend, UI, Device-Agent)
docs/                # Projektübergreifende Doku und Datenblätter
```

Jedes Projekt enthält eine eigene `README.md` mit Hardware-Details, Einrichtung und Debugging-Hinweisen. Für das Smart Terminal 3D-Print beschreibt [TESTKONZEPT.md](https://github.com/FREILab/easyVerwaltungHardware/blob/feature/smartterminal-easyverwaltung-live/software/SmartTerminal_3D_Print/docs/TESTKONZEPT.md) (auf `feature/smartterminal-easyverwaltung-live`) die Tests.

---

## Branches

- `main` ist der Stand im Betrieb. Er ist per Repository-Ruleset gegen Löschen und Force-Push geschützt.
- Entwickelt wird auf Feature-Branches, die per Pull Request nach `main` kommen.

---

## Einrichtung

### Werkzeuge

- Git, VS Code mit PlatformIO IDE (Firmware), Docker (Smart Terminal)
- Python ≥ 3.8 und PlatformIO Core (`pip install platformio`), falls ohne VS Code

```bash
git clone https://github.com/FREILab/easyVerwaltungHardware.git
```

Keine Tests an 230 V ohne qualifizierte Aufsicht. Regeln für Beiträge: [Onboarding im Wiki](https://github.com/FREILab/easyVerwaltungHardware/wiki/Onboarding-‐-Entwicklungsstart).

### Credentials

Jedes Projekt benötigt eine `platformio.secrets.ini` (nicht in Git). Vorlage liegt als `.example`-Datei bei:

```bash
cp platformio.secrets.ini.example platformio.secrets.ini
# Datei befüllen, dann:
pio run
```

Details zu den Feldern stehen in der jeweiligen Projekt-README. Das Smart Terminal 3D-Print nutzt stattdessen `config/terminal.env` (Vorlage `config/terminal.example.env`, siehe [README](software/SmartTerminal_3D_Print/README.md)).
