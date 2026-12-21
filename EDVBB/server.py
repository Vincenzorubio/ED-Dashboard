import asyncio
import glob
import http.server
import json
import logging
import os
import socket
import socketserver
import sys
import threading
import urllib.parse
import urllib.request
import webbrowser
import websockets
import xml.etree.ElementTree as ET
from functools import partial
from pynput.keyboard import Key, Controller

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

try:
    import qrcode
    from PIL import ImageTk
    HAS_QR = True
except ImportError:
    HAS_QR = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

keyboard = Controller()

CONNECTED_CLIENTS = set()
STATUS_DIR = os.path.join(os.environ.get('USERPROFILE', 'C:\\Users\\user'), "Saved Games", "Frontier Developments", "Elite Dangerous")
STATUS_FILE_PATH = os.path.join(STATUS_DIR, "Status.json")
NAVROUTE_FILE_PATH = os.path.join(STATUS_DIR, "NavRoute.json")

if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = BASE_DIR

KEYBINDS_FILE = os.path.join(DATA_DIR, "keybinds.json")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")

DEFAULT_KEY_MAP = {
    "j": "j", # JUMP
    "k": "k", # SUPERCRUISE
    "tab": "tab", # BOOST
    "home": "home", # CARGO SCOOP
    "l": "l", # LANDING GEAR/LIGHTS
    "z": "z", # FLIGHT ASSIST
    "u": "u", # DEPLOY HARDPOINTS
    "g": "g", # NEXT TARGET
    "prev": "t", # PREV TARGET
    "h": "h", # HOSTILE
    "y": "y", # THREAT
    "sub": "y", # NEXT SUB
    "prev_sub": "u", # PREV SUB
    "c": "c", # CHAFF
    "v": "v", # HEAT SINK
    "b": "b", # SHIELD CELL
    "ecm": "e", 
    "up": "up", # PIP ENG
    "down": "down", # PIP RST
    "left": "left", # PIP SYS
    "right": "right", # PIP WEP
    "1": "1", # TARGET PANEL
    "2": "2", 
    "3": "3",
    "4": "4", # SYSTEM PANEL
    "m": "m", # GALAXY MAP
    "o": "o", # SYSTEM MAP
    "i": "i", # NIGHT VISION
    "w": "w",
    "s": "s",
    "a": "a",
    "d": "d",
    "r": "r",
    "f": "f",
    "q": "q",
    "e": "e",
    "'": "'",
    "backspace": "backspace",
    "mouse1": "space", # space instead of click
    "delete": "f8", # SILENT RUNNING
    "light": "insert", # LIGHTS
    "zoom_in": "page_up",
    "zoom_out": "page_down",
    "cam_toggle": "ctrl+alt+space",
    "cam_next": "]",
    "cam_prev": "[",
    "free_cam": "end",
    "hud_mode": "s", # SWITCH HUD MODE (ANALYSIS / COMBAT)
    "route_next": "f10", # TARGET NEXT SYSTEM IN ROUTE
    "srv_brake": "x", # SRV HANDBRAKE
    "srv_assist": "z", # SRV DRIVE ASSIST
    "srv_turret": "u", # SRV TURRET
    "ship_recall": "f7", # RECALL / DISMISS SHIP
    "slf_attack": "7", # FIGHTER ATTACK
    "slf_defend": "8", # FIGHTER DEFEND
    "slf_follow": "9", # FIGHTER FOLLOW
    "slf_hold": "0", # FIGHTER HOLD
    "slf_recall": "-", # FIGHTER RECALL
    "slf_switch": "=", # SWITCH TO FIGHTER
    "ui_enter": "space", # MAP / UI CONFIRM
}

ED_BINDS_PATH = os.path.join(
    os.environ.get('LOCALAPPDATA', ''),
    "Frontier Developments", "Elite Dangerous", "Options", "Bindings", "Custom.4.2.binds"
)

ED_KEY_MAP = {
    "Key_Space": "space", "Key_Backspace": "backspace", "Key_Enter": "enter",
    "Key_Tab": "tab", "Key_Home": "home", "Key_End": "end",
    "Key_Insert": "insert", "Key_Delete": "delete",
    "Key_PageUp": "page_up", "Key_PageDown": "page_down",
    "Key_UpArrow": "up", "Key_DownArrow": "down",
    "Key_LeftArrow": "left", "Key_RightArrow": "right",
    "Key_Apostrophe": "'", "Key_Minus": "-", "Key_Equals": "=",
    "Key_LeftControl": "ctrl", "Key_RightControl": "ctrl",
    "Key_LeftAlt": "alt", "Key_RightAlt": "alt",
    "Key_LeftShift": "shift", "Key_RightShift": "shift",
}

ED_ACTION_MAP = {
    "Hyperspace": "j",
    "Supercruise": "k",
    "ToggleFlightAssist": "z",
    "ToggleButtonUpInput": "delete",
    "LandingGearToggle": "l",
    "ToggleCargoScoop": "home",
    "ShipSpotLightToggle": "light",
    "NightVisionToggle": "i",
    "CycleNextHostileTarget": "h",
    "CycleNextSubsystem": "sub",
    "UseShieldCell": "b",
    "FireChaffLauncher": "c",
    "DeployHeatSink": "v",
    "ChargeECM": "ecm",
    "IncreaseEnginesPower": "up",
    "ResetPowerDistribution": "down",
    "IncreaseSystemsPower": "left",
    "IncreaseWeaponsPower": "right",
    "QuickCommsPanel": "2",
    "GalaxyMapOpen": "m",
    "SystemMapOpen": "o",
    "PlayerHUDModeToggle": "hud_mode",
    "ExplorationFSSRadioTuningX_Increase": "e",
    "ExplorationFSSRadioTuningX_Decrease": "q",
    "ExplorationFSSDiscoveryScan": "mouse1",
    "UI_Up": "w",
    "UI_Down": "s",
    "UI_Left": "a",
    "UI_Right": "d",
    "UI_Select": "ui_enter",
    "UI_Back": "backspace",
    "CamTranslateUp": "r",
    "CamTranslateDown": "f",
    "PhotoCameraToggle": "cam_toggle",
    "AutoBreakBuggyButton": "srv_brake",
    "ToggleDriveAssist": "srv_assist",
    "ToggleBuggyTurretButton": "srv_turret",
}

def _ed_key_to_pynput(node):
    key_name = node.attrib.get("Key", "")
    if not key_name:
        return None
    parts = []
    for mod in node.findall("Modifier"):
        m = ED_KEY_MAP.get(mod.attrib.get("Key", ""))
        if m and m not in parts:
            parts.append(m)
    main = ED_KEY_MAP.get(key_name)
    if not main and key_name.startswith("Key_"):
        main = key_name[4:].lower()
    if not main:
        return None
    parts.append(main)
    return "+".join(parts)

def import_ed_custom_binds():
    if not os.path.exists(ED_BINDS_PATH):
        return False
    tree = ET.parse(ED_BINDS_PATH)
    root = tree.getroot()
    updated = 0
    for elem in root:
        action = ED_ACTION_MAP.get(elem.tag)
        if not action:
            continue
        # Prefer Primary if Keyboard, otherwise Secondary if Keyboard
        chosen = None
        for tag in ("Primary", "Secondary"):
            node = elem.find(tag)
            if node is not None and node.attrib.get("Device") == "Keyboard":
                chosen = _ed_key_to_pynput(node)
                if chosen:
                    break
        if chosen:
            CURRENT_KEYBINDS[action] = chosen
            updated += 1
    if updated:
        save_keybinds(CURRENT_KEYBINDS)
    return updated > 0

def load_keybinds():
    binds = DEFAULT_KEY_MAP.copy()
    if os.path.exists(KEYBINDS_FILE):
        try:
            with open(KEYBINDS_FILE, 'r') as f:
                binds.update(json.load(f))
        except:
            pass
    return binds

def save_keybinds(binds):
    with open(KEYBINDS_FILE, 'w') as f:
        json.dump(binds, f, indent=4)

CURRENT_KEYBINDS = load_keybinds()

DEFAULT_SETTINGS = {
    "theme_id": "cyan",
    "custom_color": "#00c3ff",
}

def load_settings():
    cfg = DEFAULT_SETTINGS.copy()
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg

def save_settings(cfg):
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=4)

CURRENT_SETTINGS = load_settings()

def get_pynput_key(key_str):
    key_str = key_str.lower().strip()
    if key_str == "space": return " "
    if key_str == "ctrl": return Key.ctrl_l
    if key_str == "alt": return Key.alt_l
    if key_str == "shift": return Key.shift
    if len(key_str) > 1 and hasattr(Key, key_str):
        return getattr(Key, key_str)
    return key_str

async def press_key(action_name):
    if action_name in CURRENT_KEYBINDS:
        key_str = CURRENT_KEYBINDS[action_name]
        parts = [get_pynput_key(p) for p in key_str.split("+") if p.strip()]
        logger.info(f"Pressing key: {key_str} for action: {action_name}")
        for k in parts:
            keyboard.press(k)
        await asyncio.sleep(0.05)
        for k in reversed(parts):
            keyboard.release(k)
    else:
        logger.warning(f"Unknown action received: {action_name}")

def read_telemetry_snapshot():
    telemetry = {
        "system": None,
        "route": [],
        "signals": [],
        "bounties": [],
        "bounty_total": 0,
    }
    # 1. Read NavRoute.json
    if os.path.exists(NAVROUTE_FILE_PATH):
        try:
            with open(NAVROUTE_FILE_PATH, 'r', encoding='utf-8') as f:
                nav = json.load(f)
            route = nav.get("Route") or []
            telemetry["route"] = [
                {
                    "system": r.get("StarSystem", "?"),
                    "star": r.get("StarClass", "?"),
                }
                for r in route[:12]
            ]
        except Exception:
            pass

    # 2. Read latest Journal.*.log
    try:
        journals = sorted(glob.glob(os.path.join(STATUS_DIR, "Journal.*.log")), key=os.path.getmtime, reverse=True)
        if journals:
            latest_journal = journals[0]
            signals = []
            bounties = []
            bounty_total = 0
            current_sys = None
            with open(latest_journal, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except Exception:
                        continue
                    etype = ev.get("event")
                    if etype in ("Location", "FSDJump", "CarrierJump"):
                        current_sys = ev.get("StarSystem") or current_sys
                        if etype == "FSDJump":
                            signals.clear()  # Signals belong to current system
                    elif etype == "FSSSignalDiscovered":
                        name = ev.get("SignalName_Localised") or ev.get("SignalName") or "Signal"
                        threat = ev.get("ThreatLevel", 0)
                        is_station = ev.get("IsStation", False)
                        signals.append({"name": name, "threat": threat, "station": is_station})
                    elif etype in ("Bounty", "FactionKillBond"):
                        reward = ev.get("TotalReward") or ev.get("Reward") or 0
                        bounty_total += reward
                        target = ev.get("Target_Localised") or ev.get("Target") or ev.get("VictimFaction_Localised") or ev.get("VictimFaction") or etype
                        faction = ev.get("VictimFaction_Localised") or ev.get("VictimFaction") or ""
                        bounties.append({"target": target, "faction": faction, "reward": reward})
            telemetry["system"] = current_sys
            telemetry["signals"] = signals[-12:][::-1]
            telemetry["bounties"] = bounties[-10:][::-1]
            telemetry["bounty_total"] = bounty_total
    except Exception:
        pass

    return telemetry

def fetch_escape_systems(system_name):
    if not system_name:
        return {"origin": None, "systems": [], "error": "UNKNOWN SYSTEM"}
    try:
        url = (
            "https://www.edsm.net/api-v1/sphere-systems?"
            + urllib.parse.urlencode({
                "systemName": system_name,
                "radius": 25,
                "showInformation": 1,
            })
        )
        req = urllib.request.Request(url, headers={"User-Agent": "ED-Dashboard/1.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        if not isinstance(raw, list):
            return {"origin": system_name, "systems": [], "error": "NO EDSM DATA"}
        candidates = []
        for item in raw:
            name = item.get("name")
            if not name or name.lower() == system_name.lower():
                continue
            info = item.get("information") or {}
            pop = info.get("population") or 0
            candidates.append({
                "name": name,
                "distance": round(float(item.get("distance", 0)), 2),
                "populated": pop > 0,
                "allegiance": info.get("allegiance") or "",
                "security": info.get("security") or "",
                "economy": info.get("economy") or "",
            })
        # Sort populated systems first, then by distance
        candidates.sort(key=lambda s: (not s["populated"], s["distance"]))
        return {"origin": system_name, "systems": candidates[:8], "error": None}
    except Exception as e:
        logger.warning(f"EDSM escape lookup failed: {e}")
        return {"origin": system_name, "systems": [], "error": "EDSM UNREACHABLE"}


async def handle_client(websocket):
    client_ip = websocket.remote_address[0]
    logger.info(f"Client connected: {client_ip}")
    CONNECTED_CLIENTS.add(websocket)
    
    try:
        # Send initial status
        if os.path.exists(STATUS_FILE_PATH):
            try:
                with open(STATUS_FILE_PATH, 'r') as f:
                    data = json.load(f)
                await websocket.send(json.dumps({"type": "status", "data": data}))
            except Exception as e:
                logger.error(f"Error sending initial status: {e}")
                
        # Send initial keybinds and UI settings
        await websocket.send(json.dumps({"type": "keybinds", "data": CURRENT_KEYBINDS}))
        await websocket.send(json.dumps({"type": "ui_settings", "data": CURRENT_SETTINGS}))

        # Send initial telemetry (route, signals, bounties)
        try:
            await websocket.send(json.dumps({"type": "telemetry", "data": read_telemetry_snapshot()}))
        except Exception as e:
            logger.error(f"Error sending initial telemetry: {e}")

        async for message in websocket:
            try:
                data = json.loads(message)
                
                if data.get('type') == 'get_keybinds':
                    await websocket.send(json.dumps({"type": "keybinds", "data": CURRENT_KEYBINDS}))
                elif data.get('type') == 'import_ed_binds':
                    if import_ed_custom_binds():
                        broadcast_msg = json.dumps({"type": "keybinds", "data": CURRENT_KEYBINDS})
                        websockets.broadcast(CONNECTED_CLIENTS, broadcast_msg)
                        logger.info("Imported keybinds from Elite Dangerous Custom.4.2.binds")
                elif data.get('type') == 'reset_keybinds':
                    CURRENT_KEYBINDS.clear()
                    CURRENT_KEYBINDS.update(DEFAULT_KEY_MAP)
                    save_keybinds(CURRENT_KEYBINDS)
                    broadcast_msg = json.dumps({"type": "keybinds", "data": CURRENT_KEYBINDS})
                    websockets.broadcast(CONNECTED_CLIENTS, broadcast_msg)
                    logger.info("Reset keybinds to default")
                elif data.get('type') == 'set_keybind':
                    action = data.get('action')
                    new_key = data.get('key')
                    if action and new_key:
                        CURRENT_KEYBINDS[action] = new_key
                        save_keybinds(CURRENT_KEYBINDS)
                        # Broadcast to all clients so they update their UI
                        broadcast_msg = json.dumps({"type": "keybinds", "data": CURRENT_KEYBINDS})
                        websockets.broadcast(CONNECTED_CLIENTS, broadcast_msg)
                        logger.info(f"Updated keybind: {action} -> {new_key}")
                elif data.get('type') == 'set_theme':
                    theme_id = str(data.get('theme_id', 'cyan'))[:32]
                    custom_color = str(data.get('custom_color', '#00c3ff'))[:16]
                    CURRENT_SETTINGS['theme_id'] = theme_id
                    CURRENT_SETTINGS['custom_color'] = custom_color
                    save_settings(CURRENT_SETTINGS)
                    websockets.broadcast(CONNECTED_CLIENTS, json.dumps({"type": "ui_settings", "data": CURRENT_SETTINGS}))
                    logger.info(f"Saved UI theme: {theme_id} ({custom_color})")
                elif data.get('type') == 'get_escape_systems':
                    origin = data.get('system') or read_telemetry_snapshot().get("system")
                    result = await asyncio.to_thread(fetch_escape_systems, origin)
                    await websocket.send(json.dumps({"type": "escape_systems", "data": result}))
                elif data.get('type') == 'raw_key':
                    rk = str(data.get('key', ''))
                    if rk == 'enter':
                        keyboard.press(Key.enter)
                        await asyncio.sleep(0.05)
                        keyboard.release(Key.enter)
                    elif rk == 'backspace':
                        keyboard.press(Key.backspace)
                        await asyncio.sleep(0.05)
                        keyboard.release(Key.backspace)
                    elif rk == 'space':
                        keyboard.press(Key.space)
                        await asyncio.sleep(0.05)
                        keyboard.release(Key.space)
                    elif rk == 'paste':
                        keyboard.press(Key.ctrl_l)
                        keyboard.press('v')
                        await asyncio.sleep(0.05)
                        keyboard.release('v')
                        keyboard.release(Key.ctrl_l)
                    elif len(rk) == 1:
                        ch = rk.lower()
                        keyboard.press(ch)
                        await asyncio.sleep(0.05)
                        keyboard.release(ch)
                elif 'key' in data:
                    await press_key(data['key'])
                    
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON received: {message}")
            except Exception as e:
                logger.error(f"Error handling message: {e}")
                
    except websockets.exceptions.ConnectionClosed as e:
        logger.info(f"Client disconnected: {client_ip}")
    finally:
        CONNECTED_CLIENTS.remove(websocket)

async def watch_status():
    last_mtime = 0
    last_nav_mtime = 0
    last_journal_mtime = 0
    while True:
        try:
            if os.path.exists(STATUS_FILE_PATH):
                mtime = os.path.getmtime(STATUS_FILE_PATH)
                if mtime > last_mtime:
                    last_mtime = mtime
                    with open(STATUS_FILE_PATH, 'r') as f:
                        data = json.load(f)
                    if CONNECTED_CLIENTS:
                        message = json.dumps({"type": "status", "data": data})
                        websockets.broadcast(CONNECTED_CLIENTS, message)

            nav_mtime = os.path.getmtime(NAVROUTE_FILE_PATH) if os.path.exists(NAVROUTE_FILE_PATH) else 0
            journals = glob.glob(os.path.join(STATUS_DIR, "Journal.*.log"))
            j_mtime = max((os.path.getmtime(j) for j in journals), default=0)
            if nav_mtime > last_nav_mtime or j_mtime > last_journal_mtime:
                last_nav_mtime = nav_mtime
                last_journal_mtime = j_mtime
                if CONNECTED_CLIENTS:
                    t_msg = json.dumps({"type": "telemetry", "data": read_telemetry_snapshot()})
                    websockets.broadcast(CONNECTED_CLIENTS, t_msg)
        except Exception as e:
            # File might be locked during writing, just ignore and retry next tick
            pass
        await asyncio.sleep(0.5)

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

class QuietHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Keep console clean

def start_http_server():
    handler = partial(QuietHTTPHandler, directory=BASE_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(("0.0.0.0", 8000), handler)
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        return True
    except OSError as e:
        logger.warning(f"HTTP server on port 8000 not started ({e})")
        return False

async def run_server(stop_event=None, on_bind_error=None):
    host = "0.0.0.0"  # Listen on all interfaces
    port = 8765
    local_ip = get_local_ip()

    start_http_server()

    logger.info("===================================================")
    logger.info("   ELITE DANGEROUS COCKPIT MFD - SERVER RUNNING")
    logger.info("===================================================")
    logger.info(f"PC Browser:     http://localhost:8000")
    logger.info(f"Tablet / Phone: http://{local_ip}:8000")
    logger.info("Press Ctrl+C to stop.")

    watcher = asyncio.create_task(watch_status())

    try:
        async with websockets.serve(handle_client, host, port):
            if stop_event is not None:
                while not stop_event.is_set():
                    await asyncio.sleep(0.3)
            else:
                await asyncio.Future()  # run forever
    except OSError as e:
        logger.error(f"Port {port} already in use (another instance may be running): {e}")
        if on_bind_error:
            on_bind_error()
    finally:
        watcher.cancel()


def create_tray_image():
    radar_path = os.path.join(BASE_DIR, "radar.png")
    if os.path.exists(radar_path):
        try:
            bg = Image.new("RGBA", (64, 64), (5, 7, 10, 255))
            fg = Image.open(radar_path).convert("RGBA").resize((54, 54), Image.LANCZOS)
            bg.paste(fg, (5, 5), fg)
            return bg
        except Exception:
            pass
    img = Image.new("RGBA", (64, 64), (5, 7, 10, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((6, 6, 58, 58), outline=(0, 195, 255, 255), width=4)
    draw.ellipse((24, 24, 40, 40), fill=(0, 195, 255, 255))
    return img


def show_qr_window(url):
    def _open():
        try:
            import tkinter as tk
            root = tk.Tk()
            root.title("ED Cockpit MFD - Tablet Connect")
            root.configure(bg="#05070A")
            root.resizable(False, False)

            tk.Label(
                root,
                text="SCAN WITH TABLET / PHONE",
                fg="#00C3FF",
                bg="#05070A",
                font=("Consolas", 11, "bold"),
                pady=10,
            ).pack(padx=18)

            if HAS_QR:
                qr = qrcode.QRCode(box_size=7, border=2)
                qr.add_data(url)
                qr.make(fit=True)
                qr_img = qr.make_image(fill_color="#00C3FF", back_color="#05070A").convert("RGB")
                photo = ImageTk.PhotoImage(qr_img)
                lbl = tk.Label(root, image=photo, bg="#05070A")
                lbl.image = photo
                lbl.pack(padx=18, pady=4)
            else:
                tk.Label(
                    root,
                    text="(Install qrcode package for QR image)",
                    fg="#8899AA",
                    bg="#05070A",
                    font=("Consolas", 9),
                ).pack(pady=6)

            tk.Label(
                root,
                text=url,
                fg="#FFFFFF",
                bg="#05070A",
                font=("Consolas", 11),
                pady=8,
            ).pack(padx=18)

            def copy_url():
                root.clipboard_clear()
                root.clipboard_append(url)
                copy_btn.config(text="COPIED!")

            copy_btn = tk.Button(
                root,
                text="COPY URL",
                command=copy_url,
                bg="#0A1926",
                fg="#00C3FF",
                activebackground="#00C3FF",
                activeforeground="#05070A",
                relief="flat",
                font=("Consolas", 10, "bold"),
                padx=14,
                pady=6,
                cursor="hand2",
            )
            copy_btn.pack(pady=(0, 14))
            root.mainloop()
        except Exception as e:
            logger.error(f"Could not open QR window: {e}")

    threading.Thread(target=_open, daemon=True).start()


def run_with_tray():
    local_ip = get_local_ip()
    tablet_url = f"http://{local_ip}:8000"
    stop_event = threading.Event()
    icon_ref = {"icon": None}

    def on_bind_error():
        stop_event.set()
        if icon_ref["icon"] is not None:
            icon_ref["icon"].stop()

    def _server_thread():
        asyncio.run(run_server(stop_event=stop_event, on_bind_error=on_bind_error))

    t = threading.Thread(target=_server_thread, daemon=True)
    t.start()

    def on_open_pc(icon, item):
        webbrowser.open("http://localhost:8000")

    def on_show_qr(icon, item):
        show_qr_window(tablet_url)

    def on_quit(icon, item):
        stop_event.set()
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem(f"Tablet: {tablet_url}", None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Show Tablet QR Code", on_show_qr, default=True),
        pystray.MenuItem("Open on PC (localhost:8000)", on_open_pc),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", on_quit),
    )

    icon = pystray.Icon("ed_cockpit_mfd", create_tray_image(), f"ED Cockpit MFD ({tablet_url})", menu)
    icon_ref["icon"] = icon
    icon.run()


if __name__ == "__main__":
    use_console = "--console" in sys.argv or not HAS_TRAY
    if use_console:
        try:
            asyncio.run(run_server())
        except KeyboardInterrupt:
            logger.info("Server stopped manually.")
    else:
        run_with_tray()
