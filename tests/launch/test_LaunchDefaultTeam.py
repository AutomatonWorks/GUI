from __future__ import annotations

from automaton_gui.preview.Fakes import FAKE_OPTIONS, FakeConfig
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.settings.schema.IniFile import IniApply
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption

TEAMS = (
    TeamOption(1, "Alpha", enabledKey="HasAlpha"),
    TeamOption(2, "Beta", enabledKey="HasBeta"),
)


def _Config(tmp_path, **account):
    conf = tmp_path / "z.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accountsFile = tmp_path / "Accounts.ini"
    IniApply(accountsFile, {("Account0", "mail"): "a@b.c", **{("Account0", k): v for k, v in account.items()}})
    cfg = FakeConfig(confFile=str(conf), accountsFile=str(accountsFile))
    cfg.stageTeams = StageTeamsConfig(allTeams=TEAMS, defaultKey="DefaultTeam")
    return cfg


def _Labels(window) -> list[str]:
    combo = window._teamCombo
    return [combo.itemText(i) for i in range(combo.count())]


def test_LauncherListsTheAccountTeamsAndReportsTheDefault(qapp, tmp_path):
    reported = []
    cfg = _Config(tmp_path, HasAlpha=1, HasBeta=0, DefaultTeam=1)
    window = LaunchGUI(FAKE_OPTIONS, config=cfg, onTeamChange=reported.append)
    assert _Labels(window) == ["Alpha"]
    assert reported == [1]


def test_LauncherTeamListFollowsATeamSettingsSave(qapp, tmp_path):
    reported = []
    cfg = _Config(tmp_path, HasAlpha=1, HasBeta=0, DefaultTeam=1)
    window = LaunchGUI(FAKE_OPTIONS, config=cfg, onTeamChange=reported.append)
    IniApply(cfg.accountsFile, {("Account0", "HasBeta"): 1, ("Account0", "DefaultTeam"): 2})
    window._RefreshPresetRow()
    assert _Labels(window) == ["Alpha", "Beta"]
    assert window._teamCombo.currentData() == 2
    assert reported[-1] == 2
