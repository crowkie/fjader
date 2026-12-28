import importlib.util
from io import BytesIO
from PIL import Image
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fjader import core

@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Portable Qt dependencies")
class PortableTests(unittest.TestCase):
    def test_windows_icon(self):
        with Image.open("se.fjader.Manager.ico") as image:
            self.assertTrue({(16, 16), (32, 32), (48, 48), (256, 256)} <= image.ico.sizes())

    def test_editor(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from fjader import portable
        qt = portable.QApplication.instance() or portable.QApplication([])
        portable.dark_theme(qt)
        self.assertLess(qt.palette().window().color().lightness(), 128)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch.multiple(core, BASE=base, APPS=base/"apps", PROFILES=base/"profiles",
                                MENU=base/"menu"), patch("fjader.browsers.installed", return_value=True):
                window = portable.Manager()
                editor = portable.Editor(window)
                editor.name.setText("Example")
                editor.address.setText("https://example.org/")
                editor.engine.setCurrentIndex(editor.engine.findData("firefox"))
                self.assertFalse(editor.require.isChecked())
                self.assertTrue(editor.keep.isChecked())
                with patch.object(portable.QFileDialog, "getOpenFileName", return_value=("se.fjader.Manager.svg", "")):
                    editor.choose()
                self.assertEqual(Image.open(BytesIO(editor.image)).size, (256, 256))
                from PySide6.QtCore import QEventLoop, QTimer
                data = BytesIO()
                Image.new("RGB", (32, 32), "purple").save(data, "PNG")
                editor.show()
                editor.show_icon(b"")
                with patch.object(core, "WINDOWS", True):
                    editor.finish_download(None, "HTTP 403", editor.address.text())
                self.assertTrue(editor.feedback.isVisible())
                self.assertEqual(editor.pending_icon, editor.address.text())
                loop = QEventLoop()
                editor.fetched.connect(loop.quit)
                with patch("fjader.icons.fetch", return_value=data.getvalue()):
                    editor.fetch.click()
                    QTimer.singleShot(3000, loop.quit)
                    loop.exec()
                self.assertEqual(editor.image, data.getvalue())
                self.assertIsNone(editor.pending_icon)
                self.assertFalse(editor.feedback.isVisible())
                self.assertFalse(editor.preview.pixmap().isNull())
                editor.show_address.setChecked(True)
                editor.save()
                saved = core.apps()[0]
                self.assertTrue(saved.show_address)
                from test_extensions import addon, profile
                from fjader import extensions
                profile(base/"everyday/abc", addon("one@test", "One & <only>"))
                with patch.object(extensions, "roots", return_value=[("firefox", base/"everyday")]):
                    screen = portable.Extensions(window, saved)
                    screen.show()
                    screen.switches["one@test"].setChecked(True)
                    screen.save("Extensions")
                    self.assertEqual(screen.page, "Extensions")
                    self.assertTrue(portable.Extensions(window, saved).switches["one@test"].isChecked())
                    # A new app is followed by the same screen.
                    with patch.object(portable, "Editor") as made, patch.object(window, "extensions") as follow:
                        made.return_value.exec.return_value = 1
                        window.edit(None)
                        follow.assert_called_once_with(made.return_value.saved)
                backup = base / "backup.json"
                with patch.object(portable, "report") as report:
                    with patch.object(portable.QFileDialog, "getSaveFileName", return_value=(str(backup), "")):
                        window.export()
                    with patch.object(portable.QFileDialog, "getOpenFileName", return_value=(str(backup), "")):
                        window.restore()
                    window.finish_check(None, "offline")
                    self.assertEqual(report.call_count, 3)
                self.assertTrue(backup.is_file())
                self.assertTrue(saved.icon.is_file())
                if core.WINDOWS:
                    self.assertTrue(saved.icon.with_suffix(".ico").is_file())
                window.refresh()
                self.assertEqual(window.rows.count(), 1)
                window.show()
                window.resize(410, 500)
                qt.processEvents()
                row = window.rows.itemWidget(window.rows.item(0))
                buttons = row.findChildren(portable.Button)
                self.assertEqual(len(buttons), 3)
                self.assertLess(buttons[-1].geometry().right(), window.rows.viewport().width())
                with patch("fjader.wolf.launch", return_value=(None, False)) as launch:
                    buttons[0].click()
                    launch.assert_called_once_with(saved.id, False)
                window.search.setText("no match")
                self.assertEqual(window.rows.count(), 0)
                self.assertEqual(core.apps()[0].browser, "firefox")
                window.close()
                qt.processEvents()

    def test_motion(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from fjader import motion, portable
        from PySide6.QtTest import QTest
        qt = portable.QApplication.instance() or portable.QApplication([])
        for enabled in (True, False):
            with patch.object(motion, "enabled", return_value=enabled):
                switch = motion.Switch()
                switch.setChecked(True)
                self.assertEqual(switch.place, 1)
                switch.show()
                switch.click()
                button = motion.Button("Save")
                button.show()
                button.click()
                box = portable.QWidget()
                portable.QVBoxLayout(box)
                motion.enter(box, 1)
                self.assertEqual(box.graphicsEffect() is not None, enabled)
                box.show()
                QTest.qWait(900 if enabled else 0)
                self.assertAlmostEqual(switch.place, 0)
                self.assertEqual(button.strength, 0)
                self.assertIsNone(box.graphicsEffect())
                for widget in (switch, button, box):
                    widget.close()
        qt.processEvents()

    def test_smooth_wheel(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from fjader import motion, portable
        from PySide6.QtCore import QPoint, QPointF, Qt
        from PySide6.QtGui import QWheelEvent
        from PySide6.QtTest import QTest
        qt = portable.QApplication.instance() or portable.QApplication([])
        area = portable.QScrollArea()
        body = portable.QWidget()
        body.setFixedSize(200, 2000)
        area.setWidget(body)
        area.resize(220, 300)
        motion.Glide(area)
        area.show()
        bar = area.verticalScrollBar()

        def turn(steps):
            point = QPointF(50, 50)
            qt.sendEvent(area.viewport(), QWheelEvent(
                point, area.viewport().mapToGlobal(point), QPoint(), QPoint(0, -120 * steps),
                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
        with patch.object(motion, "enabled", return_value=True):
            turn(1)
            self.assertLess(bar.value(), 90)
            turn(1)
            QTest.qWait(400)
            self.assertEqual(bar.value(), 180)
            turn(100)
            QTest.qWait(400)
            self.assertEqual(bar.value(), bar.maximum())
        with patch.object(motion, "enabled", return_value=False):
            turn(-1)
            self.assertLess(bar.value(), bar.maximum())
        area.close()

    def test_live_language(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from fjader import portable, language
        qt = portable.QApplication.instance() or portable.QApplication([])
        with tempfile.TemporaryDirectory() as tmp, patch.object(language, "_active", None), patch.object(
                language, "system_locale", return_value="de-DE"), patch.multiple(
                core, BASE=Path(tmp), APPS=Path(tmp)/"apps"):
            window = portable.Manager()
            window.search.setText("Example")
            for i, heading, save in [(1, "Webbappar", "Spara"), (2, "Web apps", "Save"), (0, "Web apps", "Save")]:
                window.languages.setCurrentIndex(i)
                self.assertEqual(window.heading.text(), heading)
                self.assertEqual(window.search.text(), "Example")
                editor = portable.Editor(window)
                self.assertEqual(editor.commit.text(), save)
                editor.close()
            window.close()
            qt.processEvents()
