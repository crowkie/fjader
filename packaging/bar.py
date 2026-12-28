"""Use the title bar of a real web app window on Windows with the mouse."""
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import sys
import threading
import time

if not os.environ.get("FJADER_INSTALLED"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fjader import browsers, core, windows, wolf
from PIL import ImageGrab
import psutil
import win32api
import win32con
import win32gui
import win32process

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
CAPTION, MAXIMIZE = 2, 9  # HTCAPTION, HTMAXBUTTON
problems = []


def check(name, good, detail=""):
    print("ok  " if good else "FAIL", name, detail, flush=True)
    if not good:
        problems.append(name)


def wait(test, seconds=10):
    until = time.monotonic() + seconds
    while not test() and time.monotonic() < until:
        time.sleep(.1)
    return bool(test())


def shot(name, box=None):
    ImageGrab.grab(box).save(OUT / f"{name}.png")


def window(app):
    found = []

    def collect(hwnd, _):
        try:
            if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == "MozillaWindowClass":
                process = psutil.Process(win32process.GetWindowThreadProcessId(hwnd)[1])
                if windows.matches_profile(process.cmdline(), app.directory):
                    found.append(hwnd)
        except psutil.Error:
            pass
        return True
    win32gui.EnumWindows(collect, None)
    return found[0] if found else None


def kinds(hwnd, y):
    """What Windows is told about every point on one line of the bar."""
    left, _, right, _ = win32gui.GetWindowRect(hwnd)
    result = {}
    for x in range(max(left, 0), min(right, win32api.GetSystemMetrics(0))):
        kind = win32gui.SendMessage(hwnd, win32con.WM_NCHITTEST, 0, (y << 16) | (x & 0xffff))
        result.setdefault(kind, []).append(x)
    return result


def click(times=1):
    for _ in range(times):
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)


def move(x, y):
    win32api.SetCursorPos((x - 2, y))
    time.sleep(.05)
    win32api.SetCursorPos((x, y))
    time.sleep(.3)


def middle(points):
    return points[len(points) // 2]


def same(box, action):
    """Whether part of the screen looks the same after an action."""
    before = ImageGrab.grab(box).tobytes()
    action()
    return ImageGrab.grab(box).tobytes() == before


def hover(x, y):
    move(x, y)
    time.sleep(1.4)


def run(browser, address):
    app = core.App(core.new_id(), "Example", address, core.new_id(), browser=browser)
    core.save(app)
    # Firefox covers a new profile with its welcome, which also blocks the buttons.
    app.directory.mkdir(parents=True, exist_ok=True)
    (app.directory / "prefs.js").write_text('user_pref("browser.preonboarding.enabled", false);\n')
    wolf.launch(app.id)
    check(f"{browser} opens", wait(lambda: window(app), 60))
    hwnd = window(app)
    if not hwnd:
        return shot(f"{browser}-missing")
    time.sleep(5)
    win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 150, 120, 1000, 600, 0)

    def state(wanted):
        done = wait(lambda: win32gui.GetWindowPlacement(hwnd)[1] == wanted, 4)
        time.sleep(1)
        return done

    def buttons():
        """The other buttons are as wide as the one Windows knows about."""
        top = max(win32gui.GetWindowRect(hwnd)[1], 0)
        parts = kinds(hwnd, top + 24)
        print({kind: (min(x), max(x), len(x)) for kind, x in parts.items()}, flush=True)
        if MAXIMIZE not in parts or CAPTION not in parts:
            shot(f"{browser}-error")
            raise SystemExit(f"{browser}: Windows does not know the maximize button")
        x = middle(parts[MAXIMIZE])
        return top + 24, x - len(parts[MAXIMIZE]), x, x + len(parts[MAXIMIZE])

    time.sleep(1.5)
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    y, minimize, maximize, close = buttons()
    shot(f"{browser}-window", (left - 20, top - 20, right + 20, bottom + 20))
    move(left + 300, top + 300)
    for name, x in (("minimize", minimize), ("maximize", maximize), ("close", close)):
        clear = same((right - 300, top + 50, right - 30, top + 130), lambda x=x: hover(x, y))
        shot(f"{browser}-{name}", (right - 330, top - 10, right + 30, top + 130))
        check(f"{browser} {name} button covers nothing", clear)
    move(left + 300, y)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0)
    for step in range(12):
        win32api.SetCursorPos((left + 300 + step * 10, y + step * 5))
        time.sleep(.03)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0)
    time.sleep(.7)
    moved = win32gui.GetWindowRect(hwnd)
    check(f"{browser} moves when the bar is dragged", moved[0] - left > 80 and moved[1] - top > 30, str(moved))
    move(moved[0] + 300, moved[1] + 24)
    click(2)
    check(f"{browser} maximizes on a double click", state(3))
    width = win32api.GetSystemMetrics(0)
    shot(f"{browser}-maximized", (width - 700, 0, width, 200))
    y, minimize, maximize, close = buttons()
    move(maximize, y)
    click()
    check(f"{browser} restores with its button", state(1))
    y, minimize, maximize, close = buttons()
    move(maximize, y)
    click()
    check(f"{browser} maximizes with its button", state(3))
    y, minimize, maximize, close = buttons()
    move(minimize, y)
    click()
    check(f"{browser} minimizes with its button", wait(lambda: win32gui.IsIconic(hwnd), 4))
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    check(f"{browser} comes back maximized", state(3))
    move(width - 1, 0)
    click()
    check(f"{browser} closes from the corner of the screen", wait(lambda: not window(app), 10))

    def ended():
        try:
            wolf.available(app.directory)
        except ValueError:
            return False
        return True
    check(f"{browser} ends when its window closes", wait(ended, 15))
    wolf.launch(app.id)
    if wait(lambda: window(app), 30):
        time.sleep(4)
        hwnd = window(app)
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        time.sleep(1)
        win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 150, 120, 1000, 600, 0)
        time.sleep(1.5)
        y, minimize, maximize, close = buttons()
        move(close, y)
        click()
    check(f"{browser} closes with its button", wait(lambda: not window(app), 10))


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b'<!doctype html><title>Page</title><body style="background:#234">')

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    from win32com.client import Dispatch
    Dispatch("Shell.Application").MinimizeAll()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    found = [name for name in sys.argv[2:] or browsers.options() if browsers.installed(name)]
    print("browsers", found, flush=True)
    for name in found:
        run(name, f"http://127.0.0.1:{server.server_port}/")
    sys.exit(bool(problems or not found))
