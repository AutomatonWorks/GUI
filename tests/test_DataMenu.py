"""The Data menu between Locks and Theme: its items, the actions it sends and the automatic backup settings."""

from __future__ import annotations

import dataclasses

import pytest

from automaton_gui.preview.Fakes import FAKE_OPTIONS, FakeConfig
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
    monkeypatch.setattr(DataMenu, "AskBackupFirst", lambda win, strings: answer)
    _Trigger(window, "Restore backup...")
    assert sent == [("restore", "C:/b.zip", backupFirst)]


def test_CancelledPickOrQuestionSendsNothing(window, sent, monkeypatch):
    monkeypatch.setattr(DataMenu, "PickBackup", lambda win, data: "")
    _Trigger(window, "Restore backup...")
    monkeypatch.setattr(DataMenu, "PickBackup", lambda win, data: "C:/b.zip")
    monkeypatch.setattr(DataMenu, "AskBackupFirst", lambda win, strings: "")
    _Trigger(window, "Restore backup...")
    assert sent == []


def test_AutomaticBackupSettingsSaveToTheConf(qapp, config):
    editor = DataMenu.BackupSettingsEditor(config)
    assert editor._controls["Backups.backup_auto"].isChecked()
    assert editor._controls["Backups.backup_interval_hours"].value() == 24
    assert editor._controls["Backups.backup_keep"].value() == 7
    editor._controls["Backups.backup_interval_hours"].setValue(12)
    editor.Save()
    assert IniRead(config.confFile, "Backups", "backup_interval_hours") == "12"
    assert config.saved == [1]
