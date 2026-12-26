from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QMenuBar

from automaton_gui.framework.input.WindowAccessKeys import REFRESH_MS
from automaton_gui.preview.Fakes import FAKE_DEFAULTS, FAKE_STAGES, FAKE_TYPES
from automaton_gui.screens.accounts.AccountSelect import AccountButton, AccountSelectGUI
from automaton_gui.screens.battery.Refill import RefillGUI
from automaton_gui.screens.Confirm import ConfirmGUI
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.stages.StageModel import BONUS_CHOOSE, BonusConfig, EnergyConfig
from automaton_gui.screens.stages.StageSelect import StageSelectGUI
from automaton_gui.screens.stages.StageTeam import TeamChoice, TeamOption

ALT = Qt.KeyboardModifier.AltModifier


def _Shown(qapp, window):
    window.show()
    window.activateWindow()
    qapp.processEvents()
    return window


def _HoldAlt(window):
    QTest.keyPress(window, Qt.Key.Key_Alt, ALT)


def _KeyOf(window, control):
    label = next((label for label in window.findChildren(QLabel) if label.buddy() is control), None)
    return QKeySequence.mnemonic(label.text()) if (label is not None) else control.shortcut()


# Alt stays held: keyClick would let it go too
def _Press(window, control):
    QTest.keyPress(window, _KeyOf(window, control)[0].key(), ALT)


def _Picker():
    types = [replace(stageType, bonusMode=BONUS_CHOOSE) for stageType in FAKE_TYPES]
    return StageSelectGUI(
        types, FAKE_STAGES, FAKE_DEFAULTS, energy=EnergyConfig(bonus=BonusConfig(state=BONUS_CHOOSE)),
        teamChoice=TeamChoice([TeamOption(1, "Alpha"), TeamOption(2, "Beta")], 1))


def test_EveryStagePickerControlHasItsOwnKey(qapp):
    window = _Shown(qapp, _Picker())
    _HoldAlt(window)
    chips = [window._typeChips.Chip(index) for index in range(window._typeChips.count())]
    controls = [*chips, window._amount, window._bonusCheck, window._teamPicker.combo, window._start]
    keys = [_KeyOf(window, control).toString() for control in controls]
    assert all(keys)
    assert len(set(keys)) == len(keys)


def test_AStageTypeKeyPicksItAndGoesToItsStages(qapp):
    window = _Shown(qapp, _Picker())
    _HoldAlt(window)
    _Press(window, window._typeChips.Chip(1))
    assert window._CurrentTypeId() == FAKE_TYPES[1].id
    assert window._stageList.hasFocus()
    QTest.keyClick(window._stageList, Qt.Key.Key_Down)
    assert window._CurrentStageId()


def test_TheKeysFollowATextThatChangesWhileAltIsHeld(qapp):
    window = _Shown(qapp, _Picker())
    _HoldAlt(window)
    _Press(window, window._typeChips.Chip(3))
    QTest.qWait(REFRESH_MS + 100)
    assert window._amountTitle.text().replace("&", "") == "Runs"
    _Press(window, window._amount)
    assert window._amount.hasFocus()


def test_TheBonusAndTeamKeysWork(qapp):
    window = _Shown(qapp, _Picker())
    before = window._bonusCheck.isChecked()
    _HoldAlt(window)
    _Press(window, window._bonusCheck)
    QTest.qWait(REFRESH_MS + 100)
    assert window._bonusCheck.isChecked() != before
    _Press(window, window._teamPicker.combo)
    assert window._teamPicker.combo.hasFocus()


def test_AccountsArePickedByNumber(qapp):
    picked = []
    accounts = [{"slot": slot, "name": f"Account {slot}"} for slot in (3, 5)]
    window = _Shown(qapp, AccountSelectGUI({"accounts": accounts}, picked.append, lambda: None))
    _HoldAlt(window)
    buttons = window.findChildren(AccountButton)
    assert [button.shortcut().toString() for button in buttons] == ["Alt+1", "Alt+2"]
    assert not window.findChildren(QMenuBar)
    _Press(window, buttons[1])
    QTest.qWait(200)
    assert picked == [5]


def test_ACountdownKeepsItsKey(qapp):
    results = []
    window = _Shown(qapp, ConfirmGUI(onResult=results.append, countdownSeconds=30))
    _HoldAlt(window)
    window._Tick()
    _Press(window, window._okButton)
    QTest.qWait(200)
    assert results == [True]


def test_RefillFieldsAreReachedByTheirNames(qapp):
    items = [{"key": "a", "label": "Backup", "unit": 60, "owned": 3}, {"key": "b", "label": "Film", "unit": 1, "owned": 9}]
    window = _Shown(qapp, RefillGUI({"target": 60, "runCost": 20, "onHand": 40, "items": items}, lambda _result: None))
    for spin in (window._targetSpin, window._onHand, *window._spins):
        _HoldAlt(window)
        _Press(window, spin)
        assert spin.hasFocus()


def test_WindowsThatCaptureHotkeysLeaveAltAlone():
    assert not IniEditor.accessKeys
