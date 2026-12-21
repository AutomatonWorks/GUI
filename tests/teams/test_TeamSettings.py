from __future__ import annotations

from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption
from automaton_gui.screens.teams.TeamSettings import SWITCH_CANCEL, SWITCH_DISCARD, SWITCH_SAVE, TeamSettingsGUI

TEAMS = (
    TeamOption(1, "Sunna team", (), "SlotA", "HaveA", "MindSunna", "Sunna"),
    TeamOption(2, "Sunna other", (), "SlotB", "HaveB", "MindSunna", "Sunna"),
    TeamOption(3, "Miyabi team", (), "SlotC", "HaveC", "MindMiyabi", "Miyabi"),
)
CONFIG = StageTeamsConfig(key="StageTeams", allTeams=TEAMS, defaultKey="DefaultTeam")


def _Window(tmp_path, accounts: dict, account: str = "Account0") -> TeamSettingsGUI:
    f = tmp_path / "Accounts.ini"
    IniApply(f, {(section, key): value for section, keys in accounts.items() for key, value in keys.items()})
    window = TeamSettingsGUI(f, CONFIG, account=account)
    window._ConfirmDiscard = lambda: True
    return window


def _DefaultLabels(window) -> list[str]:
    combo = window._defaultCombo
    return [combo.itemText(i) for i in range(combo.count())]


def test_OpensWithTheAccountValues(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {
        "mail": "a", "HaveA": 1, "SlotA": 0, "HaveC": 1, "SlotC": 7, "MindSunna": 2, "DefaultTeam": 3}})
    sunna, other, miyabi = window._cards
    assert sunna.slot.value() == 1
    assert miyabi.slot.value() == 7
    assert not other.slot.isEnabled()
    assert other.mindscape.value() == 2
    assert _DefaultLabels(window) == ["Sunna team", "Miyabi team"]
    assert window._defaultCombo.currentText() == "Miyabi team"
    assert window._saveBtn.isEnabled()


def test_DefaultThatIsNotEnabledOpensBlank(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a", "HaveA": 1, "DefaultTeam": 2}})
    assert window._defaultCombo.currentIndex() == -1
    assert not window._saveBtn.isEnabled()


def test_TogglingATeamUpdatesTheDefaultList(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a", "HaveA": 1, "DefaultTeam": 1}})
    window._cards[2].have.setChecked(True)
    assert _DefaultLabels(window) == ["Sunna team", "Miyabi team"]
    assert window._defaultCombo.currentText() == "Sunna team"


def test_UncheckingTheDefaultBlocksSaveUntilAnotherIsPicked(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a", "HaveA": 1, "HaveC": 1, "DefaultTeam": 1}})
    window._cards[0].have.setChecked(False)
    assert window._defaultCombo.currentIndex() == -1
    assert not window._saveBtn.isEnabled()
    window._defaultCombo.setCurrentIndex(0)
    assert window._saveBtn.isEnabled()


def test_NoTeamCheckedDisablesTheDefaultAndAllowsSave(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a", "HaveA": 1, "DefaultTeam": 1}})
    window._cards[0].have.setChecked(False)
    assert not window._defaultCombo.isEnabled()
    assert window._saveBtn.isEnabled()
    window.Save()
    assert IniRead(window.file, "Account0", "DefaultTeam") == "0"
    assert IniRead(window.file, "Account0", "HaveA") == "0"


def test_SharedMindscapeFollowsTheOtherCard(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a"}})
    sunna, other, miyabi = window._cards
    other.mindscape.setValue(5)
    assert sunna.mindscape.value() == 5
    assert miyabi.mindscape.value() == 0


def test_SaveWritesTheAccountKeys(qapp, tmp_path):
    saved = []
    window = _Window(tmp_path, {"Account0": {"mail": "a", "HaveA": 1, "SlotA": 4, "SlotB": 9, "DefaultTeam": 1}})
    window._onSave = lambda: saved.append(True)
    sunna, _, miyabi = window._cards
    sunna.have.setChecked(False)
    miyabi.have.setChecked(True)
    miyabi.slot.setValue(12)
    miyabi.mindscape.setValue(3)
    sunna.mindscape.setValue(6)
    window._defaultCombo.setCurrentIndex(0)
    window.Save()
    read = lambda key: IniRead(window.file, "Account0", key, "ABSENT")
    assert [read("HaveA"), read("HaveB"), read("HaveC")] == ["0", "0", "1"]
    assert [read("SlotA"), read("SlotB"), read("SlotC")] == ["4", "9", "12"]
    assert [read("MindSunna"), read("MindMiyabi")] == ["6", "3"]
    assert read("DefaultTeam") == "3"
    assert saved == [True]


def test_AMindscapeChangeIsAPlainSave(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a", "MindSunna": 2}})
    window._cards[0].mindscape.setValue(0)
    assert window._saveBtn.text() == "Save"


def test_ChangesSavedBeforeAnAccountSwitchReportOnClose(qapp, tmp_path):
    saved = []
    window = _Window(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}})
    window._onSave = lambda: saved.append(True)
    window._ConfirmSwitch = lambda: SWITCH_SAVE
    window._cards[0].mindscape.setValue(4)
    window._accountCombo.setCurrentIndex(1)
    window.show()
    assert window.close()
    assert saved == [True]


def _TwoAccounts(tmp_path, choice: str) -> TeamSettingsGUI:
    window = _Window(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b", "HaveC": 1, "DefaultTeam": 3}})
    window._ConfirmSwitch = lambda: choice
    window._cards[0].have.setChecked(True)
    window._defaultCombo.setCurrentIndex(0)
    window._accountCombo.setCurrentIndex(1)
    return window


def test_SwitchSaveWritesThenLoadsTheOtherAccount(qapp, tmp_path):
    window = _TwoAccounts(tmp_path, SWITCH_SAVE)
    assert IniRead(window.file, "Account0", "HaveA") == "1"
    assert IniRead(window.file, "Account0", "DefaultTeam") == "1"
    assert window._cards[2].IsChecked() and not window._cards[0].IsChecked()
    assert not window.IsDirty()


def test_SwitchDiscardDropsTheEdits(qapp, tmp_path):
    window = _TwoAccounts(tmp_path, SWITCH_DISCARD)
    assert IniRead(window.file, "Account0", "HaveA", "ABSENT") == "ABSENT"
    assert window._cards[2].IsChecked() and not window._cards[0].IsChecked()


def test_SwitchCancelStaysOnTheAccount(qapp, tmp_path):
    window = _TwoAccounts(tmp_path, SWITCH_CANCEL)
    assert window._accountCombo.currentIndex() == 0
    assert window._cards[0].IsChecked()
    assert window.IsDirty()
    assert IniRead(window.file, "Account0", "HaveA", "ABSENT") == "ABSENT"


def test_ClosingDirtyAsksToDiscard(qapp, tmp_path):
    window = _Window(tmp_path, {"Account0": {"mail": "a"}})
    window.show()
    window._cards[0].have.setChecked(True)
    window._ConfirmDiscard = lambda: False
    assert not window.close()
    window._ConfirmDiscard = lambda: True
    assert window.close()
