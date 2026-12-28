"""The app's exit while settings are unsaved: a No to discarding keeps the window, and the app ends once it is saved."""

import pytest
from PySide6.QtCore import QTimer

from automaton_gui import App as AppModule
from automaton_gui.App import GuiHost
from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.ipc import Message


class _Settings(GuiApp):
    title = "Settings"
    isDirty = True
    discards = False
    questions = 0

    def IsDirty(self):
        return self.isDirty

    def OnClose(self):
        if not self.isDirty:
            return False
        self.questions += 1
        return not self.discards


@pytest.fixture
def run(qapp, monkeypatch):
    """run(window, action) asks the app to quit, runs action after the answer; True when the app then ended."""
    monkeypatch.setattr(AppModule, "SAVE_POLL_MS", 5)

    def Run(window, action=lambda: None):
        host = GuiHost(qapp, lambda message: None)
        window.show()

        def Ask():
            host.Handle(Message("quit", {}), lambda kind, data: None)
            QTimer.singleShot(40, action)

        # the app's own loop: only its end proves the quit
        stop = QTimer(singleShot=True, interval=400)
        stop.timeout.connect(lambda: qapp.exit(1))
        QTimer.singleShot(0, Ask)
        stop.start()
        code = qapp.exec()
        stop.stop()
        # lets a waiting host end inside this test
        window.isDirty = False
        window.close()
        stop.start(50)
        qapp.exec()
        stop.stop()
        return code == 0

    return Run


def test_NothingUnsavedEndsAtOnce(run):
    window = _Settings()
    window.isDirty = False
    assert run(window)
    assert window.questions == 0


def test_DiscardingEndsAtOnce(run):
    window = _Settings()
    window.discards = True
    assert run(window)
    assert window.questions == 1


def test_UnsavedSettingsKeepTheAppOpenAndAskOnce(run):
    window = _Settings()
    assert not run(window)
    assert window.questions == 1


def test_SavingEndsTheApp(run):
    window = _Settings()
    assert run(window, lambda: setattr(window, "isDirty", False))
    assert window.questions == 1


def test_ClosingAndDiscardingLaterEndsTheApp(run):
    window = _Settings()

    def Discard():
        window.discards = True
        window.close()

    assert run(window, Discard)
    assert window.questions == 2
