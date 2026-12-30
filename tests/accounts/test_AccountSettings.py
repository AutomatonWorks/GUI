from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QMessageBox

from automaton_gui.screens.accounts.AccountManager import AccountManagerGUI
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    Group,
    NumberSetting,
    TextSetting,
)

SAVE = QMessageBox.StandardButton.Save
DISCARD = QMessageBox.StandardButton.Discard
CANCEL = QMessageBox.StandardButton.Cancel


def _Schema(required: bool = False):
    return [
        Group(
            "",
            [ChoiceSetting("area", "Area", [(1, "North"), (2, "South")], default=1, required=required)],
            [BoolSetting("locked", "Locked", default=0), NumberSetting("runs", "Runs", default=1, disabledBy="locked")],
        )
    ]


def _Manager(tmp_path, accounts: dict, required: bool = False, **kwargs) -> AccountManagerGUI:
    f = tmp_path / "Accounts.ini"
    IniApply(f, {(section, key): value for section, keys in accounts.items() for key, value in keys.items()})
    return AccountManagerGUI(f, _Schema(required), **kwargs)


def _Pick(editor: AccountManagerGUI, section: str) -> None:
    combo = editor._accountCombo
    combo.setCurrentIndex(combo.findData(section))


def _TwoAccounts(tmp_path, answer=None) -> AccountManagerGUI:
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b", "runs": 2}})
    if answer is not None:
        editor._AskUnsavedSwitch = lambda: answer
    return editor


# ---- selection -----------------------------------------------------------------
def test_DropdownListsEveryAccountAndLoadsOnlyTheSelectedOne(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    combo = editor._accountCombo
    assert [combo.itemData(i) for i in range(combo.count())] == ["Account0", "Account1"]
    assert [combo.itemText(i) for i in range(combo.count())] == ["a", "b"]
    assert combo.currentData() == "Account0"
    assert all(name.startswith("Account0.") for name in editor._controls)


def test_SwitchReadsAccountsOnceAndPicksUpExternalEdits(qapp, tmp_path, monkeypatch):
    editor = _TwoAccounts(tmp_path)
    IniApply(editor.file, {("Account1", "runs"): 7})
    reads = []
    read = Path.read_text

    def Read(path, *args, **kwargs):
        if path == Path(editor.file):
            reads.append(path)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", Read)
    _Pick(editor, "Account1")
    assert editor.ValueOf("Account1.runs") == 7
    assert len(reads) == 1


def test_CleanSwitchAsksNothing(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    editor._AskUnsavedSwitch = lambda: (_ for _ in ()).throw(AssertionError("asked"))
    _Pick(editor, "Account1")
    assert editor._controls["Account1.runs"].value() == 2


def test_SwitchSaveWritesThenSwitches(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path, SAVE)
    editor._controls["Account0.runs"].setValue(5)
    _Pick(editor, "Account1")
    assert IniRead(editor.file, "Account0", "runs") == "5"
    assert editor._accountCombo.currentData() == "Account1"
    assert "Account1.runs" in editor._controls
    assert not editor.IsDirty()


def test_SavedNameChangeShowsInTheDropdown(qapp, tmp_path):
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account0", "mail"): "a", ("Account1", "mail"): "b"})
    editor = AccountManagerGUI(f, [Group("", [TextSetting("AccountName", "Name")])])
    editor._AskUnsavedSwitch = lambda: SAVE
    editor._controls["Account0.AccountName"].setText("Main")
    _Pick(editor, "Account1")
    assert editor._accountCombo.itemText(0) == "Main"


def test_ADigitsOnlyFieldIsAPlainTextFieldThatTakesNothingElse(qapp, tmp_path):
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account0", "mail"): "a"})
    editor = AccountManagerGUI(f, [Group("", [TextSetting("uid", "UID", digitsOnly=True)])])
    field = editor._controls["Account0.uid"]
    assert isinstance(field, QLineEdit)
    QTest.keyClicks(field, "-0a1 2.3")
    assert field.text() == "0123"
    editor.Save()
    assert IniRead(f, "Account0", "uid") == "0123"


def test_SwitchDiscardDropsTheEditsThenSwitches(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path, DISCARD)
    editor._controls["Account0.runs"].setValue(5)
    _Pick(editor, "Account1")
    assert IniRead(editor.file, "Account0", "runs", "ABSENT") == "ABSENT"
    assert editor._accountCombo.currentData() == "Account1"
    _Pick(editor, "Account0")
    assert editor._controls["Account0.runs"].value() == 1


def test_SwitchCancelStaysWithTheEdits(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path, CANCEL)
    editor._controls["Account0.runs"].setValue(5)
    _Pick(editor, "Account1")
    assert editor._accountCombo.currentData() == "Account0"
    assert editor._controls["Account0.runs"].value() == 5
    assert editor.IsDirty()
    assert IniRead(editor.file, "Account0", "runs", "ABSENT") == "ABSENT"


def test_RemoveIsDisabledOnlyOnAccount0(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    assert not editor._removeBtn.isEnabled()
    _Pick(editor, "Account1")
    assert editor._removeBtn.isEnabled()


def test_RemoveDeletesTheSelectedAccountAndShowsAccount0(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    _Pick(editor, "Account1")
    editor._ConfirmRemove = lambda section: True
    editor._Remove()
    assert IniRead(editor.file, "Account1", "mail", "GONE") == "GONE"
    assert editor._accountCombo.count() == 1
    assert editor._accountCombo.currentData() == "Account0"


# ---- persistence -----------------------------------------------------------------
def test_ValueMatchingNoOptionSurvivesASave(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a", "area": 9}})
    assert not editor.IsDirty()
    editor._controls["Account0.runs"].setValue(4)
    editor.Save()
    assert IniRead(editor.file, "Account0", "area") == "9"
    assert IniRead(editor.file, "Account0", "runs") == "4"


def test_SaveWritesOnlyTheSelectedAccountsChangedKeys(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    IniApply(editor.file, {("Account1", "runs"): 7})  # changed elsewhere while the window is open
    editor._controls["Account0.runs"].setValue(3)
    editor.Save()
    assert IniRead(editor.file, "Account0", "runs") == "3"
    assert IniRead(editor.file, "Account1", "runs") == "7"
    assert IniRead(editor.file, "Account0", "area", "ABSENT") == "ABSENT"


def test_RebuildKeepsTheUnsavedEditsOfTheShownAccount(qapp, tmp_path):
    editor = _TwoAccounts(tmp_path)
    editor._controls["Account0.runs"].setValue(5)
    IniApply(editor.file, {("Account1", "mail"): "renamed"})  # another writer
    editor._Rebuild()
    assert editor._controls["Account0.runs"].value() == 5
    assert editor._accountCombo.itemText(1) == "renamed"
    assert editor.IsDirty()


def test_AddAccountWithPendingEditsSavesThemFirst(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}})
    editor._controls["Account0.runs"].setValue(6)
    editor._AskUnsavedSwitch = lambda: SAVE
    editor._AddAccount()
    assert IniRead(editor.file, "Account0", "runs") == "6"
    assert editor._accountCombo.currentData() == "Account1"


def test_AddAccountCancelledKeepsTheEditsUnsaved(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}})
    editor._controls["Account0.runs"].setValue(6)
    editor._AskUnsavedSwitch = lambda: CANCEL
    editor._AddAccount()
    assert IniRead(editor.file, "Account0", "runs", "ABSENT") == "ABSENT"
    assert editor.IsDirty()
    assert editor._accountCombo.currentData() == "Account0"


def test_NewAccountReachesTheFileOnlyWhenSaved(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}})
    editor._AddAccount()
    assert editor._accountCombo.currentData() == "Account1"
    assert "Account1.runs" in editor._controls
    assert IniRead(editor.file, "Account1", "mail", "ABSENT") == "ABSENT"
    assert editor.IsDirty()
    editor.Save()
    assert IniRead(editor.file, "Account1", "mail", "ABSENT") == ""
    assert IniRead(editor.file, "Account1", "runs") == "1"


def test_DiscardedNewAccountLeavesNoTrace(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}})
    editor._AddAccount()
    editor._AskUnsavedSwitch = lambda: DISCARD
    _Pick(editor, "Account0")
    combo = editor._accountCombo
    assert [combo.itemData(i) for i in range(combo.count())] == ["Account0"]
    assert IniRead(editor.file, "Account1", "mail", "ABSENT") == "ABSENT"


def test_RemovingAnUnsavedNewAccountTouchesNoFile(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}})
    editor._AddAccount()
    editor._ConfirmRemove = lambda section: True
    editor._Remove()
    assert editor._accountCombo.count() == 1
    assert IniRead(editor.file, "Accounts", "nextId", "ABSENT") == "ABSENT"


def test_CancelClosesWithoutWriting(qapp, tmp_path):
    cancelled = []
    editor = _Manager(tmp_path, {"Account0": {"mail": "a"}}, onCancel=lambda: cancelled.append(True))
    editor._controls["Account0.runs"].setValue(6)
    editor._ConfirmDiscard = lambda: True
    assert editor.OnClose() is False
    assert cancelled == [True]
    assert IniRead(editor.file, "Account0", "runs", "ABSENT") == "ABSENT"


# ---- field rules -----------------------------------------------------------------
def test_DisabledByGreysTheRowPerAccount(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a", "locked": 1}, "Account1": {"mail": "b"}})
    assert not editor._controls["Account0.runs"].isEnabled()
    _Pick(editor, "Account1")
    assert editor._controls["Account1.runs"].isEnabled()


def test_RequiredChoiceGatesSave(qapp, tmp_path):
    editor = _Manager(tmp_path, {"Account0": {"mail": "a", "area": 9}}, required=True)
    assert not editor._saveBtn.isEnabled()
    editor._controls["Account0.area"].setCurrentIndex(1)
    assert editor._saveBtn.isEnabled()
