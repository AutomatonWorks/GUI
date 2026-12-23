from automaton_gui.framework.Portrait import Portraits
from automaton_gui.runtime.Payloads import ConfigFromPayload
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.stages.StageAmountPanel import TEAM_PORTRAIT_PX
from automaton_gui.screens.stages.StageModel import Stage, StageDefaults, StageType
from automaton_gui.screens.stages.StageSelect import StageSelectGUI
from automaton_gui.screens.stages.StageTeam import (
    DecodeStageTeams,
    EncodeStageTeams,
    ParseStageTeams,
    StageTeamsConfig,
    TeamChoice,
    TeamChoiceFor,
    TeamOption,
)

TYPES = [StageType(1, "Area Patrol"), StageType(2, "Basic Material")]
STAGES = {1: [Stage(1, "a"), Stage(2, "b")], 2: [Stage(1, "c")]}
MIYABI = TeamOption(1, "Yuzuha, Astra and Miyabi", slotKey="MiyabiTeam")
YSG = TeamOption(3, "Sunna, Zhao and Ye Shunguang", slotKey="YsgTeam2")
REMIELLE = TeamOption(4, "Remielle, Phoenix and Velina", slotKey="RemielleTeam")
CONFIG = StageTeamsConfig("StageTeams", 3, (MIYABI, YSG, REMIELLE))


def _Accounts(tmp_path, body: str):
    path = tmp_path / "Accounts.ini"
    path.write_text("[Account0]\n" + body, encoding="utf-8")
    return path


def _Window(choice, stage=1, **kwargs):
    return StageSelectGUI(TYPES, STAGES, StageDefaults(1, stage, 0), teamChoice=choice, **kwargs)


def test_StageTeamsRoundTrip():
    saved = {(1, 2): 4, (2, 1): 3}
    assert DecodeStageTeams(EncodeStageTeams(saved)) == saved
    assert DecodeStageTeams("1-2:4, junk, 3-x:1,") == {(1, 2): 4}


def test_UnrememberedStageUsesTheLauncherTeam():
    choice = TeamChoice([MIYABI, YSG, REMIELLE], 3, {(1, 2): 4})
    assert choice.TeamFor(1, 2) == 4
    assert choice.TeamFor(1, 1) == 3


def test_DisabledTeamsFallBack():
    choice = TeamChoice([MIYABI, REMIELLE], 3, {(1, 2): 3})
    # the remembered team and the launcher team are both gone: the first enabled one
    assert choice.TeamFor(1, 2) == 1


def test_DevOnlyTeamFollowsDevModeLive(tmp_path):
    conf = tmp_path / "game.conf"
    testTeam = TeamOption(98, "Corin, Nekomata and Piper", slotKey="TestTeam", devOnly=True)
    config = StageTeamsConfig("StageTeams", 3, (MIYABI, testTeam), confFile=str(conf))
    conf.write_text("[Dev]\nDev=0\n", encoding="utf-8")
    assert config.teams == (MIYABI,)
    conf.write_text("[Dev]\nDev=1\n", encoding="utf-8")
    assert config.teams == (MIYABI, testTeam)


def test_OnlyTeamsWithASlotAreOffered(tmp_path):
    accounts = _Accounts(tmp_path, "MiyabiTeam=0\nYsgTeam2=5\nRemielleTeam=16\n")
    choice = TeamChoiceFor(CONFIG, accounts, "Account0")
    assert [team.id for team in choice.teams] == [3, 4]


def test_NoEnabledTeamHidesTheBlock(qapp, tmp_path):
    accounts = _Accounts(tmp_path, "MiyabiTeam=0\n")
    assert TeamChoiceFor(CONFIG, accounts, "Account0") is None
    window = _Window(None)
    assert window._teamPicker is None


def test_EachStageShowsItsOwnTeam(qapp):
    window = _Window(TeamChoice([MIYABI, YSG, REMIELLE], 3, {(1, 2): 4}))
    assert window._teamPicker.TeamId() == 3
    window._SelectStageById(2)
    assert window._teamPicker.TeamId() == 4
    window._SelectStageById(1)
    assert window._teamPicker.TeamId() == 3


def test_ConfirmRemembersTheTeamForThatStage(qapp, tmp_path):
    accounts = _Accounts(tmp_path, "YsgTeam2=5\nRemielleTeam=16\nStageTeams=2-1:3\n")
    window = _Window(TeamChoiceFor(CONFIG, accounts, "Account0"), stage=2)
    window._teamPicker.SetTeam(4)
    window._Confirm()
    assert DecodeStageTeams(IniRead(accounts, "Account0", "StageTeams")) == {(1, 2): 4, (2, 1): 3}


def test_NoStageShowsTheLogoInsteadOfPortraits(qapp, tmp_path):
    logo = tmp_path / "logo2.svg"
    logo.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 10">'
                    '<rect width="30" height="10" fill="#ffffff"/></svg>', encoding="utf-8")
    portrait = tmp_path / "a.png"
    from PySide6.QtGui import QPixmap
    pixmap = QPixmap(8, 8)
    pixmap.fill()
    pixmap.save(str(portrait))
    team = TeamOption(4, "Remielle, Phoenix and Velina", (str(portrait),) * 3)
    window = _Window(TeamChoice([team], 4, placeholder=str(logo)), stage=0)

    def Art():
        return window._teamPicker._art.pixmap().toImage()

    portraits = Portraits(team.images, TEAM_PORTRAIT_PX).toImage()

    window.show()
    assert not Art().isNull()
    assert Art() != portraits
    assert window._teamPicker.combo.currentText() == ""
    window._SelectStageById(1)
    assert Art() == portraits
    assert window._teamPicker.TeamId() == 4


def test_PresetPickerShowsTheTeamToo(qapp):
    window = _Window(TeamChoice([MIYABI, REMIELLE], 4), preset=True, pickOnly=True)
    assert window._teamPicker.TeamId() == 4
    assert window._amount.isHidden()


def test_ConfigBlockCarriesTheTeams():
    raw = {"key": "StageTeams", "default": 3, "teams": [
        {"id": 4, "label": "Remielle, Phoenix and Velina", "slot_key": "RemielleTeam",
         "agents": [{"name": "Remielle", "image": "r.png"}, {"name": "Phoenix", "image": "p.png"}]},
    ]}
    assert ParseStageTeams(raw) == StageTeamsConfig(
        "StageTeams", 3, (TeamOption(4, "Remielle, Phoenix and Velina", ("r.png", "p.png"), "RemielleTeam"),))
    config = ConfigFromPayload({"config": {"conf_file": "c", "sav_file": "s", "stage_teams": raw}}, lambda m: None)
    assert config.stageTeams.defaultTeam == 3
