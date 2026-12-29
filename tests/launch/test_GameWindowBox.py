import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt
from PySide6.QtTest import QSignalSpy, QTest

from automaton_gui.App import GuiHost
from automaton_gui.config.Displays import Display
from automaton_gui.framework.layout.Anchor import SetAnchorProvider
from automaton_gui.ipc import Message
from automaton_gui.preview.Fakes import FAKE_SECTIONS
from automaton_gui.screens.launch import GameWindowBox as Module
from automaton_gui.screens.launch import Macro
from automaton_gui.screens.launch.Macro import OpenMacroGui
from automaton_gui.screens.settings.schema.ChoiceGroups import IndexOfValue

ULTRAWIDE = Display("path-uw", "Display 1: Ultrawide", 3440, 1440, True)
FHD = Display("path-fhd", "Display 2: FHD", 1920, 1080, False)
FULL = {"running": True, "busy": False, "monitor": "PATH-UW", "resolution": "3440x1440", "borderless": True, "fillsMonitor": True}
SMALL = {**FULL, "resolution": "1920x1080", "fillsMonitor": False}

MINIMIZED = {"running": False, "busy": False, "minimized": True}


@pytest.fixture
def sent(monkeypatch):
    monkeypatch.setattr(Module, "ListDisplays", lambda: [ULTRAWIDE, FHD])
    return []


def _Menu(sent, which="macro"):
    return OpenMacroGui(lambda kind, data: None, sent.append, sections=FAKE_SECTIONS, which=which)


def _Opened(sent, state):
    menu = _Menu(sent)
    menu._gameWindowBox._button.click()
    menu.ShowGameWindow(state)
    sent.clear()
    return menu, menu._gameWindowBox


def _Options(combo):
    return [combo.itemData(row) for row in range(combo.count()) if combo.itemData(row) is not None]


def _Pick(combo, value):
    index = IndexOfValue(combo, value)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def test_TheButtonAsksForTheStateAndTheAnswerOpensTheBox(qapp, sent):
    menu = _Menu(sent)
    menu._gameWindowBox._button.click()
    assert [(message.type, message.data) for message in sent] == [("game_window", {})]
    assert menu._gameWindowBox.isHidden()
    host = GuiHost(qapp, sent.append)
    host._Track(menu)
    host.Handle(Message("game_window", FULL), None)
    box = menu._gameWindowBox
    assert box.isVisible()
    assert (box._monitor.currentText(), box._resolution.currentData()) == (ULTRAWIDE.label, "3440x1440")


def test_TheButtonShowsWhereTheGameIs(qapp, sent):
    menu = OpenMacroGui(lambda kind, data: None, sent.append, sections=FAKE_SECTIONS, gameWindow=FULL)
    button = menu._gameWindowBox._button
    assert button.text() == "Display: Ultrawide (UW-QHD)"
    menu.ShowGameWindow({**SMALL, "monitor": FHD.path})
    assert button.text() == "Display: FHD (FHD)"
    menu.ShowGameWindow({**SMALL, "resolution": "1600x900"})
    assert button.text() == "Display: Ultrawide (1600x900)"
    menu.ShowGameWindow({"running": False, "busy": False})
    assert button.text() == "Display"


def test_ALongMonitorNameIsCutOnTheButton(qapp, sent, monkeypatch):
    long = Display("path-uw", "Display 1: " + ("R&D " * 40), 3440, 1440, True)
    monkeypatch.setattr(Module, "ListDisplays", lambda: [long])
    menu = OpenMacroGui(lambda kind, data: None, sent.append, sections=FAKE_SECTIONS, gameWindow=FULL)
    button = menu._gameWindowBox._button
    assert button.width() < (Module.BUTTON_TEXT_MAX_WIDTH + 60)
    assert button.toolTip().endswith("(UW-QHD)")
    assert "R&&D" in button.text()


def test_APickIsSentAndTheFieldsWaitForTheAnswer(qapp, sent):
    menu, box = _Opened(sent, FULL)
    _Pick(box._resolution, "1920x1080")
    assert [message.data for message in sent] == [{"resolution": "1920x1080"}]
    assert not box._resolution.isEnabled()
    menu.ShowGameWindow(SMALL)
    assert box._resolution.isEnabled()
    box._borderless.click()
    assert sent[-1].data == {"borderless": False}
    menu.ShowGameWindow(SMALL)
    _Pick(box._monitor, FHD.path)
    assert sent[-1].data == {"monitor": FHD.path}


def test_OnlySizesTheMonitorFitsAreListed(qapp, sent):
    _menu, box = _Opened(sent, {**FULL, "monitor": FHD.path, "resolution": "1920x1080"})
    assert _Options(box._resolution) == ["1920x1080"]


def test_ATitleBarIsOfferedOnlyWhereItFits(qapp, sent):
    menu, box = _Opened(sent, FULL)
    assert not box._borderless.isEnabled()
    menu.ShowGameWindow(SMALL)
    assert box._borderless.isEnabled()


@pytest.mark.parametrize("state", [{"running": False, "busy": False}, {**SMALL, "busy": True}], ids=["closed", "busy"])
def test_NothingCanBePickedWithoutAFreeGame(qapp, sent, state):
    _menu, box = _Opened(sent, state)
    assert not any(field.isEnabled() for field in (box._monitor, box._resolution, box._borderless))


def test_AMinimizedGameOpensNoBox(qapp, sent):
    _menu, box = _Opened(sent, MINIMIZED)
    assert box.isHidden()
    assert (box._button.text(), box._button.isEnabled()) == ("Game minimized", False)
    box._button.click()
    assert sent == []


def test_HoveringFindsARestoredGame(qapp, sent):
    menu, box = _Opened(sent, MINIMIZED)
    QCoreApplication.sendEvent(box._button, QEvent(QEvent.Type.Enter))
    QTest.qWait(Module.HOVER_OPEN_MS + 100)
    assert [message.data for message in sent] == [{}]
    menu.ShowGameWindow(SMALL)
    assert box.isVisible()
    assert box._button.isEnabled()
    assert box._button.text().startswith("Display: ")


def test_AnOpenBoxClosesWhenTheGameIsMinimized(qapp, sent):
    menu, box = _Opened(sent, SMALL)
    _Pick(box._resolution, "2560x1080")
    menu.ShowGameWindow(MINIMIZED)
    assert box.isHidden()


def test_AnUnsupportedSizeIsShownAsItIs(qapp, sent):
    _menu, box = _Opened(sent, {**SMALL, "resolution": "1600x900"})
    assert (box._resolution.currentIndex(), box._resolution.placeholderText()) == (-1, "1600x900")


def test_EscapeClosesTheBoxAndNotTheMenu(qapp, sent):
    menu, box = _Opened(sent, SMALL)
    QTest.keyClick(box._monitor, Qt.Key.Key_Escape)
    assert box.isHidden()
    assert menu.isVisible()


@pytest.mark.parametrize(("spot", "follows"), [(QPoint(120, 640), True), (QPoint(-50, 10), False)], ids=["on-menu", "elsewhere"])
def test_TheMenuAndTheMouseFollowTheGame(qapp, sent, monkeypatch, spot, follows):
    menu, box = _Opened(sent, SMALL)
    start = menu.frameGeometry().topLeft()
    moved = []

    class FakeCursor:
        pos = staticmethod(lambda: start + spot)
        setPos = staticmethod(moved.append)

    monkeypatch.setattr(Macro, "QCursor", FakeCursor)
    monkeypatch.setattr(menu, "BringToFront", lambda: moved.append("front"))
    SetAnchorProvider(lambda: (3440, 351, 1920, 1080))
    try:
        host = GuiHost(qapp, sent.append)
        host._Track(menu)
        host.Handle(Message("game_moved", {}), None)
    finally:
        SetAnchorProvider(None)
    assert menu.frameGeometry().topLeft() != start
    assert moved == ([menu.frameGeometry().topLeft() + spot] if follows else []) + ["front"]
    assert box.isVisible()


@pytest.fixture
def mouse(monkeypatch):
    """Where the box believes the mouse is, "in" or "out", with waits short enough for a test."""
    place = {"at": "in"}
    monkeypatch.setattr(Module.GameWindowBox, "_HasMouse", lambda self: place["at"] == "in")
    monkeypatch.setattr(Module, "HOVER_OPEN_MS", 1)
    monkeypatch.setattr(Module, "HOVER_CLOSE_MS", 5)
    return place


def _Hover(menu, kind):
    box = menu._gameWindowBox
    timer = box._openTimer if kind == QEvent.Type.Enter else box._closeTimer
    fired = QSignalSpy(timer.timeout)
    QCoreApplication.sendEvent(box._button, QEvent(kind))
    assert fired.count() or fired.wait(2000)


def test_HoveringOpensTheBoxAndLeavingClosesIt(qapp, sent, mouse):
    menu = _Menu(sent)
    box = menu._gameWindowBox
    _Hover(menu, QEvent.Type.Enter)
    assert [message.data for message in sent] == [{}]
    menu.ShowGameWindow(SMALL)
    # on its way from the button into the box
    _Hover(menu, QEvent.Type.Leave)
    assert box.isVisible()
    mouse["at"] = "out"
    _Hover(menu, QEvent.Type.Leave)
    assert box.isHidden()


def test_AClickOnTheButtonDoesNotCloseWhatHoveringOpened(qapp, sent, mouse):
    menu = _Menu(sent)
    _Hover(menu, QEvent.Type.Enter)
    menu.ShowGameWindow(SMALL)
    menu._gameWindowBox._button.click()
    assert menu._gameWindowBox.isVisible()
    assert len(sent) == 1


def test_TheBoxStaysWhileTheGameChanges(qapp, sent, mouse):
    menu, box = _Opened(sent, SMALL)
    _Pick(box._monitor, FHD.path)
    mouse["at"] = "out"
    _Hover(menu, QEvent.Type.Leave)
    assert box.isVisible()
    menu.ShowGameWindow(SMALL)
    assert box.isHidden() or QSignalSpy(box._closeTimer.timeout).wait(2000)
    assert box.isHidden()


def test_AClickBesideTheBoxClosesIt(qapp, sent):
    menu, box = _Opened(sent, SMALL)
    QTest.mouseClick(box, Qt.MouseButton.LeftButton)
    assert box.isVisible()
    QTest.mouseClick(menu.centralWidget(), Qt.MouseButton.LeftButton)
    assert box.isHidden()


def test_AWindowsResolutionChangeAsksForTheState(qapp, sent):
    menu, box = _Opened(sent, FULL)
    box._DisplaysChanged()
    assert [message.data for message in sent] == [{}]
    menu.ShowGameWindow(SMALL)
    _Pick(box._resolution, "3440x1440")
    sent.clear()
    box._DisplaysChanged()
    assert sent == []
