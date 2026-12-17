import ctypes
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
import winreg
from collections import Counter
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
LOG_FILE = FOLDER / "avalon_hover.log"
if sys.stdout is None or sys.stderr is None:
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
        LOG_FILE.unlink()
    log_stream = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    sys.stdout = log_stream
    sys.stderr = log_stream

import i18n
from i18n import t

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("StefanoAzzi.AvalonHover")
except Exception:
    pass

i18n.load(FOLDER / "config.json")

REQUIRED_MODULES = ["cv2", "mss", "numpy", "pystray", "PIL", "rapidfuzz", "rapidocr", "onnxruntime", "playwright"]
LAUNCHER = FOLDER / "Avalon Hover.exe"


def missing_modules():
    import importlib.util
    return [name for name in REQUIRED_MODULES if importlib.util.find_spec(name) is None]


def first_install():
    from tkinter import ttk

    root = tk.Tk()
    root.title("Avalon Hover")
    try:
        root.iconbitmap(default=str(FOLDER / "portal.ico"))
    except tk.TclError:
        pass
    root.configure(bg="#14171d", padx=24, pady=20)
    root.resizable(False, False)
    tk.Label(root, text=t("install_title"), bg="#14171d", fg="white",
             font=("Segoe UI", 13, "bold")).pack(anchor="w")
    status = tk.Label(root, text=t("install_body"),
                      bg="#14171d", fg="#9aa3b2", font=("Segoe UI", 10), wraplength=360, justify="left")
    status.pack(anchor="w", pady=(4, 12))
    bar = ttk.Progressbar(root, mode="indeterminate", length=360)
    bar.pack()
    bar.start(12)
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{(root.winfo_screenheight() - h) // 2}")
    outcome = {}

    def work():
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(FOLDER / "requirements.txt")],
            capture_output=True, text=True, creationflags=0x08000000,
        )
        print(result.stdout[-4000:], result.stderr[-4000:])
        outcome["ok"] = result.returncode == 0
        root.after(0, root.destroy)

    threading.Thread(target=work, daemon=True).start()
    root.mainloop()
    if not outcome.get("ok"):
        ctypes.windll.user32.MessageBoxW(
            None,
            t("install_failed"),
            "Avalon Hover", 0x30,
        )
        sys.exit(1)
    subprocess.Popen([sys.executable, str(FOLDER / "app.py"), "--primeira-vez"], cwd=str(FOLDER))
    sys.exit(0)


if __name__ == "__main__" and missing_modules():
    first_install()

try:
    import cv2
    import mss
    import numpy as np
    import pystray
    from PIL import Image
    from rapidfuzz import fuzz, process
    from rapidocr import RapidOCR

    import detector
except ImportError as missing:
    print(f"Biblioteca faltando: {missing}")
    ctypes.windll.user32.MessageBoxW(
        None,
        t("missing_library", name=missing.name),
        "Avalon Hover",
        0x40,
    )
    sys.exit(1)

APP_NAME = "Avalon Hover"
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/StefanoAzzi/avalon-hover"
DISCORD_USER = "batatada"
ICON_PNG = FOLDER / "portal.png"
ICON_ICO = FOLDER / "portal.ico"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
CREATE_NO_WINDOW = 0x08000000
MAPS_FILE = FOLDER / "maps.json"
ZONES_FILE = FOLDER / "zones.json"
FAVORITES_FILE = FOLDER / "favoritos.txt"
GUIDE_DIR = FOLDER / "meu_guia"
GUIDE_FILE = GUIDE_DIR / "guia.json"

CAPTURE_W = 520
CAPTURE_H = 220
SCAN_INTERVAL = 0.35
STILL_TIME = 0.25
MIN_SCORE = 85
AMBIGUITY_MARGIN = 4
HIDE_DISTANCE = 160
WINDOW_TITLE = "Albion Online"
CONFIG_FILE = FOLDER / "config.json"
MODIFIER_OPTIONS = {"Ctrl+Alt": 0x0003, "Ctrl+Shift": 0x0006, "Alt+Shift": 0x0005, "Ctrl": 0x0002, "Alt": 0x0001}
KEY_OPTIONS = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + [f"F{n}" for n in range(1, 13)]
DEFAULT_HOTKEYS = {"favorite": {"mods": "Ctrl+Alt", "key": "F"}, "save": {"mods": "Ctrl+Alt", "key": "S"}}
THUMB_WIDTH = 300
ZONE_BAR_W = 460
ZONE_BAR_H = 70
MAP_HEADER = (-565, 15, -190, 95)
MAP_AREA = (-565, 15, 565, 985)
TOAST_SECONDS = 3

LABEL_KEYS = [
    ("GOLD", "#f5c542"),
    ("BLUE", "#4aa3ff"),
    ("GREEN", "#5fd35f"),
    ("DUNGEON", "#d9a066"),
    ("LOGS", "#c9c9c9"),
    ("ORE", "#c9c9c9"),
    ("ROCK", "#c9c9c9"),
    ("HIDE", "#c9c9c9"),
    ("COTTON", "#c9c9c9"),
]


def labels():
    return [(kind, t(f"label_{kind}"), color) for kind, color in LABEL_KEYS]
TIER_COLORS = {4: "#4aa3ff", 6: "#ff8a3d", 8: "#ffd24a"}
ROYAL_COLORS = {"azul": "#4aa3ff", "amarela": "#ffd24a", "vermelha": "#ff5a4a", "cidade": "#c9c9c9"}

NORMAL_THEME = {"bg": "#14171d", "fg": "white", "muted": "#9aa3b2", "border": "#3a3f4b"}
FAVORITE_THEME = {"bg": "#f2c230", "fg": "#1a1405", "muted": "#4a3b10", "border": "#ffe27a"}

ROMAN_TIERS = {"iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8}
OCR_FIXES = str.maketrans({"0": "o", "1": "l", "5": "s", "|": "l", "!": "l"})
AVALON_PATTERN = re.compile(r"^[A-Z][a-z]{2,}(-[A-Z][a-z]{1,})?-[A-Z][a-z]{3,}$")

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    user32.SetProcessDPIAware()


def normalize(text):
    return re.sub(r"[^a-z]", "", text.lower().translate(OCR_FIXES))


def safe_filename(name):
    return re.sub(r"[^A-Za-z0-9\-]", "_", name)


def load_avalons():
    entries = {}
    if not MAPS_FILE.exists():
        return entries
    for name, tier, icons in json.loads(MAPS_FILE.read_text(encoding="utf-8")):
        counts = {}
        for part in icons.split(","):
            if not part:
                continue
            key, qty = part.split(":")
            key = "HIDE" if key == "HIRE" else key
            counts[key] = counts.get(key, 0) + int(qty)
        entries[normalize(name)] = {"kind": "avalon", "name": name, "tier": tier, "counts": counts}
    return entries


def load_zones():
    entries = {}
    if not ZONES_FILE.exists():
        return entries
    for name, kind, tier, hops, extra in json.loads(ZONES_FILE.read_text(encoding="utf-8")):
        entries[normalize(name)] = {"kind": kind, "name": name, "tier": tier, "hops": hops, "extra": extra}
    return entries


def load_guide():
    if not GUIDE_FILE.exists():
        return {}
    return json.loads(GUIDE_FILE.read_text(encoding="utf-8"))


def save_guide(guide):
    GUIDE_DIR.mkdir(exist_ok=True)
    GUIDE_FILE.write_text(json.dumps(guide, ensure_ascii=False, indent=2), encoding="utf-8")


def guide_entry(item):
    return {"kind": "guide", "name": item["name"], "tier": item.get("tier", 0), "counts": item.get("counts", {})}


def read_tier(lines):
    for text, _ in lines:
        word = text.strip().lower().replace("1", "i").replace("l", "i")
        if word in ROMAN_TIERS:
            return ROMAN_TIERS[word]
    return 0


def load_favorites():
    if not FAVORITES_FILE.exists():
        return set()
    lines = FAVORITES_FILE.read_text(encoding="utf-8").splitlines()
    return {normalize(line) for line in lines if line.strip()}


def save_favorites(names):
    FAVORITES_FILE.write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")


def pythonw_path():
    candidate = Path(sys.executable).with_name("pythonw.exe")
    return candidate if candidate.exists() else Path(sys.executable)


def launch_command():
    if LAUNCHER.exists():
        return f'"{LAUNCHER}" --minimizado'
    return f'"{pythonw_path()}" "{FOLDER / "app.py"}" --minimizado'


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, launch_command())
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except OSError:
                pass


def ps_quote(text):
    return "'" + str(text).replace("'", "''") + "'"


def create_shortcut(on_desktop):
    folder = "[Environment]::GetFolderPath('Desktop')" if on_desktop else ps_quote(FOLDER)
    script = (
        f"$d={folder};"
        f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d {ps_quote(APP_NAME + '.lnk')}));"
        f"$s.TargetPath={ps_quote(LAUNCHER if LAUNCHER.exists() else pythonw_path())};"
        f"$s.Arguments={ps_quote('' if LAUNCHER.exists() else chr(34) + str(FOLDER / 'app.py') + chr(34))};"
        f"$s.WorkingDirectory={ps_quote(FOLDER)};"
        f"$s.IconLocation={ps_quote(str(ICON_ICO) + ',0')};"
        f"$s.Description={ps_quote(APP_NAME)};"
        "$s.Save()"
    )
    result = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                            capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
    return result.returncode == 0


SHOW_EVENT = "AvalonHoverShowPanel"


def already_running():
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    kernel32.CreateMutexW(None, False, "AvalonHoverSingleInstance")
    return kernel32.GetLastError() == 183


def signal_running_instance():
    kernel32.OpenEventW.restype = ctypes.c_void_p
    handle = kernel32.OpenEventW(0x0002, False, SHOW_EVENT)
    if handle:
        kernel32.SetEvent(ctypes.c_void_p(handle))
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def wait_show_requests(callback):
    kernel32.CreateEventW.restype = ctypes.c_void_p
    handle = kernel32.CreateEventW(None, False, False, SHOW_EVENT)
    if not handle:
        return
    while True:
        if kernel32.WaitForSingleObject(ctypes.c_void_p(handle), 0xFFFFFFFF) == 0:
            callback()


def cursor_pos():
    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def albion_window():
    hwnd = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    if WINDOW_TITLE.lower() not in buf.value.lower():
        return None
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    origin = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return origin.x, origin.y, rect.right, rect.bottom


def load_config():
    config = {"hotkeys": json.loads(json.dumps(DEFAULT_HOTKEYS)), "language": i18n.current}
    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            config["hotkeys"].update(saved.get("hotkeys", {}))
            if saved.get("language") in i18n.LANGUAGES:
                config["language"] = saved["language"]
        except (OSError, ValueError):
            pass
    return config


def save_config(config):
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def hotkey_label(hotkey):
    return f"{hotkey['mods']}+{hotkey['key']}"


def virtual_key(key):
    if key.startswith("F") and key[1:].isdigit():
        return 0x6F + int(key[1:])
    return ord(key)


class Hotkeys(threading.Thread):
    MOD_NOREPEAT = 0x4000
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012

    def __init__(self, bindings, on_error):
        super().__init__(daemon=True)
        self.bindings = bindings
        self.on_error = on_error
        self.thread_id = None
        self.ready = threading.Event()

    def run(self):
        self.thread_id = kernel32.GetCurrentThreadId()
        callbacks = {}
        for index, (hotkey, callback) in enumerate(self.bindings, start=1):
            mods = MODIFIER_OPTIONS.get(hotkey["mods"], 0x0003) | self.MOD_NOREPEAT
            if user32.RegisterHotKey(None, index, mods, virtual_key(hotkey["key"])):
                callbacks[index] = callback
            else:
                self.on_error(t("hotkey_taken", hotkey=hotkey_label(hotkey)))
        self.ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == self.WM_HOTKEY and msg.wParam in callbacks:
                threading.Thread(target=callbacks[msg.wParam], daemon=True).start()
        for index in callbacks:
            user32.UnregisterHotKey(None, index)

    def stop(self):
        self.ready.wait(2)
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, self.WM_QUIT, 0, 0)
        self.join(2)


class Scanner(threading.Thread):
    def __init__(self, entries, on_found, on_lost, popup_rect):
        super().__init__(daemon=True)
        self.entries = entries
        self.keys = list(entries.keys())
        self.on_found = on_found
        self.on_lost = on_lost
        self.popup_rect = popup_rect
        self.ocr = RapidOCR()
        logging.getLogger("RapidOCR").setLevel(logging.ERROR)
        self.ocr_lock = threading.Lock()
        self.paused = False
        self.last_pos = None
        self.still_since = 0
        self.shown_at = None
        self.scanned_pos = None

    def add_entry(self, key, entry):
        self.entries[key] = entry
        self.keys = list(self.entries.keys())

    def read_text(self, img):
        with self.ocr_lock:
            result = self.ocr(np.ascontiguousarray(img))
        texts = list(result.txts or [])
        boxes = list(result.boxes) if result.boxes is not None else []
        lines = []
        for i, text in enumerate(texts):
            if i < len(boxes):
                box = np.array(boxes[i])
                lines.append((text, (float(box[:, 0].mean()), float(box[:, 1].mean()))))
            else:
                lines.append((text, (0.0, 0.0)))
        return lines

    def chunks(self, text):
        found = [text] + re.findall(r"[A-Za-z0-9'|!][A-Za-z0-9'|!\- ]{5,}", text)
        return [chunk.strip() for chunk in found if len(normalize(chunk)) >= 6]

    def match(self, lines, center=(0, 0)):
        exact = []
        fuzzy = []
        unknown = []
        for text, (cx, cy) in lines:
            distance = abs(cx - center[0]) + abs(cy - center[1])
            for chunk in self.chunks(text):
                key = normalize(chunk)
                if key in self.entries:
                    exact.append((distance, key))
                    continue
                ranked = process.extract(key, self.keys, scorer=fuzz.ratio, limit=3)
                if ranked and ranked[0][1] >= MIN_SCORE:
                    fuzzy.append((ranked[0][1], -distance, chunk, [(k, sc) for k, sc, _ in ranked]))
                elif AVALON_PATTERN.match(chunk):
                    unknown.append((distance, chunk))
        if exact:
            exact.sort()
            return self.entries[exact[0][1]]
        if fuzzy:
            fuzzy.sort(reverse=True)
            top_score, _, chunk, ranked = fuzzy[0]
            top_key = ranked[0][0]
            rivals = [key for key, score in ranked[1:] if score >= top_score - AMBIGUITY_MARGIN]
            if rivals:
                options = [self.entries[key]["name"] for key in [top_key] + rivals]
                return {"kind": "ambiguous", "name": chunk, "options": options}
            return dict(self.entries[top_key], read=chunk)
        avalon_context = any("avalon" in normalize(text) for text, _ in lines)
        if unknown and avalon_context:
            unknown.sort()
            return {"kind": "unknown", "name": unknown[0][1]}
        return None

    def current_zone(self, lines):
        exact = []
        close = []
        pattern = []
        for text, (cx, cy) in lines:
            for chunk in self.chunks(text):
                key = normalize(chunk)
                if key in self.entries:
                    exact.append((-cx, self.entries[key]["name"]))
                    continue
                ranked = process.extract(key, self.keys, scorer=fuzz.ratio, limit=2)
                if ranked and ranked[0][1] >= 92 and (len(ranked) < 2 or ranked[1][1] < ranked[0][1] - AMBIGUITY_MARGIN):
                    close.append((-cx, self.entries[ranked[0][0]]["name"]))
                elif AVALON_PATTERN.match(chunk):
                    pattern.append((-cx, chunk))
        for group in (exact, close, pattern):
            if group:
                return sorted(group)[0][1]
        return None

    def map_region(self, img, region):
        height, width = img.shape[:2]
        scale = height / 1080
        center = width / 2
        x0 = max(0, int(center + region[0] * scale))
        y0 = max(0, int(region[1] * scale))
        x1 = min(width, int(center + region[2] * scale))
        y1 = min(height, int(region[3] * scale))
        return img[y0:y1, x0:x1]

    def zone_bar(self, img):
        height, width = img.shape[:2]
        scale = height / 1080
        bar_w = min(width, int(ZONE_BAR_W * scale))
        bar_h = min(height, int(ZONE_BAR_H * scale))
        bar = img[height - bar_h:height, width - bar_w:width]
        return cv2.normalize(bar, None, 0, 255, cv2.NORM_MINMAX)

    def grab(self, left, top, width, height, mask=True):
        with getattr(mss, "MSS", mss.mss)() as sct:
            region = {"left": left, "top": top, "width": width, "height": height}
            img = np.array(sct.grab(region))[:, :, :3].copy()
        rect = self.popup_rect() if mask else None
        if rect:
            px, py, pw, ph = rect
            x0 = max(px - left, 0)
            y0 = max(py - top, 0)
            x1 = min(px + pw - left, width)
            y1 = min(py + ph - top, height)
            if x1 > x0 and y1 > y0:
                img[y0:y1, x0:x1] = 0
        return img

    def scan(self, x, y):
        img = self.grab(x - CAPTURE_W // 2, y - CAPTURE_H // 2, CAPTURE_W, CAPTURE_H)
        return self.match(self.read_text(img), (CAPTURE_W / 2, CAPTURE_H / 2))

    def run(self):
        while True:
            time.sleep(SCAN_INTERVAL)
            if self.paused or not albion_window():
                self.hide()
                continue
            pos = cursor_pos()
            if self.shown_at and max(abs(pos[0] - self.shown_at[0]), abs(pos[1] - self.shown_at[1])) > HIDE_DISTANCE:
                self.hide()
            if pos != self.last_pos:
                self.last_pos = pos
                self.still_since = time.time()
                continue
            if time.time() - self.still_since < STILL_TIME or pos == self.scanned_pos:
                continue
            self.scanned_pos = pos
            try:
                found = self.scan(*pos)
            except Exception as exc:
                print("Erro no OCR:", exc)
                continue
            if found:
                self.shown_at = pos
                self.on_found(found, pos)

    def hide(self):
        if self.shown_at:
            self.shown_at = None
            self.on_lost()


class Toast:
    def __init__(self, root):
        self.root = root
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.95)
        self.win.configure(bg="#14171d", highlightthickness=1, highlightbackground="#3a3f4b")
        self.label = tk.Label(self.win, bg="#14171d", fg="white", font=("Segoe UI", 11, "bold"), padx=14, pady=8)
        self.label.pack()
        self.win.withdraw()
        self.job = None

    def show(self, text):
        self.label.configure(text=text)
        self.win.update_idletasks()
        w = self.win.winfo_reqwidth()
        sw = self.win.winfo_screenwidth()
        self.win.geometry(f"+{(sw - w) // 2}+40")
        self.win.deiconify()
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(TOAST_SECONDS * 1000, self.win.withdraw)


class Popup:
    def __init__(self, root, favorites, guide):
        self.root = root
        self.favorites = favorites
        self.guide = guide
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.95)
        self.win.withdraw()
        self.data = None
        self.pos = None
        self.rendered = None
        self.rect = None
        self.image = None

    def state_key(self, data):
        key = normalize(data["name"])
        return (data["name"], data.get("read"), key in self.favorites, self.guide.get(key, {}).get("saved"))

    def show(self, data, pos):
        self.data = data
        self.pos = pos
        if self.rendered == self.state_key(data) and self.win.state() == "normal":
            return
        self.render()

    def refresh(self):
        if self.data and self.win.state() == "normal":
            self.render()

    def render(self):
        data = self.data
        key = normalize(data["name"])
        favorite = key in self.favorites and data["kind"] not in ("ambiguous",) and not data.get("read")
        theme = FAVORITE_THEME if favorite else NORMAL_THEME
        self.rendered = self.state_key(data)
        for child in self.win.winfo_children():
            child.destroy()
        self.win.configure(bg=theme["bg"], highlightthickness=1, highlightbackground=theme["border"])
        header = tk.Frame(self.win, bg=theme["bg"])
        header.pack(fill="x", padx=10, pady=(8, 4))
        badge_text, badge_color = self.badge(data)
        tk.Label(header, text=f" {badge_text} ", bg=badge_color, fg="#111",
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Label(header, text=f"  {data['name']}", bg=theme["bg"], fg=theme["fg"],
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        if favorite:
            tk.Label(header, text="  ★", bg=theme["bg"], fg=theme["fg"],
                     font=("Segoe UI", 11, "bold")).pack(side="left")
        body = tk.Frame(self.win, bg=theme["bg"])
        body.pack(fill="x", padx=12, pady=(0, 8))
        for text, color, value in self.rows(data, theme, favorite):
            line = tk.Frame(body, bg=theme["bg"])
            line.pack(fill="x")
            tk.Label(line, text=text, bg=theme["bg"], fg=color, font=("Segoe UI", 10),
                     justify="left", wraplength=THUMB_WIDTH).pack(side="left")
            if value:
                tk.Label(line, text=value, bg=theme["bg"], fg=theme["fg"],
                         font=("Segoe UI", 10, "bold")).pack(side="right")
        self.image = None
        saved = self.guide.get(key) if not data.get("read") else None
        if saved:
            thumb = GUIDE_DIR / saved["thumb"]
            if thumb.exists():
                try:
                    self.image = tk.PhotoImage(file=str(thumb))
                    tk.Label(self.win, image=self.image, bg=theme["bg"]).pack(padx=10, pady=(0, 10))
                except tk.TclError:
                    self.image = None
        self.place()

    def save_hint(self):
        return hotkey_label(self.config["hotkeys"]["save"]) if getattr(self, "config", None) else t("save_tip_default")

    def badge(self, data):
        if data["kind"] in ("ambiguous", "unknown"):
            return "?", "#8b8f99"
        if data["kind"] == "guide":
            return (f"{t('badge_guide')} T{data['tier']}" if data.get("tier") else t("badge_guide")), "#b48cff"
        if data["kind"] == "avalon":
            return f"T{data['tier']}", TIER_COLORS.get(data["tier"], "#888")
        if data["kind"] == "royal":
            color = data["extra"][0] if data["extra"] else "cidade"
            return "ROYAL", ROYAL_COLORS.get(color, "#c9c9c9")
        if data["kind"] == "portal":
            return "PORTAL", "#7ad3ff"
        tier = f" T{data['tier']}" if data["tier"] > 1 else ""
        return f"BLACK{tier}", "#8b8f99"

    def rows(self, data, theme, favorite):
        if data["kind"] == "ambiguous":
            return [(t("similar_to", names=", ".join(data["options"])), theme["muted"], ""),
                    (t("check_tooltip"), theme["muted"], "")]
        if data["kind"] == "unknown":
            return [(t("not_registered"), theme["muted"], ""),
                    (t("save_tip", hotkey=self.save_hint()), theme["muted"], "")]
        warning = []
        if data.get("read"):
            warning = [(t("read_warning", read=data["read"]), "#ff9f43", "")]
        return warning + self.info_rows(data, theme, favorite)

    def info_rows(self, data, theme, favorite):
        if data["kind"] == "guide":
            rows = [(t("from_guide"), theme["muted"], "")]
            for key, label, color in labels():
                if data.get("counts", {}).get(key):
                    rows.append((label, theme["fg"] if favorite else color, f"{data['counts'][key]}x"))
            return rows
        if data["kind"] == "avalon":
            rows = []
            for key, label, color in labels():
                if data["counts"].get(key):
                    rows.append((label, theme["fg"] if favorite else color, f"{data['counts'][key]}x"))
            return rows or [(t("no_data"), theme["muted"], "")]
        if data["kind"] == "royal":
            color = data["extra"][0] if data["extra"] else "cidade"
            text = t("royal_city") if color == "cidade" else t(f"royal_zone_{color}")
            return [(text, theme["fg"], "")]
        if data["kind"] == "portal":
            return [(t("portal_here"), theme["fg"], "")]
        hops = data["hops"]
        if hops < 0:
            return [(t("no_route"), theme["muted"], "")]
        route = data["extra"]
        rows = [
            (t("to_royal"), theme["fg"], t("maps_one" if hops == 1 else "maps_many", n=hops)),
            (t("exit"), theme["fg"], route[-1] if route else ""),
        ]
        if len(route) > 1:
            rows.append(("→ " + " → ".join(route), theme["muted"], ""))
        return rows

    def place(self):
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        x = min(self.pos[0] + 24, sw - w - 8)
        y = min(self.pos[1] + 24, sh - h - 8)
        self.win.geometry(f"+{x}+{y}")
        self.win.deiconify()
        self.rect = (x, y, w, h)

    def hide(self):
        self.rendered = None
        self.rect = None
        self.win.withdraw()


HOVER_COLORS = {"#2c3340": "#3a4352", "#3a4352": "#4a5466", "#2f7d3a": "#3a9a48", "#5a2a2a": "#7a3434"}


def set_bg(widget, color):
    widget.normal_bg = color
    widget.configure(bg=HOVER_COLORS.get(color, color) if getattr(widget, "hovered", False) else color)


def add_hover(widget):
    widget.normal_bg = widget.cget("bg")
    widget.hovered = False

    def enter(event):
        widget.hovered = True
        widget.configure(bg=HOVER_COLORS.get(widget.normal_bg, widget.normal_bg))

    def leave(event):
        widget.hovered = False
        widget.configure(bg=widget.normal_bg)

    widget.bind("<Enter>", enter, add="+")
    widget.bind("<Leave>", leave, add="+")
    return widget


class Panel:
    BG = "#14171d"
    CARD = "#1d2129"
    FG = "white"
    MUTED = "#9aa3b2"

    def __init__(self, app):
        self.app = app
        self.win = tk.Toplevel(app.root)
        self.win.title(APP_NAME)
        self.win.configure(bg=self.BG, padx=18, pady=16)
        self.win.resizable(False, False)
        try:
            self.win.iconbitmap(str(ICON_ICO))
        except tk.TclError:
            pass
        self.win.protocol("WM_DELETE_WINDOW", self.hide)
        self.warned = False
        self.logo = None
        try:
            self.logo = tk.PhotoImage(file=str(ICON_PNG)).subsample(4, 4)
        except tk.TclError:
            pass
        header = tk.Frame(self.win, bg=self.BG)
        header.pack(fill="x")
        if self.logo:
            tk.Label(header, image=self.logo, bg=self.BG).pack(side="left", padx=(0, 12))
        titles = tk.Frame(header, bg=self.BG)
        titles.pack(side="left", fill="x")
        tk.Label(titles, text=APP_NAME, bg=self.BG, fg=self.FG, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        self.status = tk.Label(titles, bg=self.BG, font=("Segoe UI", 10))
        self.status.pack(anchor="w")
        self.toggle = tk.Button(self.win, command=self.app.toggle_pause, font=("Segoe UI", 11, "bold"),
                                relief="flat", bd=0, pady=8, cursor="hand2", bg="#3a4352")
        add_hover(self.toggle)
        self.toggle.pack(fill="x", pady=(14, 10))

        maps = self.card(t("card_maps"))
        self.count = tk.Label(maps, bg=self.CARD, fg=self.MUTED, font=("Segoe UI", 10))
        self.count.pack(side="left")
        self.button(maps, t("update"), self.app.update_maps).pack(side="right")

        keys = self.card(t("card_hotkeys"))
        hotkeys = self.app.config["hotkeys"]
        self.favorite_vars = self.hotkey_row(keys, t("hotkey_favorite"), hotkeys["favorite"])
        self.save_vars = self.hotkey_row(keys, t("hotkey_save"), hotkeys["save"])
        bottom = tk.Frame(keys, bg=self.CARD)
        bottom.pack(fill="x", pady=(6, 0))
        self.keys_feedback = tk.Label(bottom, text="", bg=self.CARD, fg=self.MUTED, font=("Segoe UI", 9),
                                      wraplength=250, justify="left")
        self.keys_feedback.pack(side="left")
        self.button(bottom, t("apply"), self.apply_keys).pack(side="right")

        options = self.card(t("card_options"))
        self.autostart = tk.BooleanVar(value=autostart_enabled())
        tk.Checkbutton(options, text=t("autostart"), variable=self.autostart, command=self.app.toggle_autostart,
                       bg=self.CARD, fg=self.FG, selectcolor=self.BG, activebackground=self.CARD,
                       activeforeground=self.FG, font=("Segoe UI", 10)).pack(anchor="w")
        language_row = tk.Frame(options, bg=self.CARD)
        language_row.pack(fill="x", pady=(6, 0))
        tk.Label(language_row, text=t("language"), bg=self.CARD, fg=self.FG, font=("Segoe UI", 10)).pack(side="left")
        names = list(i18n.LANGUAGES.values())
        self.language_var = tk.StringVar(value=i18n.LANGUAGES[i18n.current])
        self.dropdown(language_row, self.language_var, names, 12, command=self.change_language).pack(side="right")
        row = tk.Frame(options, bg=self.CARD)
        row.pack(fill="x", pady=(6, 0))
        self.button(row, t("open_guide"), self.app.open_guide).pack(side="left")
        self.button(row, t("desktop_shortcut"), self.app.desktop_shortcut).pack(side="left", padx=(6, 0))
        self.button(options, t("feedback"), self.app.open_feedback).pack(fill="x", pady=(8, 0))

        footer = tk.Frame(self.win, bg=self.BG)
        footer.pack(fill="x", pady=(12, 0))
        tk.Label(footer, text=t("panel_footer"),
                 bg=self.BG, fg=self.MUTED, font=("Segoe UI", 9), justify="left").pack(side="left")
        self.button(footer, t("quit"), self.app.quit, danger=True).pack(side="right")
        self.refresh()

    def card(self, title):
        tk.Label(self.win, text=title, bg=self.BG, fg=self.MUTED, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(6, 2))
        frame = tk.Frame(self.win, bg=self.CARD, padx=12, pady=10)
        frame.pack(fill="x")
        return frame

    def button(self, parent, text, command, danger=False):
        return add_hover(tk.Button(parent, text=text, command=command, bg="#5a2a2a" if danger else "#2c3340",
                                   fg=self.FG, activebackground="#7a3434" if danger else "#4a5466",
                                   activeforeground=self.FG, relief="flat", bd=0,
                                   padx=12, pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2"))

    def dropdown(self, parent, var, values, width, command=None):
        shown = tk.StringVar(value=var.get())
        button = tk.Menubutton(parent, textvariable=shown, bg="#2c3340", fg=self.FG, activebackground="#3a4352",
                               activeforeground=self.FG, relief="flat", bd=0, highlightthickness=0, width=width,
                               font=("Segoe UI", 9), cursor="hand2", direction="below", pady=3)
        menu = tk.Menu(button, tearoff=0, bg="#2c3340", fg=self.FG, activebackground="#3a4352",
                       activeforeground=self.FG, bd=0)

        def choose(value):
            var.set(value)
            shown.set(value)
            if command:
                command(value)

        for value in values:
            menu.add_command(label=value, command=lambda value=value: choose(value))
        button.configure(menu=menu)
        return button

    def hotkey_row(self, parent, label, hotkey):
        row = tk.Frame(parent, bg=self.CARD)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=self.CARD, fg=self.FG, font=("Segoe UI", 10)).pack(side="left")
        key_var = tk.StringVar(value=hotkey["key"])
        mods_var = tk.StringVar(value=hotkey["mods"])
        for var, values, width in ((key_var, KEY_OPTIONS, 5), (mods_var, list(MODIFIER_OPTIONS), 10)):
            self.dropdown(row, var, values, width).pack(side="right", padx=(4, 0))
        return mods_var, key_var

    def change_language(self, name):
        code = next(code for code, label in i18n.LANGUAGES.items() if label == name)
        self.app.set_language(code)

    def apply_keys(self):
        favorite = {"mods": self.favorite_vars[0].get(), "key": self.favorite_vars[1].get()}
        save = {"mods": self.save_vars[0].get(), "key": self.save_vars[1].get()}
        self.keys_feedback.configure(text=self.app.apply_hotkeys(favorite, save))
        self.app.popup.refresh()

    def refresh(self):
        paused = self.app.scanner.paused
        self.status.configure(text=t("status_paused") if paused else t("status_active"),
                              fg="#ff9f43" if paused else "#5fd35f")
        self.toggle.configure(text=t("activate") if paused else t("pause"), fg=self.FG,
                              activebackground="#3a9a48" if paused else "#4a5466", activeforeground=self.FG)
        set_bg(self.toggle, "#2f7d3a" if paused else "#3a4352")
        self.count.configure(text=t("avalon_count", n=self.app.avalon_count))
        self.autostart.set(autostart_enabled())

    def hide(self):
        self.win.withdraw()
        if not self.warned:
            self.warned = True
            self.app.notify(t("still_running"))

    def show(self):
        self.refresh()
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        geometry = f"{w}x{h}+{(self.win.winfo_screenwidth() - w) // 2}+{(self.win.winfo_screenheight() - h) // 2}"
        self.win.geometry(geometry)
        self.win.deiconify()
        self.win.update_idletasks()
        self.win.geometry(geometry)
        self.win.lift()
        self.win.attributes("-topmost", True)
        self.win.after(300, lambda: self.win.attributes("-topmost", False))
        self.win.focus_force()


class App:
    def __init__(self):
        self.guide = load_guide()
        self.favorites = load_favorites()
        entries = load_zones()
        entries.update(load_avalons())
        for key, item in self.guide.items():
            entries.setdefault(key, guide_entry(item))
        self.root = tk.Tk()
        self.root.withdraw()
        try:
            self.root.iconbitmap(default=str(ICON_ICO))
        except tk.TclError:
            pass
        self.popup = Popup(self.root, self.favorites, self.guide)
        self.toast = Toast(self.root)
        self.scanner = Scanner(
            entries,
            lambda data, pos: self.root.after(0, self.popup.show, data, pos),
            lambda: self.root.after(0, self.popup.hide),
            lambda: self.popup.rect,
        )
        self.busy = threading.Lock()
        self.tray = None
        self.config = load_config()
        self.popup.config = self.config
        self.hotkeys = None
        self.panel = None
        self.show_requested = threading.Event()
        self.feedback_requested = threading.Event()
        self.avalon_count = sum(1 for entry in entries.values() if entry["kind"] == "avalon")
        print(f"{datetime.now():%Y-%m-%d %H:%M} iniciado: {len(entries)} mapas, {len(self.favorites)} favoritos, {len(self.guide)} no guia.")

    def notify(self, text):
        print(text)
        self.root.after(0, self.toast.show, text)

    def capture_window(self):
        window = albion_window()
        if not window:
            self.notify(t("focus_albion"))
            return None, None
        left, top, width, height = window
        img = self.scanner.grab(left, top, width, height)
        name = self.scanner.current_zone(self.scanner.read_text(self.scanner.zone_bar(img)))
        if not name:
            header = self.scanner.map_region(img, MAP_HEADER)
            name = self.scanner.current_zone(self.scanner.read_text(header))
        if not name:
            self.notify(t("zone_not_found"))
            return img, None
        return img, name

    def toggle_favorite(self):
        if not self.busy.acquire(blocking=False):
            return
        try:
            _, name = self.capture_window()
            if not name:
                return
            key = normalize(name)
            if key in self.favorites:
                self.favorites.discard(key)
                self.notify(t("favorite_removed", name=name))
            else:
                self.favorites.add(key)
                self.notify(t("favorite_added", name=name))
            save_favorites(self.favorites)
            self.root.after(0, self.popup.refresh)
        finally:
            self.busy.release()

    def save_layout(self):
        if not self.busy.acquire(blocking=False):
            return
        try:
            window = albion_window()
            if not window:
                self.notify(t("focus_albion"))
                return
            self.root.after(0, self.toast.win.withdraw)
            time.sleep(0.15)
            full_img = self.scanner.grab(*window, mask=False)
            header = self.scanner.map_region(full_img, MAP_HEADER)
            header_lines = self.scanner.read_text(header)
            if not any(word in normalize(text) for text, _ in header_lines for word in ("regi", "zona", "zone")):
                self.notify(t("open_map_first"))
                return
            name = self.scanner.current_zone(self.scanner.read_text(self.scanner.zone_bar(full_img)))
            if not name:
                name = self.scanner.current_zone(header_lines)
            if not name:
                self.notify(t("avalon_not_read"))
                return
            kind = self.scanner.entries.get(normalize(name), {}).get("kind")
            if kind not in ("avalon", "guide") and not (kind is None and AVALON_PATTERN.match(name)):
                self.notify(t("only_avalons", name=name))
                return
            img = self.scanner.map_region(full_img, MAP_AREA)
            key = normalize(name)
            GUIDE_DIR.mkdir(exist_ok=True)
            base = safe_filename(name)
            full = f"{base}.png"
            thumb = f"{base}_mini.png"
            cv2.imwrite(str(GUIDE_DIR / full), img)
            scale = THUMB_WIDTH / img.shape[1]
            small = cv2.resize(img, (THUMB_WIDTH, max(1, int(img.shape[0] * scale))), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(GUIDE_DIR / thumb), small)
            previous = self.guide.get(key, {})
            self.guide[key] = {
                "name": name,
                "image": full,
                "thumb": thumb,
                "saved": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "tier": previous.get("tier", 0),
                "counts": previous.get("counts", {}),
            }
            save_guide(self.guide)
            existing = self.scanner.entries.get(key)
            if existing is None or existing["kind"] == "guide":
                self.scanner.add_entry(key, guide_entry(self.guide[key]))
            registered = self.scanner.entries[key]["kind"] == "avalon"
            extra = t("already_registered") if registered else ""
            self.notify(t("layout_saved", name=name, extra=extra))
            self.root.after(0, self.popup.refresh)
            try:
                counts = detector.detect(img)
            except Exception as exc:
                print("Erro na detecção:", exc)
                counts = {}
            tier = read_tier(header_lines) or (existing or {}).get("tier", 0)
            self.root.after(0, self.open_confirm, key, name, tier, counts)
        finally:
            self.busy.release()

    def open_confirm(self, key, name, tier, counts):
        win = tk.Toplevel(self.root)
        win.title(t("confirm_title", name=name))
        win.attributes("-topmost", True)
        win.configure(bg="#14171d", padx=14, pady=12)
        tk.Label(win, text=name, bg="#14171d", fg="white", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(win, text=t("confirm_body"), bg="#14171d", fg="#9aa3b2",
                 font=("Segoe UI", 9)).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        tk.Label(win, text=t("tier"), bg="#14171d", fg="white", font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w")
        tier_var = tk.StringVar(value=str(tier) if tier else "")
        tk.Spinbox(win, values=("", "4", "6", "8"), textvariable=tier_var, width=5, justify="center").grid(row=2, column=1, sticky="e", pady=2)
        tier_var.set(str(tier) if tier else "")
        variables = {}
        for row, (kind, label, color) in enumerate(labels(), start=3):
            tk.Label(win, text=label, bg="#14171d", fg=color, font=("Segoe UI", 10)).grid(row=row, column=0, sticky="w")
            var = tk.StringVar(value=str(counts.get(kind, 0)))
            tk.Spinbox(win, from_=0, to=20, textvariable=var, width=5, justify="center").grid(row=row, column=1, sticky="e", pady=2)
            variables[kind] = var

        def to_int(value):
            try:
                return max(0, int(value))
            except ValueError:
                return 0

        def save():
            confirmed = {kind: to_int(var.get()) for kind, var in variables.items() if to_int(var.get()) > 0}
            self.guide[key]["counts"] = confirmed
            self.guide[key]["tier"] = to_int(tier_var.get())
            save_guide(self.guide)
            if self.scanner.entries.get(key, {}).get("kind") == "guide":
                self.scanner.add_entry(key, guide_entry(self.guide[key]))
            self.popup.refresh()
            self.notify(t("content_saved", name=name))
            win.destroy()

        buttons = tk.Frame(win, bg="#14171d")
        buttons.grid(row=len(LABEL_KEYS) + 3, column=0, columnspan=2, pady=(10, 0), sticky="e")
        tk.Button(buttons, text=t("cancel"), command=win.destroy).pack(side="right", padx=(6, 0))
        tk.Button(buttons, text=t("save"), command=save).pack(side="right")
        win.bind("<Return>", lambda event: save())
        win.bind("<Escape>", lambda event: win.destroy())
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        win.geometry(f"+{(win.winfo_screenwidth() - w) // 2}+{(win.winfo_screenheight() - h) // 2}")
        win.focus_force()

    def toggle_pause(self, icon=None, item=None):
        self.scanner.paused = not self.scanner.paused
        if self.scanner.paused:
            self.root.after(0, self.popup.hide)
        self.notify(t("paused_toast") if self.scanner.paused else t("active_toast"))
        self.root.after(0, self.refresh_panel)

    def open_guide(self, icon=None, item=None):
        GUIDE_DIR.mkdir(exist_ok=True)
        os.startfile(GUIDE_DIR)

    def update_maps(self, icon=None, item=None):
        def work():
            self.notify(t("updating"))
            subprocess.run([str(Path(sys.executable)), "-m", "playwright", "install", "chromium"],
                           capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
            result = subprocess.run([str(Path(sys.executable)), str(FOLDER / "atualizar_mapas.py")],
                                    capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
            if result.returncode != 0:
                print(result.stdout, result.stderr)
                self.notify(t("update_failed"))
                return
            avalons = load_avalons()
            for key, entry in avalons.items():
                self.scanner.add_entry(key, entry)
            self.avalon_count = len(avalons)
            self.notify(t("updated", n=len(avalons)))
            self.root.after(0, self.refresh_panel)

        threading.Thread(target=work, daemon=True).start()

    def open_feedback(self):
        if getattr(self, "feedback_win", None) is not None and self.feedback_win.winfo_exists():
            self.feedback_win.deiconify()
            self.feedback_win.lift()
            self.feedback_win.focus_force()
            return
        bg, card, fg, muted = Panel.BG, Panel.CARD, Panel.FG, Panel.MUTED
        win = tk.Toplevel(self.root)
        self.feedback_win = win
        win.title(t("feedback_window"))
        win.configure(bg=bg, padx=18, pady=16)
        win.resizable(False, False)
        tk.Label(win, text=t("feedback_window"), bg=bg, fg=fg, font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(win, text=t("feedback_intro"), bg=bg, fg=muted, font=("Segoe UI", 10),
                 wraplength=340, justify="left").pack(anchor="w", pady=(2, 10))

        def channel(title, hint, value, button_text, command):
            frame = tk.Frame(win, bg=card, padx=12, pady=10)
            frame.pack(fill="x", pady=(0, 8))
            text = tk.Frame(frame, bg=card)
            text.pack(side="left", fill="x", expand=True)
            tk.Label(text, text=title, bg=card, fg=fg, font=("Segoe UI", 10, "bold")).pack(anchor="w")
            tk.Label(text, text=value, bg=card, fg="#7ad3ff", font=("Segoe UI", 10)).pack(anchor="w")
            tk.Label(text, text=hint, bg=card, fg=muted, font=("Segoe UI", 9)).pack(anchor="w")
            add_hover(tk.Button(frame, text=button_text, command=command, bg="#2c3340", fg=fg,
                                activebackground="#4a5466", activeforeground=fg, relief="flat", bd=0, padx=12,
                                pady=4, font=("Segoe UI", 9, "bold"), cursor="hand2")).pack(side="right")

        def copy_discord():
            self.root.clipboard_clear()
            self.root.clipboard_append(DISCORD_USER)
            self.notify(t("feedback_copied", user=DISCORD_USER))

        channel(t("feedback_discord"), t("feedback_discord_hint"), DISCORD_USER, t("feedback_copy"), copy_discord)
        channel(t("feedback_github"), t("feedback_github_hint"), REPO_URL.replace("https://", ""),
                t("feedback_open"), self.send_feedback)
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        win.geometry(f"{w}x{h}+{(win.winfo_screenwidth() - w) // 2}+{(win.winfo_screenheight() - h) // 2}")
        win.lift()
        win.focus_force()

    def send_feedback(self, icon=None, item=None):
        from urllib.parse import urlencode
        query = urlencode({"title": t("feedback_title"), "body": t("feedback_body", version=APP_VERSION)})
        os.startfile(f"{REPO_URL}/issues/new?{query}")

    def toggle_autostart(self, icon=None, item=None):
        enabled = not autostart_enabled()
        set_autostart(enabled)
        self.notify(t("autostart_on") if enabled else t("autostart_off"))
        self.root.after(0, self.refresh_panel)

    def desktop_shortcut(self, icon=None, item=None):
        ok = create_shortcut(True)
        self.notify(t("shortcut_ok") if ok else t("shortcut_failed"))

    def quit(self, icon=None, item=None):
        if self.tray:
            self.tray.stop()
        self.root.after(0, self.root.destroy)

    def build_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem(lambda item: t("tray_open_panel"), lambda icon, item: self.show_requested.set(), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda item: t("tray_paused"), self.toggle_pause, checked=lambda item: self.scanner.paused),
            pystray.MenuItem(lambda item: t("open_guide"), self.open_guide),
            pystray.MenuItem(lambda item: t("tray_update"), self.update_maps),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda item: t("autostart"), self.toggle_autostart, checked=lambda item: autostart_enabled()),
            pystray.MenuItem(lambda item: t("tray_shortcut"), self.desktop_shortcut),
            pystray.MenuItem(lambda item: t("feedback"), lambda icon, item: self.feedback_requested.set()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda item: t("quit"), self.quit),
        )
        self.tray = pystray.Icon("avalon_hover", Image.open(ICON_PNG), APP_NAME, menu)
        self.tray.run_detached()

    def start_hotkeys(self):
        if self.hotkeys:
            self.hotkeys.stop()
        hotkeys = self.config["hotkeys"]
        self.hotkeys = Hotkeys(
            [(hotkeys["favorite"], self.toggle_favorite), (hotkeys["save"], self.save_layout)],
            self.notify,
        )
        self.hotkeys.start()

    def apply_hotkeys(self, favorite, save):
        if favorite == save:
            return t("hotkeys_equal")
        self.config["hotkeys"] = {"favorite": favorite, "save": save}
        save_config(self.config)
        self.start_hotkeys()
        return t("hotkeys_saved", favorite=hotkey_label(favorite), save=hotkey_label(save))

    def set_language(self, code):
        if code == i18n.current:
            return
        i18n.set_language(code)
        self.config["language"] = code
        save_config(self.config)
        if self.tray:
            self.tray.update_menu()
        self.popup.hide()
        if getattr(self, "feedback_win", None) is not None and self.feedback_win.winfo_exists():
            self.feedback_win.destroy()
        if self.panel is not None and self.panel.win.winfo_exists():
            warned = self.panel.warned
            self.panel.win.destroy()
            self.panel = Panel(self)
            self.panel.warned = warned
            self.panel.show()
        self.notify(t("language_changed"))

    def show_panel(self):
        if self.panel is None or not self.panel.win.winfo_exists():
            self.panel = Panel(self)
        self.panel.show()

    def refresh_panel(self):
        if self.panel is not None and self.panel.win.winfo_exists():
            self.panel.refresh()

    def run(self, show_panel=True):
        self.scanner.start()
        self.start_hotkeys()
        self.build_tray()
        threading.Thread(target=wait_show_requests, args=(self.show_requested.set,), daemon=True).start()
        self.panel = Panel(self)
        self.panel.win.withdraw()
        if not MAPS_FILE.exists():
            self.root.after(1500, self.notify, t("first_maps"))
            self.root.after(2000, self.update_maps)
        if show_panel:
            self.root.after(200, self.show_panel)
        else:
            self.root.after(500, self.notify, t("running"))

        def keep_alive():
            if self.show_requested.is_set():
                self.show_requested.clear()
                self.show_panel()
            if self.feedback_requested.is_set():
                self.feedback_requested.clear()
                self.open_feedback()
            self.root.after(300, keep_alive)

        keep_alive()
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            pass
        if self.tray:
            self.tray.stop()
        os._exit(0)


def install():
    in_folder = create_shortcut(False)
    on_desktop = create_shortcut(True)
    print(f"Atalho na pasta: {'ok' if in_folder else 'falhou'}")
    print(f"Atalho na área de trabalho: {'ok' if on_desktop else 'falhou'}")


if __name__ == "__main__":
    if "--instalar" in sys.argv:
        install()
        sys.exit(0)
    if already_running():
        signal_running_instance()
        sys.exit(0)
    if "--primeira-vez" in sys.argv:
        create_shortcut(True)
    App().run(show_panel="--minimizado" not in sys.argv)
