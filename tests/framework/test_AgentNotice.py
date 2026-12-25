from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QEventLoop, Qt, QTimer
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QPushButton

from automaton_gui.App import GuiHost
from automaton_gui.FakeGame import GameConf
from automaton_gui.ipc import Message
from automaton_gui.screens.AgentNotice import AgentNoticeGUI, OpenAgentNoticeGui

CHARACTERS = Path(GameConf.__file__).parent / ".img" / "characters"
REJECTED = str(CHARACTERS / "One.png")
SUGGESTIONS = [{"name": name, "image": str(CHARACTERS / f"{name}.png")} for name in ("Two", "Three")]
ACKNOWLEDGED = [("agent_notice_result", {"timed_out": 0})]


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _Open(reply, **changes):
    values = {"image": REJECTED, "suggestionsTitle": "Try these", "suggestions": SUGGESTIONS, **changes}
    return OpenAgentNoticeGui(reply, "Title", "Heading", "Message", **values)


def _Texts(window) -> list[str]:
    return [label.text() for label in window.findChildren(QLabel) if label.text()]


def _Pictures(window) -> int:
    return sum(1 for label in window.findChildren(QLabel) if not label.pixmap().isNull())


def _Wait(milliseconds: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def test_ShowsTheNoticeWithItsSuggestions(qapp):
    window = _Open(FakeReply())
    assert {"Heading", "Message", "Try these", "Two", "Three"} <= set(_Texts(window))
    assert _Pictures(window) == 3


def test_ItHasNoMenus(qapp):
    assert _Open(FakeReply()).menuBar().actions() == []


@pytest.mark.parametrize("ratio", [1.0, 1.5, 2.0])
def test_PortraitsKeepTheirSizeOnAScaledScreen(qapp, monkeypatch, ratio):
    monkeypatch.setattr(AgentNoticeGUI, "devicePixelRatioF", lambda window: ratio)
    window = _Open(FakeReply())
    pictures = [label for label in window.findChildren(QLabel) if not label.pixmap().isNull()]
    assert sorted(label.sizeHint().height() for label in pictures) == [96, 96, 132]


def test_WithoutAnImageThereIsNoPortrait(qapp):
    window = _Open(FakeReply(), image="")
    assert _Pictures(window) == 2
    heading = next(label for label in window.findChildren(QLabel) if label.text() == "Heading")
    assert heading.x() == window.centralWidget().layout().contentsMargins().left()


def _AreGrey(window) -> list[bool]:
    return [_IsGrey(label.pixmap().toImage()) for label in window.findChildren(QLabel) if not label.pixmap().isNull()]


def _IsGrey(picture) -> bool:
    colors = (picture.pixelColor(x, y) for x in range(0, picture.width(), 4) for y in range(0, picture.height(), 4))
    return all((max(c.getRgb()[:3]) - min(c.getRgb()[:3])) <= 4 for c in colors if c.alpha() == 255)


@pytest.fixture
def redPortrait(qapp, tmp_path) -> str:
    portrait = QPixmap(200, 200)
    portrait.fill(QColor(220, 40, 40))
    image = str(tmp_path / "red.png")
    portrait.save(image)
    return image


def _OpenFromMessage(qapp, data) -> AgentNoticeGUI:
    host = GuiHost(qapp, lambda message: None)
    host.Handle(Message(type="show_agent_notice", data={"title": "Title", **data}), FakeReply())
    return next(w for w in qapp.topLevelWidgets() if isinstance(w, AgentNoticeGUI) and w.isVisible())


@pytest.mark.parametrize("data, grey", [({}, True), ({"image_muted": True}, True), ({"image_muted": False}, False)])
def test_AnAgentThatIsFineKeepsItsColors(qapp, redPortrait, data, grey):
    window = _OpenFromMessage(qapp, {"image": redPortrait, **data})
    assert _AreGrey(window) == [grey]
    window.close()


def test_OfSeveralAgentsOnlyTheWrongOnesAreGrey(qapp, redPortrait):
    muted = [False, True, False, True, True, False]
    selected = [{"name": f"Agent {index}", "image": redPortrait, "muted": grey} for index, grey in enumerate(muted)]
    window = _OpenFromMessage(qapp, {"selected": selected})
    assert _AreGrey(window) == muted
    assert {character["name"] for character in selected} <= set(_Texts(window))
    window.close()


def test_WithoutSuggestionsThereIsNoDivider(qapp):
    window = _Open(FakeReply(), suggestions=[])
    assert "Try these" not in _Texts(window)
    assert _Pictures(window) == 1


def test_OnlyThreeSuggestionsAreShown(qapp):
    four = [{"name": f"Agent {index}", "image": ""} for index in range(4)]
    window = _Open(FakeReply(), suggestions=four)
    assert "Agent 2" in _Texts(window)
    assert "Agent 3" not in _Texts(window)


def test_AnImageThatDoesNotLoadIsLeftOut(qapp, tmp_path):
    missing = str(tmp_path / "missing.png")
    window = _Open(FakeReply(), image=missing, suggestions=[{"name": "Ghost", "image": missing}])
    assert "Ghost" in _Texts(window)
    assert _Pictures(window) == 0


@pytest.mark.parametrize("close", [
    lambda window: window.findChild(QPushButton).click(),
    lambda window: QTest.keyClick(window, Qt.Key.Key_Return),
    lambda window: QTest.keyClick(window, Qt.Key.Key_Escape),
    lambda window: window.close(),
], ids=["ok", "enter", "escape", "x"])
def test_EveryWayOfClosingRepliesOnce(qapp, close):
    reply = FakeReply()
    window = _Open(reply, timeoutMs=40)
    close(window)
    _Wait(120)
    window.close()
    assert reply.replies == ACKNOWLEDGED
    assert not window.isVisible()


def test_TheTimeoutRepliesAndCloses(qapp):
    reply = FakeReply()
    window = _Open(reply, timeoutMs=20)
    _Wait(120)
    assert reply.replies == [("agent_notice_result", {"timed_out": 1})]
    assert not window.isVisible()


def test_WithoutATimeoutItStaysOpen(qapp):
    reply = FakeReply()
    window = _Open(reply)
    _Wait(60)
    assert reply.replies == []
    assert window.isVisible()


def test_TheHostOpensItFromItsMessage(qapp):
    reply = FakeReply()
    host = GuiHost(qapp, lambda message: None)
    host.Handle(Message(type="show_agent_notice", data={
        "title": "Title", "heading": "Heading", "message": "Message", "image": REJECTED,
        "suggestions_title": "Try these", "suggestions": SUGGESTIONS, "timeout_ms": 20,
    }), reply)
    _Wait(120)
    assert reply.replies == [("agent_notice_result", {"timed_out": 1})]
