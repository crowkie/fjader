"""English Qt manager for per-user installations on Bazzite and Windows."""
import threading
import webbrowser
from pathlib import Path
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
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
        self.setWindowTitle("Edit web app" if app else "New web app")
        self.setMinimumWidth(410)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        form = QFormLayout()
        form.setVerticalSpacing(12)
        layout.addLayout(form)
        self.name = QLineEdit(app.name if app else "")
        self.address = QLineEdit(app.address if app else "https://")
        form.addRow("App name", self.name)
        form.addRow("Web address", self.address)
        iconbar = QHBoxLayout()
        self.preview = QLabel()
        self.preview.setFixedSize(32, 32)
        self.preview.setStyleSheet("background: #758398; border-radius: 6px;")
        if app and app.icon.is_file():
            self.preview.setPixmap(QIcon(str(app.icon)).pixmap(32, 32))
        self.fetch = button("Fetch", self.download)
        for item in (self.preview, self.fetch, button("PNG / SVG…", self.choose),
                     button("Reset", lambda: self.show_icon(b""))):
            iconbar.addWidget(item)
        form.addRow("Icon", iconbar)
        self.engine = QComboBox()
        for key in browsers.options():
            self.engine.addItem(browsers.LABELS[key], key)
        self.engine.setCurrentIndex(self.engine.findData(app.browser if app else browsers.default()))
        form.addRow("Browser", self.engine)
        self.profile = QComboBox()
        form.addRow("Profile", self.profile)
        size = QHBoxLayout()
        self.width_box, self.height_box = QSpinBox(), QSpinBox()
        self.width_box.setRange(360, 7680)
        self.height_box.setRange(320, 4320)
        self.width_box.setValue(app.width if app else 1200)
        self.height_box.setValue(app.height if app else 820)
        size.addWidget(self.width_box)
        size.addWidget(QLabel("×"))
        size.addWidget(self.height_box)
        form.addRow("Window (px)", size)
        self.header = QCheckBox("Compact title bar")
        self.header.setChecked(app.modern_header if app else True)
        self.keep = QCheckBox("Keep cookies and site data between launches")
        self.require = QCheckBox("Require active uBlock Origin before opening the site")
        self.require.setChecked(app.require_ubo if app else False)
        for check in (self.header, self.keep, self.require):
            layout.addWidget(check)
        note = QLabel("Shared profiles use the same extensions and logins. Close one app before opening another with the same profile.")
        note.setWordWrap(True)
        layout.addWidget(note)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Cancel", self.reject))
        self.commit = button("Save", self.save)
        actions.addWidget(self.commit)
        layout.addLayout(actions)
        self.engine.currentIndexChanged.connect(self.profiles)
        self.profile.currentIndexChanged.connect(self.profile_changed)
        self.fetched.connect(self.finish_download)
        self.profiles()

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
        self.keep.setChecked(members[0].keep if members else False)

    def show_icon(self, data):
        pix = QPixmap()
        if data:
            if not pix.loadFromData(data):
                report(self, "Could not display the icon. Select a local PNG or SVG.")
                return
        self.preview.setPixmap(QIcon(pix).pixmap(32, 32))
        self.image = data

    def choose(self):
        name, _ = QFileDialog.getOpenFileName(self, "Select an icon", "", "Icons (*.svg *.png)")
        if name:
            try:
                with open(name, "rb") as stream:
                    self.show_icon(icons.convert(stream.read(icons.LIMIT + 1), name.lower().endswith(".svg")))
            except Exception as exc:
                report(self, exc)

    def download(self):
        address = self.address.text().strip()
        self.fetch.setText("Fetching…")
        self.fetch.setEnabled(False)
        self.commit.setEnabled(False)

        def worker():
            try:
                data, error = icons.fetch(address), ""
            except Exception as exc:
                data, error = None, str(exc)
            try:
                self.fetched.emit(data, error, address)
            except RuntimeError:
                pass  # The editor was closed.
        threading.Thread(target=worker, daemon=True).start()

    def finish_download(self, data, error, address):
        self.fetch.setText("Fetch")
        self.fetch.setEnabled(True)
        self.commit.setEnabled(True)
        if address == self.address.text().strip() and self.isVisible():
            if error:
                report(self, error)
            else:
                self.show_icon(data)

    def save(self):
        try:
            app = core.App(self.uid, self.name.text().strip(), core.site_address(self.address.text()),
                           self.profile.currentData(), self.width_box.value(), self.height_box.value(),
                           self.keep.isChecked(), self.require.isChecked(), self.header.isChecked(),
                           self.engine.currentData())
            if not browsers.installed(app.browser):
                raise ValueError(f"Install {browsers.LABELS[app.browser]} or choose another browser.")
            core.save(app, self.image)
            self.accept()
        except Exception as exc:
            report(self, exc)


class Manager(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fjäder")
        self.setWindowIcon(QIcon(str(core.ROOT.parent / "se.fjader.Manager.svg")))
        self.resize(660, 460)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search web apps")
        top.addWidget(self.search)
        top.addWidget(button("Open link…", self.link))
        top.addWidget(button("+ New app", lambda: self.edit(None)))
        layout.addLayout(top)
        self.rows = QListWidget()
        self.rows.setSpacing(4)
        self.rows.setAlternatingRowColors(True)
        self.rows.itemDoubleClicked.connect(lambda *_: self.action("Open"))
        layout.addWidget(self.rows)
        actions = QHBoxLayout()
        self.buttons = []
        for label in ("Open", "Extensions", "Edit", "Remove"):
            item = button(label, lambda key=label: self.action(key))
            self.buttons.append(item)
            actions.addWidget(item)
        layout.addLayout(actions)
        self.search.textChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        query = self.search.text().casefold()
        self.items = [a for a in core.apps() if query in (a.name + " " + a.address).casefold()]
        self.rows.clear()
        for a in self.items:
            status = {"Aktivt": "active", "Inaktiverat": "disabled"}.get(wolf.ublock(a), "unconfirmed")
            details = f"{browsers.LABELS[a.browser]}   ·   {core.urlsplit(a.address).netloc}"
            if a.require_ubo:
                details += f"   ·   uBlock Origin {status}"
            row = QListWidgetItem(f"{a.name}\n{details}")
            if a.icon.exists():
                row.setIcon(QIcon(str(a.icon)))
            self.rows.addItem(row)
        if self.items:
            self.rows.setCurrentRow(0)
        for b in self.buttons:
            b.setEnabled(bool(self.items))

    def edit(self, app):
        dialog = Editor(self, app)
        if dialog.exec():
            self.search.clear()
            self.refresh()
        dialog.deleteLater()

    def action(self, mode):
        if self.rows.currentRow() < 0:
            return
        app = self.items[self.rows.currentRow()]
        try:
            if mode == "Edit":
                self.edit(app)
            elif mode == "Remove":
                if QMessageBox.question(self, "Remove app", "Remove the selected shortcut and app settings?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return
                shared = any(a.id != app.id and a.directory == app.directory for a in core.apps())
                purge = not shared and QMessageBox.question(
                    self, "Profile data", "Permanently delete this profile and its logins too?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes
                wolf.remove(app, purge)
                self.refresh()
            else:
                _, setup = wolf.launch(app.id, mode == "Extensions")
                if setup and mode == "Open":
                    report(self, "Install or enable uBlock Origin by Raymond Hill. Close all windows for this profile, then open the app again.")
        except Exception as exc:
            report(self, exc)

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
    app = QApplication([])
    app.setApplicationName("Fjäder")
    app.setStyleSheet("QPushButton, QLineEdit, QComboBox, QSpinBox { padding: 6px; } QListWidget::item { padding: 8px; }")
    window = Manager()
    window.show()
    if message:
        QTimer.singleShot(0, lambda: report(window, message))
    elif link:
        QTimer.singleShot(0, window.link)
    return app.exec()
