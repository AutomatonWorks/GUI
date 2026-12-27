import sys

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QPlainTextEdit, QPushButton

from automaton_gui.App import GuiHost
from automaton_gui.ipc.Protocol import Message
from automaton_gui.screens.Report import COLOR_FAILED, OpenReportGui, ReportGUI


def _Dismissals():
    calls = []
    return calls, lambda: calls.append("dismissed")


def _Payload(error=None):
    return {
        "title": "Report",
        "header": None,
        "items": [
            {"status": "done", "name": "Mail", "detail": "3 claimed"},
            {"status": "done", "name": "Training", "detail": ""},
            {"status": "locked", "name": "Bounty", "detail": "Already claimed"},
        ],
        "error": error,
        "log_file": "",
        "strings": {},
    }


def _ButtonTexts(window):
    return [button.text() for button in window.findChildren(QPushButton)]


def test_ItemTextIsOnePlainLine(qapp):
    assert ReportGUI._ItemText({"name": "Mail", "detail": "3 claimed"}) == "Mail: 3 claimed"
    assert ReportGUI._ItemText({"name": "Training", "detail": ""}) == "Training"


def test_OnlyAFailedLineIsRed(qapp):
    items = [{"status": status, "name": status, "detail": ""}
             for status in ("done", "locked", "nothing", "failed", "info")]
    window = ReportGUI({**_Payload(), "items": items})
    texts = {label.text(): label for label in window.findChildren(QLabel)}
    red = [item["name"] for item in items if COLOR_FAILED in texts[item["name"]].styleSheet()]
    assert red == ["failed"]


def test_NoErrorOnlyOkButton(qapp):
    assert _ButtonTexts(ReportGUI(_Payload())) == ["OK"]


def test_ErrorAddsCopyButtonsAndConsole(qapp):
    window = ReportGUI(_Payload({"summary": "Boom", "text": "line1\nline2"}))
    assert _ButtonTexts(window) == ["Copy error", "Copy session log", "OK"]
    assert window.findChild(QPlainTextEdit).toPlainText() == "line1\nline2"


def test_CopyErrorFencesClipboard(qapp):
    window = ReportGUI(_Payload({"summary": "Boom", "text": "line1\nline2"}))
    window._CopyError()
    assert QApplication.clipboard().text() == "```\nline1\nline2\n```"


def test_AReportNamesItsAccountInTheTitleAndOnTheScreen(qapp):
    window = ReportGUI({**_Payload(), "account": "Alt"})
    assert window.windowTitle().startswith("Alt - Report")
    assert window.findChild(QLabel, "reportAccount").text() == "Alt"
    unnamed = ReportGUI(_Payload())
    assert unnamed.windowTitle().startswith("Report")
    assert unnamed.findChild(QLabel, "reportAccount") is None


def test_StaysOnTopUnlessPayloadSaysNot(qapp):
    onTop = Qt.WindowType.WindowStaysOnTopHint
    assert bool(ReportGUI(_Payload()).windowFlags() & onTop)
    assert not bool(ReportGUI({**_Payload(), "on_top": False}).windowFlags() & onTop)


@pytest.mark.parametrize("onTop", [True, False])
def test_AReportOfAManagerRunNeverTakesTheForeground(qapp, monkeypatch, onTop):
    forced = []
    monkeypatch.setattr("automaton_gui.framework.layout.Window.ForceForeground", lambda *args: forced.append(args))
    report = ReportGUI({**_Payload(), "on_top": onTop})
    report.ShowCentered()
    assert report.isVisible()
    assert bool(forced) is onTop
    assert report.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating) is not onTop
    report.close()


@pytest.mark.parametrize("keepsAppOpen", [True, False])
def test_OnlyAReportWithSomeoneToReadItKeepsTheAppOpen(qapp, monkeypatch, keepsAppOpen):
    quits = []
    monkeypatch.setattr(qapp, "quit", lambda: quits.append("quit"))
    host = GuiHost(qapp, lambda message: None)
    host.Handle(Message("show_report", {**_Payload(), "keeps_app_open": keepsAppOpen}), lambda kind, data: None)
    host.Handle(Message("quit", {}), lambda kind, data: None)
    assert quits == ([] if keepsAppOpen else ["quit"])
    host._openWindows[-1].close()


def test_QuitImportsNoScreen(qapp, monkeypatch):
    # after a self-update nothing more can be imported from the replaced exe
    quits = []
    monkeypatch.setattr(qapp, "quit", lambda: quits.append("quit"))
    host = GuiHost(qapp, lambda message: None)
    host.Handle(Message("show_alert", {"message": "Hello"}), lambda kind, data: None)
    monkeypatch.setitem(sys.modules, "automaton_gui.screens.Report", None)
    host.Handle(Message("quit", {}), lambda kind, data: None)
    assert quits == ["quit"]


def test_EnterAndCloseDismissOnce(qapp):
    calls, onDismiss = _Dismissals()
    window = OpenReportGui(_Payload(), onDismiss)
    window.OnEnter()
    window.close()
    assert calls == ["dismissed"]


def test_DismissWithXNotifies(qapp):
    calls, onDismiss = _Dismissals()
    window = OpenReportGui(_Payload(), onDismiss)
    window.close()
    assert calls == ["dismissed"]
