import json
from pathlib import Path

import pytest
from PySide6.QtWidgets import QFileDialog, QMessageBox

from automaton_gui.config.Inischema import Key
from automaton_gui.runtime import Game
from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead


@pytest.fixture
def transfer(qapp, tmp_path, monkeypatch):
    account = next(group for group in Game.ACCOUNTS.sections if group.name == "Account")
    monkeypatch.setattr(account, "items", [*account.items, Key("DefaultTeam", 0), Key("StageTeams", "")])
    source = tmp_path / "Accounts.ini"
    target = tmp_path / "Import1.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(target), ""))
    IniApply(source, {
        ("Account0", "AccountName"): "PrivateName", ("Account0", "MAIL"): "private@example.org",
        ("Account0", "UID"): "123456789", ("Account0", "menu_key"): "z",
        ("Account0", "PresetStage"): 42, ("Account0", "unknown"): "private",
        ("Account0", "DefaultTeam"): 1, ("Account0", "StageTeams"): "2-4:1",
        ("Account1", "mail"): "", ("Account1", "AccountName"): "Import1",
    })
    editor = AccountManagerEditor(source)
    editor._controls["Account0.passwd"].setText("privatePassword")
    editor._controls["Account0.column"].setValue(5)
    return editor, target


def test_ExportAndImportOnlyPortableSettings(transfer):
    editor, target = transfer
    editor._exportBtn.click()
    content = target.read_text(encoding="utf-8")
    for private in ("mail", "uid", "123456789", "passwd", "private", "Account0"):
        assert private.casefold() not in content.casefold()
    assert "Import2" in content
    assert editor.IsDirty()
    editor._AskUnsavedSwitch = lambda: QMessageBox.StandardButton.Discard
    for number in (2, 3):
        editor._importBtn.click()
        section = f"Account{number}"
        assert editor._accountCombo.currentData() == section
        assert editor._accountCombo.currentText() == f"Import{number}"
        assert IniRead(editor.file, section, "mail", "missing") == ""
        assert IniRead(editor.file, section, "menu_key") == "z"
        assert IniRead(editor.file, section, "PresetStage") == "42"
        assert IniRead(editor.file, section, "DefaultTeam") == "1"
        assert IniRead(editor.file, section, "StageTeams") == "2-4:1"
        assert editor.ValueOf(f"{section}.column") == 5
    assert IniRead(editor.file, "Account0", "AccountName") == "PrivateName"


@pytest.mark.parametrize("bad", [{"game": "Other"}, {"version": 999}, {"settings": {"passwd": "unsafe"}},
                                 {"settings": {"column": "1\nmail=bad"}}, {"settings": {"PresetStage": "bad"}}])
def test_InvalidImportLeavesAccountAndEditsAlone(transfer, monkeypatch, bad):
    editor, target = transfer
    before = Path(editor.file).read_bytes()
    data = {"game": Game.APP_NAME, "version": 1, "settings": {"column": "2"}, **bad}
    target.write_text(json.dumps(data), encoding="utf-8")
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))
    editor._importBtn.click()
    assert warnings and editor.IsDirty()
    assert Path(editor.file).read_bytes() == before


def test_NewAccountSkipsAbandonedSectionAndDoesNotCopySettings(transfer):
    editor, _ = transfer
    IniApply(editor.file, {("Account2", "PresetStage"): 9, ("Account2", "DefaultTeam"): 2})
    editor._AskUnsavedSwitch = lambda: QMessageBox.StandardButton.Discard
    editor._addBtn.click()
    assert editor._accountCombo.currentData() == "Account3"
    assert editor.Commit()
    for key in ("DefaultTeam", "StageTeams", "menu_key", "PresetStage", "AccountName", "mail", "passwd"):
        assert not IniRead(editor.file, "Account3", key)
