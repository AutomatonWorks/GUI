"""Pytest fixtures and hooks shared by the commons and game test suites."""

import gc
import sys

import pytest
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QWidget

_FAKE_DPAPI = b"fake-dpapi:"


class StrayWindows(QObject):
    """Records every widget shown before it had a parent: Qt opens it as its own window until it gets one."""

    SHOWN_ALONE = "shownAlone"

    def __init__(self) -> None:
        super().__init__()
        self._app = None
        self._found: list[str] = []

    def Watch(self, app) -> None:
        if self._app is not app:
            app.installEventFilter(self)
            self._app = app

    def Take(self) -> list[str]:
        found, self._found = self._found, []
        return found

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if (kind == QEvent.Type.Show) and isinstance(watched, QWidget) and watched.isWindow():
            watched.setProperty(self.SHOWN_ALONE, True)
        elif (kind == QEvent.Type.ParentChange) and watched.property(self.SHOWN_ALONE) and (not watched.isWindow()):
            watched.setProperty(self.SHOWN_ALONE, None)
            text = watched.text() if hasattr(watched, "text") else ""
            self._found.append(f"{type(watched).__name__} {text!r} in {type(watched.parentWidget()).__name__}")
        return False


_strayWindows = StrayWindows()


@pytest.fixture
def qapp():
    from automaton_gui.App import BuildApp

    app = BuildApp()
    _strayWindows.Watch(app)
    return app


@pytest.fixture(autouse=True)
def destroyLeftoverWindows():
    """Every window a test leaves behind is destroyed, not just hidden: hundreds of live leftovers
    make each later restyle (a theme switch) crawl through all of them. Also fails the test if a
    widget flashed as its own window."""
    yield
    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    for widget in app.topLevelWidgets():
        widget.hide()
        widget.deleteLater()
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    stray = _strayWindows.Take()
    assert not stray, f"Shown before having a parent: {stray}"


@pytest.fixture(autouse=True)
def fakeDpapiOffWindows(monkeypatch):
    """DPAPI only exists on Windows: elsewhere (the Linux CI) a reversible stand-in that also refuses foreign blobs."""
    if sys.platform == "win32":
        return
    from automaton_gui.config import Secrets

    def Decrypt(data: bytes):
        if not data.startswith(_FAKE_DPAPI):
            return None
        return data[len(_FAKE_DPAPI):]

    monkeypatch.setattr(Secrets, "_Encrypt", lambda data: _FAKE_DPAPI + data)
    monkeypatch.setattr(Secrets, "_Decrypt", Decrypt)


def pytest_sessionfinish(session):
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    for widget in app.topLevelWidgets():
        widget.deleteLater()
    app.processEvents()
    gc.collect()
