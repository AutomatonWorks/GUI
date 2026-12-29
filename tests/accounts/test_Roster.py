import pytest
from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QPushButton, QWidget

from automaton_gui.config.Roster import ChangesFrom, EnabledIds
from automaton_gui.screens.accounts.AccountManager import AccountManagerGUI
from automaton_gui.screens.roster.RosterPicker import RosterPicker
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import BoolSetting, Group, RosterItem, RosterSetting

# newest first; Cleo and Abel start enabled
ROSTER = [
    RosterItem(4, "Dora", "", "A", False),
    RosterItem(3, "Cleo", "", "S", True),
    RosterItem(2, "Bruno", "", "A", False),
    RosterItem(1, "Abel", "", "S", True),
]


def _Picker(enabled=(1, 3), saved=None) -> RosterPicker:
    return RosterPicker("Agents", "Pick", ROSTER, enabled, (saved.append if (saved is not None) else lambda ids: None))


def _Names(picker: RosterPicker) -> list[str]:
    return [tile.item.name for tile in picker.ShownTiles()]


def _Accounts(tmp_path, value: str | None = None) -> AccountManagerGUI:
    file = tmp_path / "Accounts.ini"
    IniApply(file, {("Account0", "mail"): "a"} | ({} if (value is None) else {("Account0", "agents"): value}))
    return AccountManagerGUI(file, [Group("", [RosterSetting("agents", "Agents", ROSTER)])])


# ---- saved text ------------------------------------------------------------------
@pytest.mark.parametrize("enabled", [set(), {1, 3}, {1, 2, 3, 4}, {2}])
def test_ChangesRebuildTheSameSelection(enabled):
    assert EnabledIds({1, 3}, ChangesFrom({1, 3}, enabled)) == enabled


def test_DefaultsSaveNothing():
    assert ChangesFrom({1, 3}, {3, 1}) == ""


def test_ANewDefaultReachesASavedSelection():
    saved = ChangesFrom({1, 3}, {1, 2})
    assert EnabledIds({1, 3, 5}, saved) == {1, 2, 5}


def test_BrokenTextIsIgnored():
    assert EnabledIds({1}, "+2, x, -, +abc,3") == {1, 2}


# ---- window ----------------------------------------------------------------------
def test_OpeningShowsNoTileAsItsOwnWindow(qapp):
    class ShownWindows(QObject):
        def __init__(self) -> None:
            super().__init__()
            self.names = []

        def eventFilter(self, watched, event) -> bool:
            if (event.type() == QEvent.Type.Show) and isinstance(watched, QWidget) and watched.isWindow():
                self.names.append(type(watched).__name__)
            return False

    shown = ShownWindows()
    qapp.installEventFilter(shown)
    try:
        picker = _Picker()
        picker.ShowCentered()
        picker.close()
    finally:
        qapp.removeEventFilter(shown)
    assert shown.names == ["RosterPicker"]


def test_OrderButtonSwapsNewestFirstAndName(qapp):
    picker = _Picker()
    assert _Names(picker) == ["Dora", "Cleo", "Bruno", "Abel"]
    picker._orderBtn.click()
    assert _Names(picker) == ["Abel", "Bruno", "Cleo", "Dora"]
    picker._orderBtn.click()
    assert _Names(picker) == ["Dora", "Cleo", "Bruno", "Abel"]


def test_RankButtonsFilter(qapp):
    picker = _Picker()
    picker._rankBtns["S"].click()
    assert _Names(picker) == ["Cleo", "Abel"]
    picker._rankBtns["A"].click()
    assert len(_Names(picker)) == len(ROSTER)
    picker._rankBtns["S"].click()
    assert _Names(picker) == ["Dora", "Bruno"]


def test_EnableAllOnlyTouchesTheShownRank(qapp):
    picker = _Picker(enabled=())
    picker._rankBtns["A"].click()
    picker._SetShown(True)
    assert picker.Enabled() == {2, 4}


def _ClickDefaults(picker: RosterPicker) -> None:
    next(button for button in picker.findChildren(QPushButton) if button.text() == "Defaults").click()


def test_DefaultsButtonRestoresTheDefaults(qapp):
    picker = _Picker(enabled=(2, 3, 4))
    _ClickDefaults(picker)
    assert picker.Enabled() == {1, 3}


def test_DefaultsButtonOnlyTouchesTheShownRank(qapp):
    picker = _Picker(enabled=(2, 4))
    picker._rankBtns["S"].click()
    _ClickDefaults(picker)
    assert picker.Enabled() == {1, 2, 3, 4}


def test_SaveHandsOverTheSelectionAndCancelDoesNot(qapp):
    saved = []
    picker = _Picker(saved=saved)
    picker._SetShown(False)
    picker.close()
    assert saved == []
    picker = _Picker(saved=saved)
    picker._SetShown(False)
    picker.Save()
    assert saved == [set()]


# ---- in the account settings -----------------------------------------------------
def test_ThePickedListIsWrittenByTheAccountSave(qapp, tmp_path):
    editor = _Accounts(tmp_path)
    field = editor._controls["Account0.agents"]
    assert field.text() == "2 of 4 enabled"
    picker = field.OpenPicker()
    picker._SetShown(True)
    picker.Save()
    assert field.text() == "4 of 4 enabled"
    assert editor.IsDirty()
    assert IniRead(editor.file, "Account0", "agents", "") == ""
    editor.Save()
    assert IniRead(editor.file, "Account0", "agents", "") == "+2,+4"


def test_SwitchedOffNobodyIsEnabledAndSwitchedOnThePicksAreBack(qapp, tmp_path):
    file = tmp_path / "Accounts.ini"
    IniApply(file, {("Account0", "agents"): "+2"})
    editor = AccountManagerGUI(file, [Group("", [BoolSetting("on", "On", default=1),
                                                 RosterSetting("agents", "Agents", ROSTER, enabledBy="on")])])
    field = editor._controls["Account0.agents"]
    assert field.text() == "3 of 4 enabled"
    editor._controls["Account0.on"].setChecked(False)
    assert (field.text(), field.isEnabled()) == ("0 of 4 enabled", False)
    editor.Save()
    assert IniRead(file, "Account0", "agents", "") == "+2"
    editor._controls["Account0.on"].setChecked(True)
    assert (field.text(), field.isEnabled()) == ("3 of 4 enabled", True)


def test_ASavedListLoadsAndIsNotAChange(qapp, tmp_path):
    editor = _Accounts(tmp_path, "+2,-1")
    assert editor._controls["Account0.agents"].text() == "2 of 4 enabled"
    assert not editor.IsDirty()
