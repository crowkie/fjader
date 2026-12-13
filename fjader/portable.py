"""English Qt manager for per-user installations on Bazzite and Windows."""
import threading
import webbrowser
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QTimer, QSize, Slot
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QScrollArea, QDialog, QFileDialog, QSizePolicy,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
from .design import Selector, dark_theme, Switch, card, icon, label, row, style, tool
from . import browsers, core, icons, wolf


def external(address):
    if not webbrowser.open(core.url(address)):
        raise OSError("Could not open your default browser.")


def report(parent, error):
    box = QMessageBox(parent)
    box.setWindowTitle("Fjäder")
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(str(error))
    box.exec()


def button(text, callback):
    widget = QPushButton(text)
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
        self.setWindowTitle("Edit web app" if app else "New web app")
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
        layout.addWidget(scroll)
        stack = QVBoxLayout(body)
        stack.setContentsMargins(14, 4, 14, 14)
        stack.setSpacing(9)
        site = card(stack, "Website")
        self.name = QLineEdit(app.name if app else "")
        self.address = QLineEdit(app.address if app else "https://")
        for title, field in (("Name", self.name), ("Web address", self.address)):
            field.setAccessibleName(title)
            site.addWidget(label(title, "muted"))
            site.addWidget(field)
        iconbar = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setFixedSize(32, 32)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("background: #222222; border: 1px solid #383838; border-radius: 7px;")
        if app and app.icon.is_file():
            self.preview.setPixmap(QIcon(str(app.icon)).pixmap(28, 28))
        self.fetch = button("Fetch", self.download)
        iconbar.addWidget(self.preview)
        iconbar.addWidget(label("Icon"), 1)
        iconbar.addWidget(self.fetch)
        self.pick = button("PNG / SVG…", self.choose)
        self.reset = tool("reset", "Reset icon", lambda: self.show_icon(b""), fg)
        iconbar.addWidget(self.pick)
        iconbar.addWidget(self.reset)
        site.addLayout(iconbar)
        self.feedback = label("", "muted")
        self.feedback.hide()
        site.addWidget(self.feedback)
        self.lookup = button("Try DuckDuckGo…", self.confirm_lookup)
        self.lookup.hide()
        site.addWidget(self.lookup)
        self.address.textChanged.connect(self.lookup.hide)
        self.address.textChanged.connect(self.feedback.hide)
        window = card(stack, "Window")
        self.header = Switch()
        self.header.setChecked(app.modern_header if app else True)
        row(window, "Compact title bar", self.header, "Show the app icon and name.")
        self.width_box, self.height_box = QSpinBox(), QSpinBox()
        for title, spin, low, high, value in (
                ("Width (px)", self.width_box, 360, 7680, app.width if app else 1200),
                ("Height (px)", self.height_box, 320, 4320, app.height if app else 820)):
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
        profile = card(stack, "Browser and profile")
        self.engine = Selector()
        for key in browsers.options():
            self.engine.addItem(browsers.LABELS[key], key)
        self.engine.setCurrentIndex(self.engine.findData(app.browser if app else browsers.default()))
        row(profile, "Browser", self.engine)
        self.profile = Selector()
        self.engine.setFixedWidth(190)
        self.profile.setFixedWidth(190)
        row(profile, "Profile", self.profile)
        profile.addWidget(label("Shared profiles share extensions and logins. Open one app at a time per profile.", "muted"))
        self.keep = Switch()
        row(profile, "Keep cookies and history", self.keep, "Also keep local site data between launches.")
        self.status = label("", "muted")
        profile.addWidget(self.status)
        self.require = Switch()
        self.require.setChecked(app.require_ubo if app else False)
        row(profile, "Require uBlock Origin", self.require, "Active extensions always run. Turn this on only to block launch if protection is unconfirmed.")
        if app:
            remove = button("Remove web app…", self.remove)
            remove.setObjectName("danger")
            stack.addWidget(remove)
        stack.addStretch()
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Cancel", self.reject))
        self.commit = button("Save", self.save)
        self.commit.setObjectName("primary")
        self.commit.setDefault(True)
        actions.addWidget(self.commit)
        layout.addLayout(actions)
        self.engine.currentIndexChanged.connect(self.profiles)
        self.profile.currentIndexChanged.connect(self.profile_changed)
        self.fetched.connect(self.finish_download, Qt.QueuedConnection)
        self.profiles()

    def remove(self):
        if self.parent().action("Remove", self.app):
            self.accept()

    def profiles(self):
        engine = self.engine.currentData()
        self.members = [a for a in core.apps() if a.browser == engine]
        self.profile.clear()
        if self.app and self.app.browser == engine:
            self.profile.addItem("Current profile", self.app.profile)
            self.profile.addItem("New separate profile", core.new_id())
        else:
            self.profile.addItem("Separate profile", self.uid)
        for other in self.members:
            if self.profile.findData(other.profile) == -1:
                self.profile.addItem("Share with " + other.name, other.profile)
        self.profile_changed()

    def profile_changed(self):
        members = [a for a in self.members if a.profile == self.profile.currentData()]
        self.keep.setEnabled(not any(a.id != self.uid for a in members))
        self.keep.setChecked(members[0].keep if members else True)
        state = wolf.ublock(members[0]) if members else ""
        message = {"Aktivt": "Active", "Inaktiverat": "Disabled in browser",
                   "Ej bekräftat": "Not confirmed"}.get(state, "Checked after first launch")
        self.status.setText("uBlock Origin  ·  " + message)

    def show_icon(self, data):
        pix = QPixmap()
        if data:
            if not pix.loadFromData(data):
                report(self, "Could not display the icon. Select a local PNG or SVG.")
                return
        self.preview.setPixmap(QIcon(pix).pixmap(28, 28))
        self.image = data
        self.pending_icon = None
        self.feedback.hide()
        self.lookup.hide()

    def choose(self):
        name, _ = QFileDialog.getOpenFileName(self, "Select an icon", "", "Icons (*.svg *.SVG *.png *.PNG *.ico *.ICO)")
        if name:
            try:
                with open(name, "rb") as stream:
                    self.show_icon(icons.convert(stream.read(icons.LIMIT + 1), name.lower().endswith(".svg")))
            except Exception as exc:
                report(self, exc)

    def confirm_lookup(self):
        address = self.address.text().strip()
        host = icons.public_host(address)
        if QMessageBox.question(self, "External icon lookup",
                f"Send {host} to DuckDuckGo for an icon? The URL path and cookies stay private. "
                "Skip this for private or work portals.",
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
        self.fetch.setText("Fetching…")
        self.fetch.setEnabled(False)
        self.commit.setEnabled(False)

        def worker():
            try:
                data = icons.external_icon(address) if external else icons.fetch(address, directory)
                error = ""
            except Exception as exc:
                data, error = None, "No icon available from DuckDuckGo." if external else str(exc)
            try:
                self.fetched.emit(data, error, address)
            except RuntimeError:
                pass  # The editor was closed.
        threading.Thread(target=worker, daemon=True).start()

    @Slot(object, str, str)
    def finish_download(self, data, error, address):
        self.pick.setEnabled(True)
        self.reset.setEnabled(True)
        self.fetch.setText("Fetch")
        self.fetch.setEnabled(True)
        self.commit.setEnabled(True)
        if address == self.address.text().strip() and self.isVisible():
            if error:
                missing = self.image == b"" or (self.image is None and not (self.app and self.app.icon.exists()))
                if core.WINDOWS and missing:
                    self.pending_icon = address
                    error += " Save and launch the app. Fjäder will look for the icon in its browser profile."
                else:
                    error += " Choose a local PNG or SVG, or retry after opening the app."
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
                           self.engine.currentData(), auto_icon=self.pending_icon == self.address.text().strip())
            if not browsers.installed(app.browser):
                raise ValueError(f"Install {browsers.LABELS[app.browser]} or choose another browser.")
            core.save(app, self.image)
            self.accept()
        except Exception as exc:
            report(self, exc)


class AppList(QListWidget):
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.doItemsLayout()


class Manager(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fjäder 1.2.5")
        self.setWindowIcon(QApplication.windowIcon() if not QApplication.windowIcon().isNull()
                           else QIcon(str(core.ROOT.parent / "se.fjader.Manager.svg")))
        self.setObjectName("surface")
        self.fg = style(self)
        self.resize(690, 590)
        self.setMinimumWidth(390)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name or website")
        self.search.addAction(icon("search", self.fg), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        top.addWidget(self.search)
        top.addWidget(tool("link", "Open link in default browser", self.link, self.fg))
        add = tool("add", "New app", lambda: self.edit(None), "#172727")
        add.setObjectName("primary")
        layout.addLayout(top)
        top.addWidget(add)
        layout.addSpacing(5)
        layout.addWidget(label("Web apps", "heading"))
        layout.addWidget(label("Click to launch. Close the app before managing extensions.", "muted"))
        self.rows = AppList()
        self.rows.setSelectionMode(QListWidget.NoSelection)
        self.rows.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self.rows)
        self.empty = label("", "muted")
        layout.addWidget(self.empty)
        layout.addStretch(1)
        self.search.textChanged.connect(self.refresh)
        self.refresh()

    def resizeEvent(self, event):
        margin = max(18, min(64, (self.width()-400)//4))
        self.layout().setContentsMargins(margin, 20, margin, 20)
        super().resizeEvent(event)

    def refresh(self):
        query = self.search.text().casefold()
        self.rows.clear()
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
            line.addWidget(tool("extensions", "Extensions", lambda app=a: self.action("Extensions", app), "#d36165"))
            line.addWidget(tool("edit", "Edit", lambda app=a: self.edit(app), self.fg))
            self.rows.setItemWidget(item, widget)
        count = self.rows.count()
        self.rows.setMaximumHeight(count * 60 + 2)
        self.rows.setVisible(bool(count))
        self.empty.setText("No matches" if query else "Use + to add your first web app.")
        self.empty.setVisible(not count)
        self.rows.doItemsLayout()

    def edit(self, app):
        dialog = Editor(self, app)
        if dialog.exec():
            self.search.clear()
            self.refresh()
        dialog.deleteLater()

    def action(self, mode, app):
        try:
            if mode == "Remove":
                if QMessageBox.question(self, "Remove app", "Remove the selected shortcut and app settings?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
                shared = any(a.id != app.id and a.directory == app.directory for a in core.apps())
                purge = not shared and QMessageBox.question(
                    self, "Profile data", "Permanently delete this profile and its logins too?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes
                wolf.remove(app, purge)
                return True
            else:
                _, setup = wolf.launch(app.id, mode == "Extensions")
                if core.WINDOWS and mode == "Open" and app.auto_icon and not app.icon.exists():
                    self.watch_icon(app, 20)
                if setup and mode == "Open":
                    report(self, "Install or enable uBlock Origin by Raymond Hill. Close all windows for this profile, then open the app again.")
        except Exception as exc:
            report(self, exc)

    def watch_icon(self, app, remaining):
        if app.icon.exists():
            self.refresh()
        elif remaining and self.isVisible():
            QTimer.singleShot(1000, self, lambda: self.watch_icon(app, remaining - 1))

    def link(self):
        text = QApplication.clipboard().text()
        address, ok = QInputDialog.getText(self, "Open in default browser", "URL",
                                           text=text if text.startswith(("https://", "http://")) else "")
        if ok:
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
