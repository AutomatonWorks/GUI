from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPlainTextEdit, QPushButton

from automaton_gui.screens.Report import OpenReportGui, ReportGUI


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


def test_StaysOnTopUnlessPayloadSaysNot(qapp):
    onTop = Qt.WindowType.WindowStaysOnTopHint
    assert bool(ReportGUI(_Payload()).windowFlags() & onTop)
    assert not bool(ReportGUI({**_Payload(), "on_top": False}).windowFlags() & onTop)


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
