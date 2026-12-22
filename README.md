# ED Cockpit MFD

Turn any tablet, phone, or secondary screen into a **1:1 touch MFD** for **Elite Dangerous**.

Reads `Status.json`, `NavRoute.json`, and your `Journal.*.log` locally on your PC, syncs ship toggle LEDs in real time, and sends strict **1:1 keystrokes** over your local Wi-Fi—no macros, no cloud accounts.

🌐 **Landing Page & Interactive Preview:** https://vincenzorubio.github.io/ED-Dashboard/

![ED Cockpit MFD — Cockpit View](docs/assets/shots/cyan/cockpit.png)

---

## Why 1:1 Only?

ED Cockpit MFD is built to respect **Frontier's Terms of Service**:
- **Zero macros:** every button press triggers a single keybind (`1 tap = 1 key`).
- **Live Galaxy Map keypad:** each key on the keypad sends a single live keystroke, plus a standard `Paste (Ctrl+V)` shortcut.
- **Open-source core:** inspect every line of [server.py](EDVBB/server.py) and [index.html](EDVBB/index.html).

---

## Features

- **Live `Status.json` Sync & Toggle LEDs** — Hardpoints, Cargo Scoop, Landing Gear, Lights, Night Vision, Silent Running, Flight Assist, HUD Mode, and Power Distributor Pips stay synced with your ship.
- **System Tray + Tablet QR Code** — Runs silently in the Windows System Tray (no console window) with a built-in QR code popup to open the dashboard on iPad/Android in seconds.
- **PWA Fullscreen Mode** — Add to your tablet's Home Screen for a borderless cockpit display.
- **25 LY Escape Scanner (EDSM)** — Scans nearby populated systems from your current Journal location so you can copy a destination in one tap and high-wake (`1:1`).
- **Customizable HUD Themes** — Switch between **Ice Cyan**, **Amber**, **Crimson**, **Emerald**, **Stealth**, or any custom color. Saved locally in `settings.json` and synced across all connected devices.
- **Auto-Import Keybinds** — Imports keyboard bindings from Elite Dangerous `Custom.4.2.binds` or lets you rebind any action directly from the tablet.

---

## Screenshots

| Galaxy Map & Touch Keypad | Combat & 25 LY Escape |
| :---: | :---: |
| ![Galaxy Map & Touch Keypad](docs/assets/shots/cyan/map.png) | ![Combat & Escape](docs/assets/shots/cyan/combat.png) |

| Keybinds & HUD Themes | Amber Cockpit Theme |
| :---: | :---: |
| ![Settings & Keybinds](docs/assets/shots/cyan/settings.png) | ![Amber Theme](docs/assets/shots/amber/cockpit.png) |

---

## Quick Start (Run from Source)

### Requirements
- Windows 10 / 11
- Python 3.10+

### Setup & Launch
```powershell
git clone https://github.com/Vincenzorubio/ED-Dashboard.git
cd ED-Dashboard\EDVBB
pip install -r requirements.txt
```

Start silently in the Windows System Tray:
```powershell
.\start.bat
```
*(Or run `python server.py --console` if you want terminal logs.)*

### Connect your Tablet / Phone
1. Right-click the **ED Cockpit MFD** icon in the Windows System Tray (near the clock).
2. Click **Show Tablet QR Code** and scan it with your tablet/phone on the same Wi-Fi network.
3. *(Optional)* In Safari/Chrome, tap **Add to Home Screen** to run in fullscreen PWA mode.

> **Firewall note:** On first run, allow Python through Windows Defender Firewall on **Private networks** so your tablet can reach ports `8000` (HTTP) and `8765` (WebSocket).

---

## Project Structure

```text
ED-Dashboard/
├── EDVBB/
│   ├── server.py         # Local HTTP + WebSocket server, System Tray & QR, EDSM lookup
│   ├── index.html        # Touch MFD UI, themes, live telemetry dock
│   ├── manifest.json     # PWA manifest for tablet fullscreen
│   ├── keybinds.json     # Saved keybind mapping
│   ├── start.bat         # Silent launcher (pythonw)
│   ├── requirements.txt  # Python dependencies
│   └── Icons/            # Game HUD icons
└── docs/
    └── index.html        # GitHub Pages landing page
```

---

## Disclaimer

Not affiliated with Frontier Developments. Elite Dangerous and all game icons are the property of Frontier Developments.
