"""GTK is only loaded by the manager and interactive dialogs."""
from . import language
from .language import tr
import os
import threading
import webbrowser
from pathlib import Path
import gi
gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gtk, GLib, Gdk, Gio, Graphene, Gsk
from . import core, icons, wolf, browsers, extensions, palette, transfer, updates


def describe(item, label):
    """Name a control for screen readers. A tooltip would cover what is below it."""
    item.update_property([Gtk.AccessibleProperty.LABEL], [label])


def button(label, callback, icon=None, style=None):
    item = Gtk.Button(valign=Gtk.Align.CENTER)
    if icon:
        describe(item, label)
        item.set_icon_name(icon)
        item.add_css_class("flat")
        item.add_css_class("glyph")
    else:
        item.set_label(label)
    if style:
        item.add_css_class(style)
    item.connect("clicked", lambda *_: callback())
    return item


def themed(*names):
    """Pick the first icon the desktop theme has. Breeze lacks some Adwaita names."""
    display = Gdk.Display.get_default()
    theme = Gtk.IconTheme.get_for_display(display) if display else None
    return next((name for name in names if theme and theme.has_icon(name)), names[-1])


def default_icon():
    return themed("se.fjader.Manager", "web-browser-symbolic", "applications-internet")


def load_motion():
    """Load the manager's icons and motion.

    GTK itself ignores the animations when the desktop has turned them off.

    KDE themes are installed as the user's own style sheet, which outranks an
    application's. Go one step above so the menu colours stay readable.
    """
    display = Gdk.Display.get_default()
    theme = Gtk.IconTheme.get_for_display(display)
    theme.add_search_path(str(core.ROOT / "glyphs"))
    if core.WINDOWS:
        # Nothing installs the app's own icon there, and the bar follows the desktop.
        theme.add_search_path(str(core.ROOT.parent))
        Gtk.Window.set_default_icon_name("se.fjader.Manager")
        settings = Gtk.Settings.get_default()
        settings.set_property("gtk-decoration-layout", "icon:minimize,maximize,close")
        # GTK reads the old 9 point size. Windows 11 uses 14 pixels.
        settings.set_property("gtk-font-name", "Segoe UI 10.5")
    provider = Gtk.CssProvider()
    provider.load_from_path(str(core.ROOT / "motion.css"))
    Gtk.StyleContext.add_provider_for_display(
        display, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
    colours = Gtk.CssProvider()
    style = Adw.StyleManager.get_default()

    def paint(*_):
        # High contrast is there to be seen better, so leave its colours alone.
        colours.load_from_string("" if style.get_high_contrast() else palette.css(style.get_dark()))
    style.connect("notify::dark", paint)
    style.connect("notify::high-contrast", paint)
    paint()
    Gtk.StyleContext.add_provider_for_display(
        display, colours, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)


def draw_whole_frames(window):
    """Stop moving text from leaving a trail.

    GTK repaints only what it thinks has changed, but hinted letters can reach
    one pixel outside their measured area. It reads this option when the first
    window gets its renderer. Restore the environment right after, to keep the
    option away from the browsers that Fjäder starts.
    """
    if core.WINDOWS:
        # GTK 4.24 always draws with the processor there, so leave out what stays the
        # same. Its GDK_DEBUG=dcomp uses the graphics card, but frames menus in black.
        window.realize()
        return
    before = os.environ.get("GSK_DEBUG")
    os.environ["GSK_DEBUG"] = f"{before},full-redraw" if before else "full-redraw"
    try:
        window.realize()
    finally:
        if before is None:
            del os.environ["GSK_DEBUG"]
        else:
            os.environ["GSK_DEBUG"] = before


class Scroller(Gtk.ScrolledWindow):
    """Glide to a new position when a mouse wheel is turned.

    GTK already follows a finger on a touchpad, but jumps for each wheel step.
    """
    def __init__(self, **options):
        super().__init__(**options)
        self.goal = 0
        adjustment = self.get_vadjustment()
        self.motion = Adw.SpringAnimation.new(
            self, 0, 0, Adw.SpringParams.new(1, 1, 420),
            Adw.PropertyAnimationTarget.new(adjustment, "value"))
        self.motion.set_clamp(True)
        wheel = Gtk.EventControllerScroll(
            flags=Gtk.EventControllerScrollFlags.VERTICAL,
            propagation_phase=Gtk.PropagationPhase.CAPTURE)
        wheel.connect("scroll", self.turned)
        self.add_controller(wheel)

    def turned(self, wheel, _, steps):
        event = wheel.get_current_event()
        # A menu that opens from this page scrolls by itself.
        inside = event and event.get_surface() == self.get_native().get_surface()
        if not inside or wheel.get_unit() != Gdk.ScrollUnit.WHEEL or wheel.get_current_event_state() & (
                Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK):
            self.motion.pause()
            return False
        return self.glide(steps)

    def glide(self, steps):
        adjustment = self.get_vadjustment()
        end = adjustment.get_upper() - adjustment.get_page_size()
        if end <= 0:
            return False
        moving = self.motion.get_state() == Adw.AnimationState.PLAYING
        start = self.goal if moving else adjustment.get_value()
        self.goal = min(end, max(0, start + steps * adjustment.get_page_size() ** (2 / 3) * 1.4))
        # Keep the current speed, so quick turns feel like one movement.
        speed = self.motion.get_velocity() if moving else 0
        self.motion.pause()
        self.motion.set_value_from(adjustment.get_value())
        self.motion.set_value_to(self.goal)
        self.motion.set_initial_velocity(speed)
        self.motion.play()
        return True


def animate_menus(widget):
    """Let every menu inside a widget grow into place where the desktop does not."""
    if not core.WINDOWS:
        return
    if isinstance(widget, Gtk.Popover):
        widget.connect("show", lambda menu: menu.add_css_class("opening"))
        widget.connect("closed", lambda menu: menu.remove_css_class("opening"))
    child = widget.get_first_child()
    while child:
        animate_menus(child)
        child = child.get_next_sibling()


def padded():
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20,
                   margin_top=16, margin_bottom=28, margin_start=18, margin_end=18)


def toolbar(body, title, start=None, end=None, width=680):
    bar = Adw.HeaderBar(title_widget=Adw.WindowTitle(title=title))
    if start:
        bar.pack_start(start)
    if end:
        bar.pack_end(end)
    view = Adw.ToolbarView()
    view.add_top_bar(bar)
    clamp = Adw.Clamp(maximum_size=width, child=body)
    view.set_content(Scroller(child=clamp, vexpand=True,
                              hscrollbar_policy=Gtk.PolicyType.NEVER))
    return view


def alert(parent, message):
    dialog = Adw.AlertDialog(heading=tr("Something went wrong"), body=str(message))
    dialog.add_response("ok", tr("Close"))
    dialog.present(parent)


def group(box, title, *rows, note=None):
    section = Adw.PreferencesGroup(title=title)
    if note:
        section.set_description(note)
    box.append(section)
    for row in rows:
        section.add(row)
    return section


def external(address):
    if core.WINDOWS:
        webbrowser.open(core.url(address))
    else:
        Gio.AppInfo.launch_default_for_uri(core.url(address), None)


class Editor(Adw.Dialog):
    def __init__(self, owner, app=None):
        super().__init__(title=tr("Edit web app") if app else tr("New web app"),
                         content_width=530, content_height=750)
        self.owner, self.app, self.image = owner, app, None
        self.uid = app.id if app else core.new_id()
        body = padded()
        self.name = Adw.EntryRow(title=tr("Name"), text=app.name if app else "")
        self.address = Adw.EntryRow(title=tr("Web address"), text=app.address if app else "https://")
        self.add_css_class("motion")
        self.preview = Gtk.Image(pixel_size=36, icon_name=default_icon())
        if app and app.icon.exists():
            self.preview.set_from_file(str(app.icon))
        row = Adw.ActionRow(title=tr("Icon"))
        row.add_prefix(self.preview)
        self.fetch = button(tr("Fetch from website"), self.download, "fjader-download-symbolic")
        row.add_suffix(self.fetch)
        row.add_suffix(button(tr("Choose PNG or SVG"), self.choose, "fjader-image-symbolic"))
        row.add_suffix(button(tr("Reset icon"), lambda: self.show_image(b""), "fjader-reset-symbolic"))
        group(body, tr("Website"), self.name, self.address, row,
              note=tr("Use the arrow to fetch an icon or the picture to choose a local image."))
        self.width_row = Adw.SpinRow.new_with_range(360, 7680, 10)
        self.height_row = Adw.SpinRow.new_with_range(320, 4320, 10)
        for spin, title, value in [(self.width_row, tr("Width (px)"), app.width if app else 1200),
                                   (self.height_row, tr("Height (px)"), app.height if app else 820)]:
            spin.set_title(title)
            spin.set_value(value)
        self.header_switch = Adw.SwitchRow(
            title=tr("Compact title bar"),
            subtitle=tr("Show the app icon and name. Turn off to use the system title bar."),
            active=app.modern_header if app else True)
        self.address_switch = Adw.SwitchRow(
            title=tr("Always show the address"),
            subtitle=tr("Shows which site you are on. Otherwise press Ctrl+L to see it."),
            active=app.show_address if app else False)
        group(body, tr("Window"), self.header_switch, self.address_switch, self.width_row, self.height_row)

        self.all_apps = core.apps()
        self.browser_ids = browsers.options()
        self.browser = Adw.ComboRow(title=tr("Browser"),
            model=Gtk.StringList.new([browsers.LABELS[b] for b in self.browser_ids]),
            selected=self.browser_ids.index(app.browser if app else browsers.default()))
        self.combo = Adw.ComboRow(title=tr("Profile"), use_markup=False)
        self.keep = Adw.SwitchRow(title=tr("Keep cookies and history"),
                                  subtitle=tr("Also keep local site data between launches."))
        self.require_ubo = Adw.SwitchRow(title=tr("Block launch without confirmed protection"),
                                         subtitle=tr("Optional check. This does not turn uBlock Origin on or off."),
                                         active=app.require_ubo if app else False)
        self.info = Adw.ActionRow(title="uBlock Origin", use_markup=False)
        self.combo.connect("notify::selected", self.change_profile)
        self.browser.connect("notify::selected", self.change_browser)
        self.change_browser()
        group(body, tr("Browser and profile"), self.browser, self.combo, self.keep, self.info, self.require_ubo,
              note=tr("Each browser has separate profiles. Shared profiles share extensions and logins. Open one app at a time per profile."))
        if app:
            body.append(button(tr("Remove web app…"), self.confirm, style="destructive-action"))
        self.commit = button(tr("Save") if app else tr("Create"), self.save, style="suggested-action")
        animate_menus(body)
        self.set_child(toolbar(body, self.get_title(), end=self.commit))

    def change_browser(self, *_):
        self.engine = self.browser_ids[self.browser.get_selected()]
        current = self.app.profile if self.app and self.engine == self.app.browser else self.uid
        self.profiles = [current]
        labels = [tr("Current profile") if self.app and self.engine == self.app.browser else tr("Separate profile")]
        for other in self.all_apps:
            if other.browser == self.engine and other.profile not in self.profiles:
                self.profiles.append(other.profile)
                labels.append(tr("Share with ") + other.name)
        if self.app:
            self.profiles.append(core.new_id())
            labels.append(tr("New separate profile"))
        self.combo.set_model(Gtk.StringList.new(labels))
        self.combo.set_selected(0)
        self.change_profile()

    def change_profile(self, *_):
        if self.combo.get_selected() >= len(self.profiles):
            return
        pid = self.profiles[self.combo.get_selected()]
        members = [a for a in self.all_apps if a.profile == pid and a.browser == self.engine]
        others = [a.name for a in members if a.id != self.uid]
        self.keep.set_sensitive(not others)
        self.keep.set_active(members[0].keep if members else True)
        state = wolf.ublock(members[0]) if members else ""
        status = {wolf.ExtensionState.ACTIVE: tr("On automatically in this profile"), wolf.ExtensionState.DISABLED: tr("Disabled in browser"),
                  wolf.ExtensionState.UNKNOWN: tr("Not confirmed")}.get(state, tr("Automatic when available. Use Extensions after saving."))
        if others:
            status += tr(" · Shared with ") + ", ".join(others)
        self.info.set_subtitle(status)

    def show_image(self, image):
        if image:
            self.preview.set_from_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(image)))
        else:
            self.preview.set_from_icon_name(default_icon())
        self.image = image
        # Drop the class for one frame so a second icon animates as well.
        self.preview.remove_css_class("pop")
        GLib.idle_add(self.preview.add_css_class, "pop")

    def choose(self):
        def selected(dialog, result):
            try:
                path = Path(dialog.open_finish(result).get_path())
                with path.open("rb") as stream:
                    self.show_image(icons.convert(stream.read(icons.LIMIT+1), path.suffix.lower() == ".svg"))
            except GLib.Error as exc:
                if not exc.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                    alert(self, exc)
            except Exception as exc:
                alert(self, exc)
        filt = Gtk.FileFilter()
        filt.add_mime_type("image/png")
        filt.add_mime_type("image/svg+xml")
        filt.add_mime_type("image/vnd.microsoft.icon")
        dialog = Gtk.FileDialog(title=tr("Select an icon"), default_filter=filt)
        dialog.open(self.owner, None, selected)

    def download(self):
        address = self.address.get_text().strip()
        pid = self.profiles[self.combo.get_selected()]
        directory = next((a.directory for a in self.all_apps
                          if a.profile == pid and a.browser == self.engine), None)
        self.fetch.set_sensitive(False)
        self.commit.set_sensitive(False)

        def finish(image, error):
            self.fetch.set_sensitive(True)
            self.commit.set_sensitive(True)
            if self.get_root() and self.address.get_text().strip() == address:
                if error:
                    alert(self, error)
                else:
                    self.show_image(image)
            return False

        def worker():
            try:
                GLib.idle_add(finish, icons.fetch(address, directory), None)
            except Exception as exc:
                GLib.idle_add(finish, None, str(exc))
        threading.Thread(target=worker, daemon=True).start()

    def save(self):
        try:
            if not browsers.installed(self.engine):
                raise ValueError(tr("Install {browser} or choose another browser.").format(browser=browsers.LABELS[self.engine]))
            app = core.App(self.uid, self.name.get_text().strip(), core.site_address(self.address.get_text()),
                           self.profiles[self.combo.get_selected()], int(self.width_row.get_value()),
                           int(self.height_row.get_value()), self.keep.get_active(),
                           self.require_ubo.get_active(), modern_header=self.header_switch.get_active(),
                           browser=self.engine, show_address=self.address_switch.get_active(),
                           auto_icon=bool(self.app and self.app.auto_icon and self.image is None
                                          and self.app.address == self.address.get_text().strip()))
            core.save(app, self.image)
            self.owner.refresh()
            self.close()
            if not self.app:
                Extensions(self.owner, app).present(self.owner)
        except Exception as exc:
            alert(self, exc)

    def confirm(self):
        shared = any(a.directory == self.app.directory and a.id != self.uid for a in self.all_apps)
        dialog = Adw.AlertDialog(heading=tr("Remove ") + self.app.name + "?",
                                 body=tr("The shared profile will be kept.") if shared else
                                 tr("The app will disappear from the menu. You can also delete all profile data."))
        purge = Gtk.CheckButton(label=tr("Also delete the profile and logins"))
        if not shared:
            dialog.set_extra_child(purge)
        dialog.add_response("cancel", tr("Cancel"))
        dialog.add_response("remove", tr("Remove"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        def respond(_, answer):
            if answer == "remove":
                try:
                    wolf.remove(self.app, purge.get_active())
                    self.owner.refresh()
                    self.close()
                except Exception as exc:
                    alert(self, exc)
        dialog.connect("response", respond)
        dialog.present(self)


class Extensions(Adw.Dialog):
    """Choose which installed extensions an app uses."""
    def __init__(self, owner, app):
        super().__init__(title=tr("Extensions"), content_width=530, content_height=620)
        self.owner, self.app = owner, app
        self.add_css_class("motion")
        body = padded()
        self.switches = {}
        rows = []
        for item in extensions.catalogue(app):
            row = Adw.SwitchRow(use_markup=False, title=item.name, subtitle=extensions.caption(item),
                                subtitle_lines=2, active=item.enabled, sensitive=not item.locked)
            picture = Gtk.Image(pixel_size=32, icon_name="fjader-extension-symbolic")
            data = extensions.icon(item)
            if data:
                picture.set_from_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)))
            row.add_prefix(picture)
            self.switches[item.id] = row
            rows.append(row)
        if not rows:
            rows.append(Adw.ActionRow(title=tr("No extensions found in your browsers")))
        group(body, GLib.markup_escape_text(app.name), *rows, note=GLib.markup_escape_text(extensions.note(app)))
        self.pages = [(tr("Browser's extension page"), tr("Find, update and remove extensions. Opens the app's profile."), False)]
        if extensions.UBO not in self.switches and wolf.extension_info(app)[1]:
            self.pages.insert(0, (tr("Install uBlock Origin"), wolf.extension_info(app)[0], True))
        more = []
        for title, subtitle, install in self.pages:
            row = Adw.ActionRow(title=title, subtitle=subtitle, activatable=True)
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.connect("activated", lambda *_, ubo=install: self.browse(ubo))
            more.append(row)
        group(body, tr("More"), *more)
        self.set_child(toolbar(body, self.get_title(), end=button(tr("Done"), self.save, style="suggested-action")))

    def save(self):
        try:
            changed = extensions.apply(self.app, {uid for uid, row in self.switches.items() if row.get_active()})
        except Exception as exc:
            alert(self, exc)
            return False
        self.owner.refresh()
        self.close()
        if changed:
            self.owner.toast.add_toast(Adw.Toast(title=tr("Extensions saved")))
        return True

    def browse(self, install):
        if self.save():
            self.owner.start(self.app, True, install_ubo=install)


class Stage(Gtk.Widget):
    """Places a page where a dialog would be, at any point of its animation."""
    def __init__(self, page):
        super().__init__(overflow=Gtk.Overflow.HIDDEN, can_target=False, can_focus=False)
        # The same style names as a real dialog, so it is drawn the same way.
        sheet = Adw.Bin(css_name="sheet", css_classes=["background"], child=page, overflow=Gtk.Overflow.HIDDEN)
        self.dialog = Adw.Bin(css_name="dialog", css_classes=["motion", "floating"],
                              child=Adw.Bin(css_name="floating-sheet", child=sheet))
        self.dialog.set_parent(self)
        self.scale = 1

    def do_measure(self, orientation, size):
        self.dialog.measure(orientation, -1)
        return 0, 0, -1, -1

    def do_size_allocate(self, width, height, _):
        w, h = min(530, width), max(200, height - 40)
        place = Graphene.Point().init((width - w*self.scale) / 2, (height - h*self.scale) / 2)
        self.dialog.allocate(w, h, -1, Gsk.Transform.new().translate(place).scale(self.scale, self.scale))

    def do_dispose(self):
        if self.dialog:
            self.dialog.unparent()
            self.dialog = None


class Echo(Gtk.Widget):
    """Draws a copy of the main page, scrolled to any position."""
    def __init__(self, page):
        super().__init__(overflow=Gtk.Overflow.HIDDEN, can_target=False)
        self.page, self.scrolled = page, 0

    def do_snapshot(self, snapshot):
        body = self.page.get_child()
        body = body.get_child() if isinstance(body, Gtk.Viewport) else body
        found, place = body.compute_point(self, Graphene.Point().init(0, 0))
        if found:
            snapshot.translate(Graphene.Point().init(place.x, place.y - self.scrolled))
            Gtk.WidgetPaintable(widget=body).snapshot(snapshot, body.get_width(), body.get_height())


class Rehearsal:
    """Draw the dialogs once beneath the page, so their first use is smooth.

    The graphics driver prepares a small program for every new kind of drawing.
    That can take a third of a second in the middle of an animation. Drivers
    remember the result, but start over after an update. Only what the window
    itself draws counts, so the page gets a nearly solid background and covers
    the dialogs. Wait whenever the mouse or keyboard is used.
    """
    STEPS = ((.83, .4, 0), (.95, .9, 0), (.99, 1, 0), (1, 1, 0), (1, 1, 30.4))

    def __init__(self, owner):
        self.owner, self.stack, self.touched = owner, owner.stack, 0
        self.pages, self.steps, self.stage = [Editor, Extensions], [], None
        self.scrolls = [3, 12, 45, 110]
        self.input = Gtk.EventControllerLegacy(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        self.input.connect("event", self.touch)
        owner.add_controller(self.input)
        self.timer = GLib.timeout_add(80, self.step)

    def touch(self, *_):
        self.touched = GLib.get_monotonic_time()
        return False

    def step(self):
        if GLib.get_monotonic_time() - self.touched < 400_000:
            return True
        # A real dialog does the same work, and a new language replaces the page.
        if (self.owner.get_visible_dialog() or self.stack is not self.owner.stack
                or not self.owner.get_mapped()):
            return self.finish()
        if self.scrolls:
            if not isinstance(self.stage, Echo):
                self.stage = Echo(self.owner.page)
                self.stack.set_child(self.stage)
                self.owner.cover.add_css_class("rehearsing")
            self.stage.scrolled = self.scrolls.pop(0)
            self.stage.queue_draw()
            return True
        if not self.steps:
            if not self.pages:
                return self.finish()
            dialog = self.pages.pop(0)(self.owner, next(iter(core.apps()), None) or core.App(
                core.new_id(), "Fjäder", "https://example.org/", core.new_id()))
            page = dialog.get_child()
            dialog.set_child(None)
            self.scroller = page.get_content()
            self.stage = Stage(page)
            self.stack.set_child(self.stage)
            self.steps = list(self.STEPS)
        self.stage.scale, opacity, scrolled = self.steps.pop(0)
        self.stage.dialog.set_opacity(opacity)
        self.scroller.get_vadjustment().set_value(scrolled)
        self.stage.queue_allocate()
        return True

    def finish(self):
        self.stack.set_child(None)
        self.owner.cover.remove_css_class("rehearsing")
        self.owner.remove_controller(self.input)
        self.stage = self.scroller = None
        self.timer = 0
        return False


def rehearse(owner):
    renderer = owner.get_renderer()
    if (Gtk.Settings.get_default().get_property("gtk-enable-animations") and owner.get_mapped()
            and renderer and "Cairo" not in type(renderer).__name__):
        owner.rehearsal = Rehearsal(owner)
    return False


class Manager(Adw.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title="Fjäder", default_width=690, default_height=610)
        self.add_css_class("motion")
        if core.WINDOWS:
            self.add_css_class("windows")
        self.shown, self.launching, self.state = set(), None, None
        for name, callback in (("new", lambda: Editor(self).present(self)), ("find", lambda: self.search.grab_focus()),
                               ("export", self.export), ("import", self.restore), ("updates", self.check_updates)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, run=callback: run())
            self.add_action(action)
        shortcuts = Gtk.ShortcutController(scope=Gtk.ShortcutScope.MANAGED)
        for keys, name in (("<Control>n", "win.new"), ("<Control>f", "win.find")):
            shortcuts.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string(keys), Gtk.NamedAction.new(name)))
        self.add_controller(shortcuts)
        self.build()
        self.connect("notify::is-active", lambda *_: self.refresh() if self.is_active() else None)
        draw_whole_frames(self)

    def build(self, query=""):
        self.body = padded()
        self.search = Gtk.SearchEntry(placeholder_text=tr("Search by name or website"))
        self.search.set_text(query)
        self.search.connect("search-changed", lambda *_: self.refresh())
        self.body.append(self.search)
        self.section = None
        self.shown = set()
        self.toast = Adw.ToastOverlay()
        add = button(tr("New web app"), lambda: Editor(self).present(self), "fjader-add-symbolic", "suggested-action")
        add.remove_css_class("flat")
        add.add_css_class("fab")
        link = button(tr("Open copied link…"), lambda: link_dialog(self), "fjader-link-symbolic")
        tools = Gtk.Box(spacing=6)
        tools.append(link)
        self.languages = Gtk.DropDown.new_from_strings(language.labels())
        describe(self.languages, tr("Language"))
        self.languages.set_valign(Gtk.Align.CENTER)
        self.languages.set_selected(language.OPTIONS.index(language.preference()))
        self.languages.connect("notify::selected", self.change_language)
        tools.append(self.languages)
        menu = Gio.Menu()
        backup = Gio.Menu()
        backup.append(tr("Export apps…"), "win.export")
        backup.append(tr("Import apps…"), "win.import")
        menu.append_section(None, backup)
        about = Gio.Menu()
        about.append(tr("Check for updates"), "win.updates")
        menu.append_section(None, about)
        end = Gtk.Box(spacing=6)
        end.append(add)
        self.menu = Gtk.MenuButton(icon_name="fjader-menu-symbolic", menu_model=menu, css_classes=["glyph"],
                                   valign=Gtk.Align.CENTER)
        describe(self.menu, tr("More"))
        end.append(self.menu)
        view = toolbar(self.body, "Fjäder", tools, end)
        view.add_css_class("main")
        self.page = view.get_content()
        self.toast.set_child(view)
        # The rehearsal is drawn beneath the page.
        self.stack = Gtk.Overlay()
        self.cover = Adw.Bin(css_classes=["cover"], can_target=False)
        self.stack.add_overlay(self.cover)
        self.stack.add_overlay(self.toast)
        self.stack.set_measure_overlay(self.toast, True)
        self.set_content(self.stack)
        animate_menus(view)
        self.refresh()

    def change_language(self, combo, _):
        index = combo.get_selected()
        if index >= len(language.OPTIONS) or combo is not self.languages:
            return
        try:
            language.select(language.OPTIONS[index])
        except OSError as exc:
            alert(self, exc)
        self.build(self.search.get_text())

    def settle(self, section):
        waiting = [section]
        while waiting:
            widget = waiting.pop()
            for name in ("enter", *(f"enter-{i}" for i in range(8))):
                widget.remove_css_class(name)
            child = widget.get_first_child()
            while child:
                waiting.append(child)
                child = child.get_next_sibling()
        return False

    def refresh(self):
        query = self.search.get_text().casefold()
        items = [a for a in core.apps() if query in (a.name + " " + a.address).casefold()]
        # Focus changes land here too. Keep the list, its scroll position and
        # any running animation unless something visible is different.
        state = (bool(query), [(a, wolf.ublock(a), a.icon.stat().st_mtime_ns if a.icon.exists() else None)
                               for a in items])
        if self.section and state == self.state:
            return
        self.state = state
        if self.section:
            self.body.remove(self.section)
        if not items:
            self.section = Adw.StatusPage(icon_name=default_icon(),
                                         title=tr("No matches") if query else tr("Your web apps"),
                                         description=tr("Try another search.") if query else
                                         tr("Create a separate window for a website with Firefox, LibreWolf or Zen."))
            if not query:
                create = button(tr("Create web app"), lambda: Editor(self).present(self), style="suggested-action")
                create.set_halign(Gtk.Align.CENTER)
                self.section.set_child(create)
            if self.shown != {None}:
                self.section.add_css_class("enter")
            self.shown = {None}
            self.body.append(self.section)
            GLib.timeout_add(900, self.settle, self.section)
            return
        self.section = group(self.body, tr("Web apps"), note=tr("Click to launch. Close the app before managing extensions."))
        # Only animate rows that were not on screen before.
        fresh = [app.id for app in items if app.id not in self.shown]
        self.shown = {app.id for app in items}
        for app in items:
            subtitle = browsers.LABELS[app.browser] + " · " + core.urlsplit(app.address).netloc
            if app.require_ubo and wolf.ublock(app) != wolf.ExtensionState.ACTIVE:
                subtitle += tr(" · Check uBlock Origin")
            row = Adw.ActionRow(title=app.name, subtitle=subtitle,
                                use_markup=False, activatable=True, title_lines=1, subtitle_lines=1)
            row.add_css_class("app")
            if app.id in fresh:
                row.add_css_class("enter")
                row.add_css_class(f"enter-{min(fresh.index(app.id), 7)}")
            if app.id == self.launching:
                row.add_css_class("launching")
            icon = Gtk.Image(icon_name=default_icon(), pixel_size=40, css_classes=["logo"])
            if app.icon.exists():
                icon.set_from_file(str(app.icon))
            row.add_prefix(icon)
            row.connect("activated", lambda r, a=app: self.start(a, row=r))
            active = wolf.ublock(app) == wolf.ExtensionState.ACTIVE
            tip = tr("Extensions") + " · uBlock Origin" + (" ✓" if active else "")
            row.add_suffix(button(tip, lambda a=app: self.extensions(a),
                                  "fjader-protected-symbolic" if active else "fjader-extension-symbolic"))
            row.add_suffix(button(tr("Edit"), lambda a=app: Editor(self, a).present(self), "fjader-edit-symbolic"))
            self.section.add(row)
        # GTK replays a finished animation when the window is rearranged.
        GLib.timeout_add(900, self.settle, self.section)

    def pick(self, save, done):
        """Choose a backup file. Errors and results are shown in this window."""
        def selected(dialog, result):
            try:
                file = (dialog.save_finish if save else dialog.open_finish)(result)
                self.toast.add_toast(Adw.Toast(title=done(Path(file.get_path())), timeout=8))
            except GLib.Error as exc:
                if not exc.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                    alert(self, exc)
            except Exception as exc:
                alert(self, exc)
            self.refresh()
        filt = Gtk.FileFilter()
        filt.add_pattern("*.json")
        dialog = Gtk.FileDialog(title=tr("Export apps") if save else tr("Import apps"), default_filter=filt)
        if save:
            dialog.set_initial_name("fjader-apps.json")
            dialog.save(self, None, selected)
        else:
            dialog.open(self, None, selected)

    def export(self):
        self.pick(True, lambda path: tr("Exported apps: {count}.").format(count=transfer.export_apps(path)))

    def restore(self):
        self.pick(False, lambda path: transfer.summary(transfer.import_apps(path)))

    def check_updates(self):
        self.lookup_action("updates").set_enabled(False)

        def finish(version, error):
            self.lookup_action("updates").set_enabled(True)
            toast = Adw.Toast(title=error or updates.message(version), timeout=8)
            if version:
                toast.set_button_label(tr("Open"))
                toast.connect("button-clicked", lambda _: external(updates.PAGE))
            self.toast.add_toast(toast)
            return False

        def worker():
            try:
                GLib.idle_add(finish, updates.newer(), None)
            except Exception as exc:
                GLib.idle_add(finish, None, str(exc))
        threading.Thread(target=worker, daemon=True).start()

    def extensions(self, app):
        Extensions(self, app).present(self)

    def bounce(self, app, row):
        def settle():
            if self.launching == app.id:
                self.launching = None
            row.remove_css_class("launching")
            return False
        self.launching = app.id
        row.add_css_class("launching")
        GLib.timeout_add(1500, settle)

    def start(self, app, addons=False, *, install_ubo=False, row=None):
        try:
            _, settings = wolf.launch(app.id, addons, install_ubo=install_ubo)
            if row:
                self.bounce(app, row)
            if settings and not addons:
                info = Adw.AlertDialog(heading=tr("Check uBlock Origin"),
                    body=tr("Install or enable uBlock Origin by Raymond Hill. Close all windows for this profile, then open the app again."))
                info.add_response("ok", "OK")
                info.present(self)
                return
            self.toast.add_toast(Adw.Toast(title=tr("Opening extensions…") if addons else tr("Starting web app…")))
        except Exception as exc:
            alert(self, exc)


def link_dialog(parent, done=None):
    entry = Gtk.Entry(placeholder_text="https://…", input_purpose=Gtk.InputPurpose.URL)
    dialog = Adw.AlertDialog(heading=tr("Open in default browser"), extra_child=entry)
    dialog.add_response("cancel", tr("Cancel"))
    dialog.add_response("open", tr("Open"))
    dialog.set_response_enabled("open", False)

    def check(*_):
        try:
            core.url(entry.get_text().strip())
            valid = True
        except ValueError:
            valid = False
        dialog.set_response_enabled("open", valid)

    def copied(clipboard, result):
        try:
            text = clipboard.read_text_finish(result)
            if text and text.startswith(("https://", "http://")) and not entry.get_text():
                entry.set_text(text.strip())
        except GLib.Error:
            pass

    def respond(_, answer):
        if answer == "open":
            try:
                external(entry.get_text().strip())
            except Exception as exc:
                alert(parent, exc)
                return
        if done:
            done()
    entry.connect("changed", check)
    dialog.connect("response", respond)
    dialog.present(parent)
    parent.get_clipboard().read_text_async(None, copied)


def run(message=None, link=False):
    if core.WINDOWS:
        from . import windows
        windows.identify_manager()
    app = Adw.Application(application_id="se.fjader.Manager", flags=Gio.ApplicationFlags.NON_UNIQUE)

    def activate(application):
        load_motion()
        window = Manager(application)
        window.present()
        if core.WINDOWS:
            windows.mark_manager()
        # The list has settled by then.
        GLib.timeout_add(1100, rehearse, window)
        if message:
            alert(window, message)
        elif link:
            link_dialog(window, window.close)
    app.connect("activate", activate)
    return app.run([])
