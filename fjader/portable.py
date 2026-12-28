"""Qt manager for per-user installations on Bazzite and Windows."""
from . import __version__, language
from .language import tr
import threading
import webbrowser
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QTimer, QSize, Slot
from PySide6.QtGui import QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QScrollArea, QDialog, QFileDialog, QSizePolicy,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMenu, QMessageBox, QSpinBox, QVBoxLayout, QWidget,
)
from .design import Selector, dark_theme, card, icon, label, row, style, tool
from .motion import Button, Glide, Switch, enter
from . import browsers, core, extensions, icons, transfer, updates, wolf


def external(address):
    if not webbrowser.open(core.url(address)):
        raise OSError(tr("Could not open your default browser."))


def report(parent, error):
    box = QMessageBox(parent)
    box.setWindowTitle("Fjäder")
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(str(error))
    box.exec()


def question(parent, title, text, buttons, default):
    box = QMessageBox(QMessageBox.Question, title, text, buttons, parent)
    box.setTextFormat(Qt.PlainText)
    box.button(QMessageBox.Yes).setText(tr("Yes"))
    box.button(QMessageBox.No).setText(tr("No"))
    box.setDefaultButton(default)
    return box.exec()


def button(text, callback):
    widget = Button(text)
    widget.clicked.connect(lambda checked=False: callback())
    return widget


class Editor(QDialog):
    fetched = Signal(object, str, str)

    def __init__(self, parent, app=None):
        super().__init__(parent)
        self.app = app
        self.uid = app.id if app else core.new_id()
        self.image = None
        self.pending_icon = app.address if app and app.auto_icon and not app.icon.exists() else None
        self.setWindowTitle(tr("Edit web app") if app else tr("New web app"))
        self.setObjectName("surface")
        fg = style(self)
        self.resize(528, min(820, self.screen().availableGeometry().height()-80))
        self.setMinimumSize(420, 350)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 14)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName("body")
        scroll.setWidget(body)
        Glide(scroll)
        layout.addWidget(scroll)
        stack = QVBoxLayout(body)
        stack.setContentsMargins(14, 4, 14, 14)
        stack.setSpacing(9)
        site = card(stack, tr("Website"))
        self.name = QLineEdit(app.name if app else "")
        self.address = QLineEdit(app.address if app else "https://")
        for title, field in ((tr("Name"), self.name), (tr("Web address"), self.address)):
            field.setAccessibleName(title)
            site.addWidget(label(title, "muted"))
            site.addWidget(field)
        iconbar = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setFixedSize(32, 32)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("background: #1a2f59; border: 1px solid #2f4d80; border-radius: 7px;")
        if app and app.icon.is_file():
            self.preview.setPixmap(QIcon(str(app.icon)).pixmap(28, 28))
        self.fetch = button(tr("Fetch"), self.download)
        iconbar.addWidget(self.preview)
        iconbar.addWidget(label(tr("Icon")), 1)
        iconbar.addWidget(self.fetch)
        self.pick = button("PNG / SVG…", self.choose)
        self.reset = tool("reset", tr("Reset icon"), lambda: self.show_icon(b""), fg)
        iconbar.addWidget(self.pick)
        iconbar.addWidget(self.reset)
        site.addLayout(iconbar)
        self.feedback = label("", "muted")
        self.feedback.hide()
        site.addWidget(self.feedback)
        self.lookup = button(tr("Try DuckDuckGo…"), self.confirm_lookup)
        self.lookup.hide()
        site.addWidget(self.lookup)
        self.address.textChanged.connect(self.lookup.hide)
        self.address.textChanged.connect(self.feedback.hide)
        window = card(stack, tr("Window"))
        self.header = Switch()
        self.header.setChecked(app.modern_header if app else True)
        row(window, tr("Compact title bar"), self.header, tr("Show the app icon and name."))
        self.show_address = Switch()
        self.show_address.setChecked(app.show_address if app else False)
        row(window, tr("Always show the address"), self.show_address,
            tr("Shows which site you are on. Otherwise press Ctrl+L to see it."))
        self.width_box, self.height_box = QSpinBox(), QSpinBox()
        for title, spin, low, high, value in (
                (tr("Width (px)"), self.width_box, 360, 7680, app.width if app else 1200),
                (tr("Height (px)"), self.height_box, 320, 4320, app.height if app else 820)):
            spin.setRange(low, high)
            spin.setValue(value)
            spin.setSingleStep(10)
            spin.setButtonSymbols(QSpinBox.NoButtons)
            spin.setAccessibleName(title)
            line = QHBoxLayout()
            line.addWidget(label(title), 1)
            line.addWidget(spin)
            for sign, step in (("−", spin.stepDown), ("+", spin.stepUp)):
                change = button(sign, step)
                change.setAccessibleName(title + " " + sign)
                change.setAutoRepeat(True)
                line.addWidget(change)
            window.addLayout(line)
        profile = card(stack, tr("Browser and profile"))
        self.engine = Selector()
        for key in browsers.options():
            self.engine.addItem(browsers.LABELS[key], key)
        self.engine.setCurrentIndex(self.engine.findData(app.browser if app else browsers.default()))
        row(profile, tr("Browser"), self.engine)
        self.profile = Selector()
        self.engine.setFixedWidth(190)
        self.profile.setFixedWidth(190)
        row(profile, tr("Profile"), self.profile)
        profile.addWidget(label(tr("Shared profiles share extensions and logins. Open one app at a time per profile."), "muted"))
        self.keep = Switch()
        row(profile, tr("Keep cookies and history"), self.keep, tr("Also keep local site data between launches."))
        self.status = label("", "muted")
        profile.addWidget(self.status)
        self.require = Switch()
        self.require.setChecked(app.require_ubo if app else False)
        row(profile, tr("Block launch without confirmed protection"), self.require, tr("Optional check. This does not turn uBlock Origin on or off."))
        if app:
            remove = button(tr("Remove web app…"), self.remove)
            remove.setObjectName("danger")
            stack.addWidget(remove)
        stack.addStretch()
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(tr("Cancel"), self.reject))
        self.commit = button(tr("Save"), self.save)
        self.commit.setObjectName("primary")
        self.commit.setDefault(True)
        actions.addWidget(self.commit)
        layout.addLayout(actions)
        self.engine.currentIndexChanged.connect(self.profiles)
        self.profile.currentIndexChanged.connect(self.profile_changed)
        self.fetched.connect(self.finish_download, Qt.QueuedConnection)
        self.profiles()
        for index, section in enumerate(body.findChildren(QWidget, "card")):
            enter(section, index)

    def remove(self):
        if self.parent().action("Remove", self.app):
            self.accept()

    def profiles(self):
        engine = self.engine.currentData()
        self.members = [a for a in core.apps() if a.browser == engine]
        self.profile.clear()
        if self.app and self.app.browser == engine:
            self.profile.addItem(tr("Current profile"), self.app.profile)
            self.profile.addItem(tr("New separate profile"), core.new_id())
        else:
            self.profile.addItem(tr("Separate profile"), self.uid)
        for other in self.members:
            if self.profile.findData(other.profile) == -1:
                self.profile.addItem(tr("Share with ") + other.name, other.profile)
        self.profile_changed()

    def profile_changed(self):
        members = [a for a in self.members if a.profile == self.profile.currentData()]
        self.keep.setEnabled(not any(a.id != self.uid for a in members))
        self.keep.setChecked(members[0].keep if members else True)
        state = wolf.ublock(members[0]) if members else ""
        message = {wolf.ExtensionState.ACTIVE: tr("On automatically in this profile"), wolf.ExtensionState.DISABLED: tr("Disabled in browser"),
                   wolf.ExtensionState.UNKNOWN: tr("Not confirmed")}.get(state, tr("Automatic when available. Use Extensions after saving."))
        self.status.setText("uBlock Origin  ·  " + message)

    def show_icon(self, data):
        pix = QPixmap()
        if data:
            if not pix.loadFromData(data):
                report(self, tr("Could not display the icon. Select a local PNG or SVG."))
                return
        self.preview.setPixmap(QIcon(pix).pixmap(28, 28))
        self.image = data
        self.pending_icon = None
        self.feedback.hide()
        self.lookup.hide()

    def choose(self):
        name, _ = QFileDialog.getOpenFileName(self, tr("Select an icon"), "", tr("Icons (*.svg *.SVG *.png *.PNG *.ico *.ICO)"))
        if name:
            try:
                with open(name, "rb") as stream:
                    self.show_icon(icons.convert(stream.read(icons.LIMIT + 1), name.lower().endswith(".svg")))
            except Exception as exc:
                report(self, exc)

    def confirm_lookup(self):
        address = self.address.text().strip()
        host = icons.public_host(address)
        if question(self, tr("External icon lookup"),
                tr("Send {host} to DuckDuckGo for an icon? The URL path and cookies stay private. Skip this for private or work portals.").format(host=host),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            if address == self.address.text().strip():
                self.download(external=True)

    def download(self, external=False):
        address = self.address.text().strip()
        directory = next((a.directory for a in self.members if a.profile == self.profile.currentData()), None)
        self.feedback.hide()
        self.lookup.hide()
        self.pick.setEnabled(False)
        self.reset.setEnabled(False)
        self.fetch.setText(tr("Fetching…"))
        self.fetch.setEnabled(False)
        self.commit.setEnabled(False)

        def worker():
            try:
                data = icons.external_icon(address) if external else icons.fetch(address, directory)
                error = ""
            except Exception as exc:
                data, error = None, tr("No icon available from DuckDuckGo.") if external else str(exc)
            try:
                self.fetched.emit(data, error, address)
            except RuntimeError:
                pass  # The editor was closed.
        threading.Thread(target=worker, daemon=True).start()

    @Slot(object, str, str)
    def finish_download(self, data, error, address):
        self.pick.setEnabled(True)
        self.reset.setEnabled(True)
        self.fetch.setText(tr("Fetch"))
        self.fetch.setEnabled(True)
        self.commit.setEnabled(True)
        if address == self.address.text().strip() and self.isVisible():
            if error:
                missing = self.image == b"" or (self.image is None and not (self.app and self.app.icon.exists()))
                if core.WINDOWS and missing:
                    self.pending_icon = address
                    error += tr(" Save and launch the app. Fjäder will look for the icon in its browser profile.")
                else:
                    error += tr(" Choose a local PNG or SVG, or retry after opening the app.")
                self.feedback.setText(error)
                self.feedback.show()
                try:
                    icons.public_host(address)
                except (ValueError, UnicodeError):
                    pass
                else:
                    self.lookup.show()
            else:
                self.show_icon(data)

    def save(self):
        try:
            app = core.App(self.uid, self.name.text().strip(), core.site_address(self.address.text()),
                           self.profile.currentData(), self.width_box.value(), self.height_box.value(),
                           self.keep.isChecked(), self.require.isChecked(), self.header.isChecked(),
                           self.engine.currentData(), auto_icon=self.pending_icon == self.address.text().strip(),
                           show_address=self.show_address.isChecked())
            if not browsers.installed(app.browser):
                raise ValueError(tr("Install {browser} or choose another browser.").format(browser=browsers.LABELS[app.browser]))
            core.save(app, self.image)
            self.saved = app
            self.accept()
        except Exception as exc:
            report(self, exc)


class Extensions(QDialog):
    """Choose which installed extensions an app uses."""
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app, self.page = app, None
        self.setWindowTitle(tr("Extensions"))
        self.setObjectName("surface")
        style(self)
        self.resize(500, min(620, self.screen().availableGeometry().height()-80))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 14)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName("body")
        scroll.setWidget(body)
        Glide(scroll)
        layout.addWidget(scroll)
        stack = QVBoxLayout(body)
        stack.setContentsMargins(14, 4, 14, 14)
        stack.setSpacing(9)
        box = card(stack, app.name)
        box.addWidget(label(extensions.note(app), "muted"))
        self.switches = {}
        for item in extensions.catalogue(app):
            switch = Switch()
            switch.setChecked(item.enabled)
            switch.setEnabled(not item.locked)
            picture = QLabel()
            picture.setFixedSize(32, 32)
            pixmap = QPixmap()
            if pixmap.loadFromData(extensions.icon(item)):
                picture.setPixmap(QIcon(pixmap).pixmap(32, 32))
            else:
                picture.setPixmap(icon("extensions", self.palette().windowText().color().name()).pixmap(28, 28))
            row(box, item.name, switch, extensions.caption(item))
            box.itemAt(box.count() - 1).layout().insertWidget(0, picture)
            self.switches[item.id] = switch
        if not self.switches:
            box.addWidget(label(tr("No extensions found in your browsers")))
        more = card(stack, tr("More"))
        message, offer = wolf.extension_info(app)
        if offer and extensions.UBO not in self.switches:
            more.addWidget(label(message, "muted"))
            more.addWidget(button(tr("Install uBlock Origin"), lambda: self.save("Install")))
        more.addWidget(button(tr("Browser's extension page"), lambda: self.save("Extensions")))
        stack.addStretch()
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(tr("Cancel"), self.reject))
        done = button(tr("Done"), self.save)
        done.setObjectName("primary")
        done.setDefault(True)
        actions.addWidget(done)
        layout.addLayout(actions)

    def save(self, page=None):
        try:
            extensions.apply(self.app, {uid for uid, switch in self.switches.items() if switch.isChecked()})
            self.page = page
            self.accept()
        except Exception as exc:
            report(self, exc)


class AppList(QListWidget):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.doItemsLayout()


class Manager(QWidget):
    checked = Signal(object, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Fjäder {__version__}")
        self.setWindowIcon(QApplication.windowIcon() if not QApplication.windowIcon().isNull()
                           else QIcon(str(core.ROOT.parent / "se.fjader.Manager.svg")))
        self.setObjectName("surface")
        self.shown = set()
        self.fg = style(self)
        self.resize(690, 590)
        self.setMinimumWidth(390)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search by name or website"))
        self.search.addAction(icon("search", self.fg), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        top.addWidget(self.search)
        self.open_link = tool("link", tr("Open link in default browser"), self.link, self.fg)
        top.addWidget(self.open_link)
        add = tool("add", tr("New app"), lambda: self.edit(None), "#0f3177")
        add.setObjectName("primary")
        layout.addLayout(top)
        self.add = add
        top.addWidget(add)
        self.more = tool("menu", tr("More"), self.show_menu, self.fg)
        top.addWidget(self.more)
        self.checked.connect(self.finish_check, Qt.QueuedConnection)
        QShortcut(QKeySequence("Ctrl+N"), self, lambda: self.edit(None))
        QShortcut(QKeySequence("Ctrl+F"), self, self.search.setFocus)
        layout.addSpacing(5)
        header = QHBoxLayout()
        self.heading = label("", "heading")
        header.addWidget(self.heading, 1)
        self.languages = Selector()
        self.languages.addItems(language.labels())
        self.languages.setCurrentIndex(language.OPTIONS.index(language.preference()))
        self.languages.currentIndexChanged.connect(self.change_language)
        header.addWidget(self.languages)
        layout.addLayout(header)
        self.hint = label("", "muted")
        layout.addWidget(self.hint)
        self.rows = AppList()
        self.rows.setVerticalScrollMode(AppList.ScrollMode.ScrollPerPixel)
        Glide(self.rows)
        self.rows.setSelectionMode(QListWidget.NoSelection)
        self.rows.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.rows)
        self.empty = label("", "muted")
        layout.addWidget(self.empty)
        layout.addStretch(1)
        self.search.textChanged.connect(self.refresh)
        self.translate()

    def change_language(self, index):
        try:
            language.select(language.OPTIONS[index])
        except OSError as exc:
            self.languages.blockSignals(True)
            self.languages.setCurrentIndex(language.OPTIONS.index(language.preference()))
            self.languages.blockSignals(False)
            report(self, exc)
            return
        self.translate()

    def translate(self):
        self.search.setPlaceholderText(tr("Search by name or website"))
        self.heading.setText(tr("Web apps"))
        self.hint.setText(tr("Click to launch. Close the app before managing extensions."))
        self.languages.setItemText(0, tr("System default"))
        for control, title in ((self.languages, tr("Language")), (self.add, tr("New app")),
                               (self.open_link, tr("Open link in default browser")), (self.more, tr("More"))):
            control.setToolTip(title)
            control.setAccessibleName(title)
        self.refresh()

    def show_menu(self):
        menu = QMenu(self)
        menu.addAction(tr("Export apps…"), self.export)
        menu.addAction(tr("Import apps…"), self.restore)
        menu.addSeparator()
        menu.addAction(tr("Check for updates"), self.check_updates)
        menu.exec(self.more.mapToGlobal(self.more.rect().bottomLeft()))
        menu.deleteLater()

    def export(self):
        name, _ = QFileDialog.getSaveFileName(self, tr("Export apps"), "fjader-apps.json", "JSON (*.json)")
        if name:
            try:
                report(self, tr("Exported apps: {count}.").format(count=transfer.export_apps(Path(name))))
            except Exception as exc:
                report(self, exc)

    def restore(self):
        name, _ = QFileDialog.getOpenFileName(self, tr("Import apps"), "", "JSON (*.json)")
        if name:
            try:
                report(self, transfer.summary(transfer.import_apps(Path(name))))
            except Exception as exc:
                report(self, exc)
            self.refresh()

    def check_updates(self):
        self.more.setEnabled(False)

        def worker():
            try:
                version, error = updates.newer(), ""
            except Exception as exc:
                version, error = None, str(exc)
            try:
                self.checked.emit(version, error)
            except RuntimeError:
                pass  # The manager was closed.
        threading.Thread(target=worker, daemon=True).start()

    @Slot(object, str)
    def finish_check(self, version, error):
        self.more.setEnabled(True)
        if error or not version:
            report(self, error or updates.message(None))
        elif question(self, tr("Check for updates"), updates.message(version) + "\n" + tr("Open the download page?"),
                      QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) == QMessageBox.Yes:
            try:
                external(updates.PAGE)
            except Exception as exc:
                report(self, exc)

    def resizeEvent(self, event):
        margin = max(18, min(64, (self.width()-400)//4))
        self.layout().setContentsMargins(margin, 20, margin, 20)
        super().resizeEvent(event)

    def refresh(self):
        query = self.search.text().casefold()
        self.rows.clear()
        before, self.shown = self.shown, set()
        entering = 0
        for a in core.apps():
            if query not in (a.name + " " + a.address).casefold():
                continue
            item = QListWidgetItem(self.rows)
            item.setSizeHint(QSize(0, 60))
            widget = QWidget()
            line = QHBoxLayout(widget)
            line.setContentsMargins(10, 3, 10, 3)
            launch = button("", lambda app=a: self.action("Open", app))
            launch.setObjectName("launch")
            launch.setAccessibleName(a.name)
            launch.setToolTip(a.name + " · " + browsers.LABELS[a.browser])
            launch.setMinimumWidth(0)
            launch.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
            content = QHBoxLayout(launch)
            content.setContentsMargins(6, 4, 6, 4)
            logo = QLabel()
            logo.setFixedWidth(38)
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo.setPixmap((QIcon(str(a.icon)) if a.icon.exists() else self.windowIcon()).pixmap(38, 38))
            content.addWidget(logo)
            content.addSpacing(4)
            captions = QVBoxLayout()
            captions.setSpacing(1)
            for text, role in ((a.name, ""), (core.urlsplit(a.address).netloc, "muted")):
                caption = label(text, role)
                caption.setWordWrap(False)
                caption.setMinimumWidth(0)
                caption.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
                captions.addWidget(caption)
            content.addLayout(captions, 1)
            line.addWidget(launch, 1)
            active = wolf.ublock(a) == wolf.ExtensionState.ACTIVE
            tip = tr("Extensions") + " · uBlock Origin" + (" ✓" if active else "")
            line.addWidget(tool("extensions", tip, lambda app=a: self.extensions(app),
                                "#7cf0d8" if active else self.fg))
            line.addWidget(tool("edit", tr("Edit"), lambda app=a: self.edit(app), self.fg))
            self.rows.setItemWidget(item, widget)
            self.shown.add(a.id)
            if a.id not in before:
                enter(widget, entering)
                entering += 1
        count = self.rows.count()
        self.rows.setMaximumHeight(count * 60 + 2)
        self.rows.setVisible(bool(count))
        self.empty.setText(tr("No matches") if query else tr("Use + to add your first web app."))
        self.empty.setVisible(not count)
        self.rows.doItemsLayout()

    def edit(self, app):
        dialog = Editor(self, app)
        if dialog.exec():
            self.search.clear()
            self.refresh()
            if app is None:
                self.extensions(dialog.saved)
        dialog.deleteLater()

    def extensions(self, app):
        dialog = Extensions(self, app)
        if dialog.exec():
            self.refresh()
            if dialog.page:
                self.action(dialog.page, app)
        dialog.deleteLater()

    def action(self, mode, app):
        try:
            if mode == "Remove":
                if question(self, tr("Remove app"), tr("Remove the selected shortcut and app settings?"),
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
                shared = any(a.id != app.id and a.directory == app.directory for a in core.apps())
                purge = not shared and question(
                    self, tr("Profile data"), tr("Permanently delete this profile and its logins too?"),
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes
                wolf.remove(app, purge)
                return True
            else:
                if mode == "Install":
                    wolf.launch(app.id, True, install_ubo=True)
                    return
                _, setup = wolf.launch(app.id, mode == "Extensions")
                if core.WINDOWS and mode == "Open" and app.auto_icon and not app.icon.exists():
                    self.watch_icon(app, 20)
                if setup and mode == "Open":
                    report(self, tr("Install or enable uBlock Origin by Raymond Hill. Close all windows for this profile, then open the app again."))
        except Exception as exc:
            report(self, exc)

    def watch_icon(self, app, remaining):
        if app.icon.exists():
            self.refresh()
        elif remaining and self.isVisible():
            QTimer.singleShot(1000, self, lambda: self.watch_icon(app, remaining - 1))

    def link(self):
        text = QApplication.clipboard().text()
        dialog = QInputDialog(self)
        dialog.setWindowTitle(tr("Open in default browser"))
        dialog.setLabelText(tr("Web address"))
        dialog.setOkButtonText(tr("Open"))
        dialog.setCancelButtonText(tr("Cancel"))
        if text.startswith(("https://", "http://")):
            dialog.setTextValue(text)
        if dialog.exec():
            address = dialog.textValue()
            try:
                external(address.strip())
            except Exception as exc:
                report(self, exc)


def run(message=None, link=False):
    if core.WINDOWS:
        from . import windows
        windows.identify_manager()
    app = QApplication([])
    app.setApplicationName("Fjäder")
    dark_theme(app)
    if core.WINDOWS:
        app.setWindowIcon(QIcon(str(windows.MANAGER_ICON)))
    window = Manager()
    window.show()
    if message:
        QTimer.singleShot(0, lambda: report(window, message))
    elif link:
        QTimer.singleShot(0, window.link)
    return app.exec()
