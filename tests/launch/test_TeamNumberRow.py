"""The launch and macro windows' team row in a game whose teams are numbers."""

import pytest

from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_SECTIONS, FakeConfig
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.launch.Macro import MacroMenu
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead


@pytest.fixture
def config(tmp_path):
    conf = tmp_path / "game.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accounts = tmp_path / "Accounts.ini"
    IniApply(accounts, {("Account0", "DefaultTeam"): 8, ("Account0", "SupportNumber"): 4, ("Account1", "DefaultTeam"): 0,
                        ("Account0", "mail"): "a@b.c", ("Account1", "mail"): "b@b.c"})
    cfg = FakeConfig(confFile=str(conf), accountsFile=str(accounts))
    cfg.stageTeams = None
    cfg.teamNumberKey = "DefaultTeam"
    return cfg


@pytest.fixture(params=["launch", "macro"])
def window(qapp, config, request):
    if request.param == "launch":
        return LaunchGUI(FAKE_OPTIONS, config=config)
    return MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)


def test_ItListsTheNumbersAndTheGamesOwnTeam(window):
    combo = window._defaultTeamCombo
    assert [combo.itemData(i) for i in range(combo.count())] == list(range(13))
    assert (combo.itemText(0), combo.currentText()) == ("Selected in the game", "Team 8")


def test_APickIsSavedToTheActiveAccountOnly(window, config):
    window._defaultTeamCombo.setCurrentIndex(11)
    assert IniRead(config.accountsFile, "Account0", "DefaultTeam", "") == "11"
    assert IniRead(config.accountsFile, "Account0", "SupportNumber", "") == "4"
    assert IniRead(config.accountsFile, "Account1", "DefaultTeam", "") == "0"


def test_ItFollowsTheAccountAndSavedSettings(window, config):
    window._accountCombo.setCurrentIndex(1)
    assert window._defaultTeamCombo.currentData() == 0
    IniApply(config.accountsFile, {("Account1", "DefaultTeam"): 5})
    window._RefreshPresetRow()
    assert window._defaultTeamCombo.currentData() == 5


@pytest.mark.parametrize("saved", ["", "abc", "13"])
def test_AnInvalidTeamIsTheGamesOwnAndBlocksNothing(qapp, config, saved):
    IniApply(config.accountsFile, {("Account0", "DefaultTeam"): saved})
    menu = MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)
    assert menu._defaultTeamCombo.currentData() == 0
    assert not menu._DefaultTeamMissing()


def test_AGameWithoutTeamsHasNoRow(qapp, config):
    config.teamNumberKey = ""
    assert LaunchGUI(FAKE_OPTIONS, config=config)._defaultTeamCombo is None
