from __future__ import annotations

import json
import os
import zipfile

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTabWidget
from ShownWindow import Shown

from automaton_gui.config import BackupArchive, Inischema
from automaton_gui.framework.input.HotkeyField import HotkeyEdit
from automaton_gui.preview.Fakes import FakeConfig
from automaton_gui.runtime import Game as game_conf
from automaton_gui.screens.accounts.AccountsFile import ExistingAccounts
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption
from automaton_gui.screens.wizard import SetupWizard as SetupWizardModule
from automaton_gui.screens.wizard.EditorSteps import AccountsStep, KeysStep, TeamsStep
from automaton_gui.screens.wizard.GameStep import GameStep
from automaton_gui.screens.wizard.SetupWizard import CANCELLED, FINISHED, OpenSetupWizard
from automaton_gui.screens.wizard.Staging import Staging
from automaton_gui.screens.wizard.SummaryStep import SummaryStep
from automaton_gui.screens.wizard.WelcomeStep import WelcomeStep
from automaton_gui.system import HoYoPlay

TEAMS = (TeamOption(1, "Sunna team", (), "SlotA", "HaveA", "MindSunna", "Sunna"),)
TEAM_CONFIG = StageTeamsConfig(key="StageTeams", allTeams=TEAMS, defaultKey="DefaultTeam")


@pytest.fixture
def files(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    return {"conf": str(real / "App.conf"), "accounts": str(real / "Accounts.ini")}


@pytest.fixture
def wizard(qapp, files, monkeypatch):
    replies = []
    config = FakeConfig(confFile=files["conf"], accountsFile=files["accounts"])
    config.stageTeams = TEAM_CONFIG
    config.strings = {}
    monkeypatch.setattr(SetupWizardModule.SetupWizard, "ShowCentered", lambda self, *a: None)
    window = OpenSetupWizard(lambda kind, data: replies.append((kind, data)),
                             {"accounts_file": files["accounts"], "mods_id": "ZZMI"}, config)
    window.replies = replies
    yield window
    window._done = True
    window.close()
    window.ctx.staging.Discard()


def _Step(window):
    return window._steps[window._current]


def _GameExe(tmp_path) -> str:
    exe = tmp_path / game_conf.GAME_EXE_NAMES[0]
    exe.write_bytes(b"")
    return str(exe)


def _ToAccounts(window, tmp_path) -> None:
    window.Next()
    _Step(window)._game.SetText(_GameExe(tmp_path))
    window.Next()
    window.Next()
    assert isinstance(_Step(window), AccountsStep)


# ---- staging ---------------------------------------------------------------------
def test_StagingCreatesMissingFilesAndLeavesTheRealOnesAlone(files):
    staging = Staging(files, game_conf.APP_NAME, game_conf.INI_FILES)
    try:
        assert os.path.isfile(staging.conf) and os.path.isfile(staging.accounts)
        assert not os.path.exists(files["conf"])
        assert IniRead(staging.conf, "General", "setup_done") == "0"
    finally:
        staging.Discard()
    assert not os.path.exists(staging.folder)


def _Backup(tmp_path, app=game_conf.APP_NAME, conf: dict | None = None) -> str:
    source = tmp_path / "source.conf"
    Inischema.Update(game_conf.INI_FILES["conf"], source, app)
    IniApply(source, conf or {})
    path = tmp_path / "backup.zip"
    manifest = {"version": 1, "schema": BackupArchive.MANIFEST_SCHEMA, "app": app, "files": {"conf": "x.conf"}}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(BackupArchive.MANIFEST, json.dumps(manifest))
        archive.writestr("x.conf", source.read_bytes())
    return str(path)


def test_ImportLoadsTheBackupIntoTheCopiesOnly(files, tmp_path):
    staging = Staging(files, game_conf.APP_NAME, game_conf.INI_FILES)
    try:
        path = _Backup(tmp_path, conf={("General", "game_exe"): "C:/Games/game.exe"})
        staging.Import(path)
        assert IniRead(staging.conf, "General", "game_exe") == "C:/Games/game.exe"
        assert staging.backup == path
        assert not os.path.exists(files["conf"])
    finally:
        staging.Discard()


def test_ImportRefusesAnotherAppsBackup(files, tmp_path):
    staging = Staging(files, game_conf.APP_NAME, game_conf.INI_FILES)
    try:
        with pytest.raises(BackupArchive.BackupError) as problem:
            staging.Import(_Backup(tmp_path, app="HSR-Automaton"))
        assert problem.value.textId == "data.restore.other_app"
        assert staging.backup == ""
    finally:
        staging.Discard()


# ---- navigation ------------------------------------------------------------------
def test_NextNeedsTheGamePath(wizard, tmp_path):
    wizard.Next()
    assert not wizard._nextBtn.isEnabled()
    _Step(wizard)._game.SetText(str(tmp_path / "missing.exe"))
    assert wizard._nextBtn.isEnabled()
    wizard.Next()
    assert isinstance(_Step(wizard), GameStep)
    _Step(wizard)._game.SetText(_GameExe(tmp_path))
    wizard.Next()
    assert isinstance(_Step(wizard), KeysStep)
    assert IniRead(wizard.ctx.staging.conf, "General", "game_exe") == _GameExe(tmp_path)


@pytest.mark.parametrize("path", ["", "C:/missing.exe"])
def test_BackLeavesTheGameStepWithoutAValidPath(wizard, path):
    wizard.Next()
    _Step(wizard)._game.SetText(path)
    wizard.Back()
    assert isinstance(_Step(wizard), WelcomeStep)
    wizard.Next()
    assert _Step(wizard)._game.Text() == path


def test_TheGamePathStartsAsTheInstalledGame(wizard, tmp_path, monkeypatch):
    monkeypatch.setattr(HoYoPlay, "InstalledExe", lambda *_: _GameExe(tmp_path))
    wizard.Next()
    assert _Step(wizard)._game.Text() == _GameExe(tmp_path)
    assert wizard._nextBtn.isEnabled()


def test_ASavedGamePathIsNotReplacedByTheInstalledGame(wizard, tmp_path, monkeypatch):
    monkeypatch.setattr(HoYoPlay, "InstalledExe", lambda *_: _GameExe(tmp_path))
    IniApply(wizard.ctx.staging.conf, {("General", "game_exe"): "C:/Other/FakeGame.exe"})
    wizard.Next()
    assert _Step(wizard)._game.Text() == "C:/Other/FakeGame.exe"


def test_ChangingTabsSelectsNoKeyField(qapp, wizard):
    Shown(qapp, wizard)
    wizard.GoTo(KeysStep)
    qapp.processEvents()
    left = Qt.MouseButton.LeftButton
    first = next(edit for edit in wizard.findChildren(HotkeyEdit) if edit.isVisible())
    QTest.mouseClick(first, left, pos=QPoint(20, 10))
    assert first.listening
    bar = wizard.findChild(QTabWidget).tabBar()
    QTest.mouseClick(bar, left, pos=bar.tabRect(1).center())
    assert bar.currentIndex() == 1
    assert QApplication.focusWidget() is bar
    assert not any(edit.listening for edit in wizard.findChildren(HotkeyEdit))


def test_AnAccountWithoutMailOrPasswordIsSaved(wizard, tmp_path):
    _ToAccounts(wizard, tmp_path)
    wizard.Next()
    assert isinstance(_Step(wizard), TeamsStep)
    assert ExistingAccounts(wizard.ctx.staging.accounts) == ["Account0"]


def test_FinishHandsBackTheStagedFiles(wizard, tmp_path, files):
    _ToAccounts(wizard, tmp_path)
    _Step(wizard)._editor._controls["Account0.mail"].setText("a@b.c")
    wizard.Next()
    wizard.Next()
    assert isinstance(_Step(wizard), SummaryStep)
    wizard.Next()
    (kind, data), = wizard.replies
    assert kind == FINISHED
    assert IniRead(data["accounts"], "Account0", "mail") == "a@b.c"
    assert data["backup"] == ""
    assert not os.path.exists(files["accounts"])


def test_GameStepSavesTheLaunchOptions(wizard, tmp_path):
    wizard.Next()
    step = _Step(wizard)
    step._game.SetText(_GameExe(tmp_path))
    step._launch._controls["General.launch_borderless"].setChecked(True)
    wizard.Next()
    assert isinstance(_Step(wizard), KeysStep)
    assert IniRead(wizard.ctx.staging.conf, "General", "launch_borderless") == "1"
    assert IniRead(wizard.ctx.staging.conf, "General", "game_exe") == _GameExe(tmp_path)


def test_AnotherExeIsRefused(wizard, tmp_path):
    wizard.Next()
    other = tmp_path / "launcher.exe"
    other.write_bytes(b"")
    _Step(wizard)._game.SetText(str(other))
    wizard.Next()
    assert isinstance(_Step(wizard), GameStep)
    assert game_conf.GAME_EXE_NAMES[0] in _Step(wizard)._game.error.text()


def test_GeneralSettingsRefuseAnotherExe(qapp, tmp_path):
    from automaton_gui.screens.settings.schema.ConfCommon import GeneralEditor

    editor = GeneralEditor(tmp_path / "App.conf")
    editor._controls["General.game_exe"].setText(str(tmp_path / "launcher.exe"))
    assert not editor.Save()
    assert game_conf.GAME_EXE_NAMES[0] in editor._errors["General.game_exe"].text()
    editor._controls["General.game_exe"].setText(_GameExe(tmp_path))
    assert editor.Save()


def test_SummaryChangeGoesBackToTheStep(wizard, tmp_path):
    _ToAccounts(wizard, tmp_path)
    wizard.GoTo(GameStep)
    assert isinstance(_Step(wizard), GameStep)


def test_ClosingRepliesCancelledAndDropsTheCopies(wizard):
    wizard._ConfirmQuit = lambda: True
    folder = wizard.ctx.staging.folder
    wizard.close()
    assert wizard.replies == [(CANCELLED, {})]
    assert not os.path.exists(folder)


def test_ClosingDeclinedKeepsTheWizard(wizard):
    wizard._ConfirmQuit = lambda: False
    assert wizard.OnClose() is True
    assert wizard.replies == []


# ---- conf migration --------------------------------------------------------------
@pytest.mark.parametrize(("existing", "setupDone"), [
    ("[_meta]\nversion=7\n[General]\ngame_exe=C:/game.exe\n", "1"),
    (None, "0"),
], ids=["existing-conf-counts-as-set-up", "new-conf-is-not-set-up"])
def test_OnlyAConfThatAlreadyExistedCountsAsSetUp(tmp_path, existing, setupDone):
    conf = tmp_path / "app.conf"
    if existing is not None:
        conf.write_text(existing, encoding="utf-8")
    Inischema.Update(game_conf.INI_FILES["conf"], conf, game_conf.APP_NAME)
    assert IniRead(conf, "General", "setup_done") == setupDone
