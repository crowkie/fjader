"""Run the real GTK manager on Windows and save pictures of the screen."""
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

if not os.environ.get("FJADER_INSTALLED"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fjader import browsers, core, icons, language, ui
from fjader.ui import Adw, GLib, Gtk
from PIL import ImageGrab

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
failed = []


def log(*text):
    print(*text, flush=True)


def shot(name):
    ImageGrab.grab().save(OUT / f"{name}.png")
    log("picture", name)


def steps(app):
    window = app.get_active_window()
    yield 2500
    log("renderer", type(window.get_renderer()).__name__, "scale", window.get_scale_factor(),
        "dark", Adw.StyleManager.get_default().get_dark(), "font", Gtk.Settings.get_default().get_property("gtk-font-name"),
        "layout", Gtk.Settings.get_default().get_property("gtk-decoration-layout"),
        "animations", Gtk.Settings.get_default().get_property("gtk-enable-animations"),
        "rehearsed", hasattr(window, "rehearsal"))
    shot("1-manager")
    window.languages.get_first_child().emit("clicked")
    yield 900
    shot("2-language")
    window.languages.get_first_child().emit("clicked")
    yield 500
    frames = []

    def tick(_, clock):
        frames.append(time.perf_counter() * 1000)
        return True

    def smooth(name):
        """Report the real time between frames. The clock's own time is evened out."""
        gaps = sorted(b - a for a, b in zip(frames, frames[1:]))
        if gaps:
            log("animation", name, "frames", len(frames), "typical", round(gaps[len(gaps) // 2], 1), "slow",
                round(gaps[int(len(gaps) * .9)], 1), "longest", round(gaps[-1], 1), "ms")
        frames.clear()
    window.add_tick_callback(tick)
    for turn in (1, 2):
        frames.clear()
        editor = ui.Editor(window)
        editor.present(window)
        yield 500
        smooth(f"editor {turn}")
        editor.force_close()
        yield 600
    frames.clear()
    window.menu.popup()
    yield 400
    smooth("menu")
    window.menu.popdown()
    yield 400
    editor = ui.Editor(window)
    editor.present(window)
    yield 130
    shot("3-animation")
    yield 1000
    shot("3-editor")
    editor.name.set_text("Example")
    editor.address.set_text("https://example.org/")
    before = {a.id for a in core.apps()}
    editor.save()
    yield 1500
    shot("4-extensions")
    new = next(a for a in core.apps() if a.id not in before)
    log("saved", new.name, "browser", new.browser, "shortcuts", sorted(p.name for p in core.MENU.glob("*.lnk")))
    dialog = window.get_visible_dialog()
    if dialog:
        dialog.force_close()
    yield 700
    window.menu.popup()
    yield 900
    shot("5-menu")
    window.menu.popdown()
    yield 400
    window.maximize()
    yield 1200
    shot("6-maximized")
    window.unmaximize()
    yield 700
    shot("6-list")
    miruro = next(a for a in core.apps() if a.name == "Miruro")
    window.start(miruro)
    yield 25000
    shot("7-launched")
    log("dialog after launch", type(window.get_visible_dialog()).__name__)


def drive(app, running):
    try:
        delay = next(running)
    except StopIteration:
        app.quit()
        return False
    except Exception:
        failed.append(traceback.format_exc())
        shot("error")
        app.quit()
        return False
    GLib.timeout_add(delay, drive, app, running)
    return False


if __name__ == "__main__":
    os.umask(0o077)
    language.select(sys.argv[2] if len(sys.argv) > 2 else "sv")
    from win32com.client import Dispatch
    Dispatch("Shell.Application").MinimizeAll()
    for name, address in () if core.apps() else (("GitHub", "https://github.com/"), ("Wikipedia", "https://sv.wikipedia.org/"), ("Miruro", "https://miruro.cx/"),
                          ("OpenStreetMap", "https://www.openstreetmap.org/")):
        item = core.App(core.new_id(), name, address, core.new_id(), browser=browsers.default())
        try:
            picture = icons.fetch(address)
        except Exception as exc:
            log("no icon", name, exc)
            picture = None
        core.save(item, picture)
        if picture and name == "Miruro":
            (OUT / "miruro-logo.png").write_bytes(picture)
    log("browser", browsers.default(), browsers.native(browsers.default()))
    activate = Adw.Application.run

    def run(self, args):
        self.connect_after("activate", lambda app: drive(app, steps(app)))
        return activate(self, args)
    Adw.Application.run = run
    started = time.perf_counter()
    ui.run()
    log("ran for", round(time.perf_counter() - started), "s")
    for text in failed:
        log(text)
    sys.exit(bool(failed))
