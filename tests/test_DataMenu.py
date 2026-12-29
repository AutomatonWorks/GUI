"""The Data menu between Locks and Theme: its items, the actions it sends and the automatic backup settings."""

from __future__ import annotations

import dataclasses
import json
import zipfile

import pytest

from automaton_gui.config import BackupArchive
from automaton_gui.preview.Fakes import FAKE_OPTIONS, FakeConfig
from automaton_gui.runtime import Game
from automaton_gui.screens.data import DataMenu
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.settings.schema.IniFile import IniRead


@pytest.fixture
def sent():
    return []


@pytest.fixture
def config(tmp_path, sent):
    saved = []
    data = dataclasses.replace(
        FakeConfig(confFile=str(tmp_path / "ZZZ.conf")),
        backupsDir=str(tmp_path / "backups"),
        onDataAction=lambda action, path, backupFirst: sent.append((action, path, backupFirst)),
        onSettingsSaved=lambda: saved.append(1),
    )
    data.saved = saved
    return data


@pytest.fixture
def window(qapp, config):
    win = LaunchGUI(FAKE_OPTIONS, config=config)
    yield win
    win.close()


def _DataMenu(window):
    for menu in window._menus:
        if menu.title().replace("&", "") == "Data":
            menu.aboutToShow.emit()
            return menu
    raise KeyError("Data")


def _Trigger(window, text):
    for action in _DataMenu(window).actions():
        if action.text() == text:
            action.trigger()
            return
    raise KeyError(text)


def test_DataMenuSitsBetweenLocksAndTheme(window):
    titles = [a.text().replace("&", "") for a in window.menuBar().actions()]
    assert titles == ["Configuration", "Locks", "Data", "Theme", "Help"]


def test_NoBackupsFolderMeansNoDataMenu(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        assert "Data" not in [a.text().replace("&", "") for a in win.menuBar().actions()]
    finally:
        win.close()


def test_DataMenuItems(window):
    items = [a.text() for a in _DataMenu(window).actions() if not a.isSeparator()]
    assert items == ["Create backup", "Restore backup...", "Open backups folder", "Automatic backups..."]


def test_CreateBackupIsSentToTheApp(window, sent):
    _Trigger(window, "Create backup")
    assert sent == [("create", "", False)]


@pytest.mark.parametrize(("answer", "backupFirst"), [
    (DataMenu.BACKUP_AND_RESTORE, True),
    (DataMenu.RESTORE_ONLY, False),
])
def test_RestoreSendsThePickedZipAndTheAnswer(window, sent, monkeypatch, answer, backupFirst):
    monkeypatch.setattr(DataMenu, "PickBackup", lambda win, data: "C:/b.zip")
    monkeypatch.setattr(DataMenu, "AskBackupFirst", lambda win, strings, path: answer)
    _Trigger(window, "Restore backup...")
    assert sent == [("restore", "C:/b.zip", backupFirst)]


def test_CancelledPickOrQuestionSendsNothing(window, sent, monkeypatch):
    monkeypatch.setattr(DataMenu, "PickBackup", lambda win, data: "")
    _Trigger(window, "Restore backup...")
    monkeypatch.setattr(DataMenu, "PickBackup", lambda win, data: "C:/b.zip")
    monkeypatch.setattr(DataMenu, "AskBackupFirst", lambda win, strings, path: "")
    _Trigger(window, "Restore backup...")
    assert sent == []


def _Zip(path, origin, accounts=None, app=None):
    files = {} if (accounts is None) else {"accounts": "Accounts.ini"}
    manifest = {"version": BackupArchive.MANIFEST_VERSION, "schema": BackupArchive.MANIFEST_SCHEMA,
                "app": app or Game.APP_NAME, "created": "2026-12-25T17:16:52", "origin": origin, "files": files}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(BackupArchive.MANIFEST, json.dumps(manifest))
        if accounts is not None:
            archive.writestr("Accounts.ini", accounts)
    return str(path)


@pytest.mark.parametrize(("origin", "shown"), [("auto", "Automatic"), ("manual", "Manual")])
def test_RestoreQuestionDescribesThePickedBackup(tmp_path, origin, shown):
    # an account without a mail key is not listed anywhere in the app, so it does not count
    accounts = "[Account0]\nmail=a@b.c\n[Account1]\nmail=\n[Account8]\nAccountName=x\n[Accounts]\nnextId=9\n"
    text = DataMenu.RestoreQuestion({}, _Zip(tmp_path / "b.zip", origin, accounts))
    assert "2026-12-25 17:16" in text
    assert f"<b>{shown}</b>" in text
    assert "Accounts</td><td><b>2</b>" in text
    assert text.endswith("restarts the automaton.<br><br>Back up the current settings first?</p>")


def test_RestoreQuestionOfABackupWithoutAccountsHasNoCount(tmp_path):
    text = DataMenu.RestoreQuestion({}, _Zip(tmp_path / "b.zip", "manual"))
    assert "Manual" in text
    assert "Accounts" not in text


def test_RestoreQuestionOfAnUnusableZipIsOnlyTheQuestion(tmp_path):
    other = _Zip(tmp_path / "other.zip", "manual", app="Other-Automaton")
    for path in (other, str(tmp_path / "missing.zip")):
        assert DataMenu.RestoreQuestion({}, path).startswith("Restoring replaces")


def test_AutomaticBackupSettingsSaveToTheConf(qapp, config):
    editor = DataMenu.BackupSettingsEditor(config)
    assert editor._controls["Backups.backup_auto"].isChecked()
    assert editor._controls["Backups.backup_interval_hours"].value() == 24
    assert editor._controls["Backups.backup_keep"].value() == 7
    editor._controls["Backups.backup_interval_hours"].setValue(12)
    editor.Save()
    assert IniRead(config.confFile, "Backups", "backup_interval_hours") == "12"
    assert config.saved == [1]


def _ZipOf(path, **changes):
    manifest = {"version": BackupArchive.MANIFEST_VERSION, "schema": BackupArchive.MANIFEST_SCHEMA,
                "app": Game.APP_NAME, "files": {}, **changes}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(BackupArchive.MANIFEST, json.dumps(manifest))
    return str(path)


@pytest.mark.parametrize("details", [{}, {"created": 5, "origin": ["auto"]}, {"created": "yesterday", "origin": None}])
def test_ABackupThatDoesNotSayWhenItWasMadeCanStillBeRestored(tmp_path, details):
    path = _ZipOf(tmp_path / "old.zip", **details)
    BackupArchive.Validate(path, Game.APP_NAME, Game.INI_FILES)
    assert "Back up the current settings first?" in DataMenu.RestoreQuestion({}, path)


@pytest.mark.parametrize("broken", [{"version": "1"}, {"version": None}, {"files": []}, {"files": {"conf": ["x"]}},
                                    {"files": {"conf": 3}}])
def test_AManifestWithTheWrongTypesIsNotABackup(tmp_path, broken):
    with pytest.raises(BackupArchive.BackupError) as problem:
        BackupArchive.Validate(_ZipOf(tmp_path / "bad.zip", **broken), Game.APP_NAME, Game.INI_FILES)
    assert problem.value.textId == "data.restore.not_a_backup"
