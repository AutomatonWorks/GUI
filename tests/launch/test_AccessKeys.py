import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QImage, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton

from automaton_gui.framework.input.AccessKeys import AssignKeys, MarkKey
from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_SECTIONS, FAKE_TEAMS, FakeConfig
from automaton_gui.screens import UpdateNotice
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.launch.Macro import MacroItem, MacroMenu, MacroSection


@pytest.fixture
def config(tmp_path):
    return FakeConfig(confFile=str(tmp_path / "z.conf"), accountsFile=str(tmp_path / "accounts.ini"))


def _Shown(qapp, window):
    window.show()
    window.activateWindow()
    qapp.processEvents()
    return window


def _Keys(window) -> list[str]:
    """Every Alt + key the window answers to, the menu bar's included."""
    central = window.centralWidget()
    texts = [action.text() for action in window.menuBar().actions()]
    texts += [label.text() for label in central.findChildren(QLabel) if label.buddy() and label.isVisibleTo(central)]
    keys = [QKeySequence.mnemonic(text).toString() for text in texts]
    buttons = central.findChildren(QPushButton) + central.findChildren(QCheckBox)
    keys += [button.shortcut().toString() for button in buttons if button.isVisibleTo(central)]
    return [key for key in keys if key]


def _HoldAlt(window):
    QTest.keyPress(window, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)


def _ReleaseAlt(window):
    QTest.keyRelease(window, Qt.Key.Key_Alt)


def _AssertAllReachable(window, controls: int):
    _HoldAlt(window)
    keys = _Keys(window)
    assert len(keys) == len(set(keys)) == (controls + len(window.menuBar().actions()))


def _Press(window, button):
    _HoldAlt(window)
    QTest.keyClick(window, button.shortcut()[0].key(), Qt.KeyboardModifier.AltModifier)


def test_ATextWhoseLettersAreGoneMakesAnotherOneMove():
    assert AssignKeys(["ab", "a"], set()) == ["B", "A"]


def test_NoLetterLeftGivesADigitAfterTheTextlessOnes():
    assert AssignKeys(["a", "a", ""], set()) == ["A", "2", "1"]


def test_TakenKeysAreNotUsed():
    assert AssignKeys(["Do dailies"], {"D"}) == ["O"]


@pytest.mark.parametrize(("text", "key", "marked"), [
    ("Claim Mail", "M", "Claim &Mail"), ("Do Errands", "O", "D&o Errands"), ("R&D", "D", "R&&&D"), ("Mail", "1", "Mail (&1)"),
])
def test_TheKeyIsMarkedInTheText(text, key, marked):
    assert MarkKey(text, key) == marked


def test_EveryMacroMenuControlHasItsOwnKey(qapp, config):
    window = MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)
    rowControls = 5  # help, account, account switcher, preset stage, skip picker
    _AssertAllReachable(window, len(window._buttons) + rowControls)


def test_EveryLaunchMenuControlHasItsOwnKey(qapp, config):
    window = LaunchGUI(FAKE_OPTIONS, FAKE_TEAMS, config=config)
    rowControls = 5  # account, preset stage, skip picker, team, display
    _AssertAllReachable(window, len(window._buttons) + rowControls)


def test_AltAndKeyPicksALaunchMode(qapp):
    picked = []
    window = _Shown(qapp, LaunchGUI(FAKE_OPTIONS, onSelect=picked.append))
    _Press(window, window._buttons[0])
    QTest.qWait(200)
    assert picked == [FAKE_OPTIONS[0].id]


def test_AltAndKeyPicksARefreshedMacro(qapp):
    chosen = []
    window = _Shown(qapp, MacroMenu([MacroSection("One", 2, [MacroItem("a", "Mail")])],
                                    onChoose=lambda macroId, _run: chosen.append(macroId)))
    window.SetSections([MacroSection("One", 2, [MacroItem("b", "Mail"), MacroItem("c", "Forge")])])
    qapp.processEvents()
    _Press(window, window._buttons[0])
    QTest.qWait(200 + qapp.doubleClickInterval())
    assert chosen == ["b"]


def test_EnterPicksTheFocusedLaunchMode(qapp):
    picked = []
    window = _Shown(qapp, LaunchGUI(FAKE_OPTIONS, onSelect=picked.append))
    window._buttons[1].setFocus(Qt.FocusReason.TabFocusReason)
    QTest.keyClick(window._buttons[1], Qt.Key.Key_Return)
    assert picked == [FAKE_OPTIONS[1].id]


def test_TeamPortraitsGetDigits(qapp, tmp_path):
    image = QImage(99, 99, QImage.Format.Format_ARGB32)
    image.fill(0xFF808080)
    image.save(str(tmp_path / "agent.png"))
    teams = [MacroItem(str(index), "A-B-C", (str(tmp_path / "agent.png"),) * 3) for index in range(2)]
    window = MacroMenu([MacroSection("Teams", 4, teams)])
    plain = window._buttons[0].grab().toImage()
    _HoldAlt(window)
    assert [button.shortcut().toString() for button in window._buttons] == ["Alt+1", "Alt+2"]
    assert window._buttons[0].grab().toImage() != plain


@pytest.mark.parametrize("letGo", [
    _ReleaseAlt, lambda window: QCoreApplication.sendEvent(window, QEvent(QEvent.Type.WindowDeactivate)),
])
def test_TheKeysAreThereOnlyWhileAltIsHeld(qapp, config, letGo):
    window = LaunchGUI(FAKE_OPTIONS, config=config)
    central = window.centralWidget()

    def Look():
        texts = [widget.text() for kind in (QLabel, QPushButton, QCheckBox) for widget in central.findChildren(kind)]
        return window._buttons[0].grab().toImage(), texts, _Keys(window)

    plain = Look()
    _HoldAlt(window)
    held = Look()
    assert all(before != during for before, during in zip(plain, held))
    letGo(window)
    assert Look() == plain


def test_TheUpdateStripGetsKeysWhenItAppears(qapp, config):
    window = MacroMenu(FAKE_SECTIONS, config=config)
    _HoldAlt(window)
    before = len(_Keys(window))
    status = {"text": "New version", "notes": "What's new", "notes_url": "https://example.com", "button": "Update",
              "enabled": True}
    try:
        UpdateNotice.SetStatus(status, lambda _message: None)
        _HoldAlt(window)
        keys = _Keys(window)
        assert len(keys) == len(set(keys)) == (before + 2)
    finally:
        UpdateNotice.SetStatus(None, lambda _message: None)
