"""GTK is only loaded by the manager and interactive dialogs."""
import threading
from pathlib import Path
import gi
gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gtk, GLib, Gdk, Gio
from . import core, icons, wolf, browsers


def button(label, callback, icon=None, style=None):
    item = Gtk.Button(valign=Gtk.Align.CENTER, tooltip_text=label)
    if icon:
        item.set_icon_name(icon)
        item.add_css_class("flat")
    else:
        item.set_label(label)
    if style:
        item.add_css_class(style)
    item.connect("clicked", lambda *_: callback())
    return item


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
    view.set_content(Gtk.ScrolledWindow(child=clamp, vexpand=True,
                                       hscrollbar_policy=Gtk.PolicyType.NEVER))
    return view


def alert(parent, message):
    dialog = Adw.AlertDialog(heading="Det gick inte", body=str(message))
    dialog.add_response("ok", "Stäng")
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
    Gio.AppInfo.launch_default_for_uri(core.url(address), None)


class Editor(Adw.Dialog):
    def __init__(self, owner, app=None):
        super().__init__(title="Redigera webbapp" if app else "Ny webbapp",
                         content_width=530, content_height=750)
        self.owner, self.app, self.image = owner, app, None
        self.uid = app.id if app else core.new_id()
        body = padded()
        self.name = Adw.EntryRow(title="Namn", text=app.name if app else "")
        self.address = Adw.EntryRow(title="Webbadress", text=app.address if app else "https://")
        self.preview = Gtk.Image(pixel_size=36, icon_name="web-browser-symbolic")
        if app and app.icon.exists():
            self.preview.set_from_file(str(app.icon))
        row = Adw.ActionRow(title="Ikon")
        row.add_prefix(self.preview)
        self.fetch = button("Hämta från webbplatsen", self.download, "folder-download-symbolic")
        row.add_suffix(self.fetch)
        row.add_suffix(button("Välj PNG eller SVG", self.choose, "document-open-symbolic"))
        row.add_suffix(button("Använd standardikon", lambda: self.show_image(b""), "edit-clear-symbolic"))
        group(body, "Webbplats", self.name, self.address, row,
              note="Hämta ikonen med pilen eller välj en lokal bild med mappen.")
        self.width_row = Adw.SpinRow.new_with_range(360, 7680, 10)
        self.height_row = Adw.SpinRow.new_with_range(320, 4320, 10)
        for spin, title, value in [(self.width_row, "Bredd (px)", app.width if app else 1200),
                                   (self.height_row, "Höjd (px)", app.height if app else 820)]:
            spin.set_title(title)
            spin.set_value(value)
        self.header_switch = Adw.SwitchRow(
            title="Kompakt namnlist",
            subtitle="Visa appens ikon och namn. Stäng av för systemets namnlist.",
            active=app.modern_header if app else True)
        group(body, "Fönster", self.header_switch, self.width_row, self.height_row)

        self.all_apps = core.apps()
        self.browser_ids = browsers.options()
        self.browser = Adw.ComboRow(title="Webbläsare",
            model=Gtk.StringList.new([browsers.LABELS[b] for b in self.browser_ids]),
            selected=self.browser_ids.index(app.browser if app else browsers.default()))
        self.combo = Adw.ComboRow(title="Profil", use_markup=False)
        self.keep = Adw.SwitchRow(title="Behåll cookies och historik",
                                  subtitle="Spara även lokal webbplatsdata mellan starter.")
        self.require_ubo = Adw.SwitchRow(title="Kräv uBlock Origin",
                                         subtitle="Aktivt tillägg används alltid. Slå på för att blockera start om det saknas.",
                                         active=app.require_ubo if app else False)
        self.info = Adw.ActionRow(title="uBlock Origin", use_markup=False)
        self.combo.connect("notify::selected", self.change_profile)
        self.browser.connect("notify::selected", self.change_browser)
        self.change_browser()
        group(body, "Webbläsare och profil", self.browser, self.combo, self.keep, self.info, self.require_ubo,
              note="Varje webbläsare har separata profiler. Delade profiler har gemensamma tillägg och inloggningar. Öppna en app i taget per profil.")
        if app:
            body.append(button("Ta bort webbapp…", self.confirm, style="destructive-action"))
        self.commit = button("Spara" if app else "Skapa", self.save, style="suggested-action")
        self.set_child(toolbar(body, self.get_title(), end=self.commit))

    def change_browser(self, *_):
        self.engine = self.browser_ids[self.browser.get_selected()]
        current = self.app.profile if self.app and self.engine == self.app.browser else self.uid
        self.profiles = [current]
        labels = ["Aktuell profil" if self.app and self.engine == self.app.browser else "Egen profil"]
        for other in self.all_apps:
            if other.browser == self.engine and other.profile not in self.profiles:
                self.profiles.append(other.profile)
                labels.append("Dela med " + other.name)
        if self.app:
            self.profiles.append(core.new_id())
            labels.append("Ny, separat profil")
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
        status = wolf.ublock(members[0]) if members else "Kontrolleras efter första start"
        if others:
            status += " · Delas med " + ", ".join(others)
        self.info.set_subtitle(status)

    def show_image(self, image):
        if image:
            self.preview.set_from_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(image)))
        else:
            self.preview.set_from_icon_name("web-browser-symbolic")
        self.image = image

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
        dialog = Gtk.FileDialog(title="Välj ikon", default_filter=filt)
        dialog.open(self.owner, None, selected)

    def download(self):
        address = self.address.get_text().strip()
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
                GLib.idle_add(finish, icons.fetch(address), None)
            except Exception as exc:
                GLib.idle_add(finish, None, str(exc))
        threading.Thread(target=worker, daemon=True).start()

    def save(self):
        try:
            if not browsers.installed(self.engine):
                raise ValueError(f"Installera {browsers.LABELS[self.engine]} eller välj en annan webbläsare.")
            app = core.App(self.uid, self.name.get_text().strip(), core.site_address(self.address.get_text()),
                           self.profiles[self.combo.get_selected()], int(self.width_row.get_value()),
                           int(self.height_row.get_value()), self.keep.get_active(),
                           self.require_ubo.get_active(), modern_header=self.header_switch.get_active(),
                           browser=self.engine)
            core.save(app, self.image)
            self.owner.refresh()
            self.close()
        except Exception as exc:
            alert(self, exc)

    def confirm(self):
        shared = any(a.directory == self.app.directory and a.id != self.uid for a in self.all_apps)
        dialog = Adw.AlertDialog(heading="Ta bort " + self.app.name + "?",
                                 body="Den delade profilen behålls." if shared else
                                 "Appen försvinner från menyn. Du kan även radera alla data i profilen.")
        purge = Gtk.CheckButton(label="Radera även profil och inloggningar")
        if not shared:
            dialog.set_extra_child(purge)
        dialog.add_response("cancel", "Avbryt")
        dialog.add_response("remove", "Ta bort")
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


class Manager(Adw.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title="Fjäder", default_width=690, default_height=610)
        self.body = padded()
        self.search = Gtk.SearchEntry(placeholder_text="Sök på namn eller webbplats")
        self.search.connect("search-changed", lambda *_: self.refresh())
        self.body.append(self.search)
        self.section = None
        self.toast = Adw.ToastOverlay()
        add = button("Ny webbapp", lambda: Editor(self).present(self), "list-add-symbolic", "suggested-action")
        add.remove_css_class("flat")
        link = button("Öppna kopierad länk…", lambda: link_dialog(self), "insert-link-symbolic")
        self.toast.set_child(toolbar(self.body, "Fjäder", link, add))
        self.set_content(self.toast)
        self.refresh()
        self.connect("notify::is-active", lambda *_: self.refresh() if self.is_active() else None)

    def refresh(self):
        if self.section:
            self.body.remove(self.section)
        query = self.search.get_text().casefold()
        items = [a for a in core.apps() if query in (a.name + " " + a.address).casefold()]
        if not items:
            self.section = Adw.StatusPage(icon_name="web-browser-symbolic",
                                         title="Inga träffar" if query else "Dina webbappar",
                                         description="Prova ett annat sökord." if query else
                                         "Skapa ett eget fönster för en webbplats med Firefox eller LibreWolf.")
            if not query:
                create = button("Skapa webbapp", lambda: Editor(self).present(self), style="suggested-action")
                create.set_halign(Gtk.Align.CENTER)
                self.section.set_child(create)
            self.body.append(self.section)
            return
        self.section = group(self.body, "Webbappar", note="Klicka för att starta. Stäng appen innan du hanterar tillägg.")
        for app in items:
            subtitle = browsers.LABELS[app.browser] + " · " + core.urlsplit(app.address).netloc
            if app.require_ubo and wolf.ublock(app) != "Aktivt":
                subtitle += " · Kontrollera uBlock Origin"
            row = Adw.ActionRow(title=app.name, subtitle=subtitle,
                                use_markup=False, activatable=True, title_lines=1, subtitle_lines=1)
            icon = Gtk.Image(icon_name="web-browser-symbolic", pixel_size=40)
            if app.icon.exists():
                icon.set_from_file(str(app.icon))
            row.add_prefix(icon)
            row.connect("activated", lambda _, a=app: self.start(a))
            row.add_suffix(button("Hantera tillägg", lambda a=app: self.start(a, True), "application-x-addon-symbolic"))
            row.add_suffix(button("Redigera", lambda a=app: Editor(self, a).present(self), "document-edit-symbolic"))
            self.section.add(row)

    def start(self, app, addons=False):
        try:
            _, settings = wolf.launch(app.id, addons)
            if settings and not addons:
                info = Adw.AlertDialog(heading="Kontrollera uBlock Origin",
                    body="Installera eller aktivera uBlock Origin från Raymond Hill i profilen. Stäng sedan profilens alla fönster och starta appen igen.")
                info.add_response("ok", "OK")
                info.present(self)
                return
            self.toast.add_toast(Adw.Toast(title="Öppnar tillägg…" if addons else "Startar webbappen…"))
        except Exception as exc:
            alert(self, exc)


def link_dialog(parent, done=None):
    entry = Gtk.Entry(placeholder_text="https://…", input_purpose=Gtk.InputPurpose.URL)
    dialog = Adw.AlertDialog(heading="Öppna i standardwebbläsaren", extra_child=entry)
    dialog.add_response("cancel", "Avbryt")
    dialog.add_response("open", "Öppna")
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
    app = Adw.Application(application_id="se.fjader.Manager", flags=Gio.ApplicationFlags.NON_UNIQUE)

    def activate(application):
        window = Manager(application)
        window.present()
        if message:
            alert(window, message)
        elif link:
            link_dialog(window, window.close)
    app.connect("activate", activate)
    return app.run([])
