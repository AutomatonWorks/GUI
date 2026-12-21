"""Pytest fixtures and hooks shared by the commons and game test suites."""

import gc
import sys

import pytest

_FAKE_DPAPI = b"fake-dpapi:"


@pytest.fixture
def qapp():
    from automaton_gui.App import BuildApp

    return BuildApp()


@pytest.fixture(autouse=True)
def destroyLeftoverWindows():
    """Every window a test leaves behind is destroyed, not just hidden: hundreds of live leftovers
    make each later restyle (a theme switch) crawl through all of them."""
    yield
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        return
    for widget in app.topLevelWidgets():
        widget.hide()
        widget.deleteLater()
    app.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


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
