"""The stage picker's team and support fields: the active account's settings, written on Start."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QLabel

from automaton_gui.screens.accounts.AccountManager import AccountManagerGUI
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import BoolSetting, ChoiceSetting, Group, NumberSetting
from automaton_gui.screens.stages.FightOptions import SUPPORT_NONE, SUPPORT_NUMBER, SUPPORT_REPLACE
from automaton_gui.screens.stages.StageModel import Stage, StageDefaults, StageType
from automaton_gui.screens.stages.StageSelect import StageLayoutKey, StageSelectGUI

TYPES = [StageType(1, "Calyx"), StageType(2, "Ornament")]
STAGES = {1: [Stage(1, "a"), Stage(2, "b")], 2: [Stage(1, "c")]}
KEYS = {"team_key": "DefaultTeam", "support_key": "SupportCharacter", "number_key": "SupportNumber"}


@pytest.fixture
def config(tmp_path, monkeypatch):
    # the menus need the whole config block
    monkeypatch.setattr(StageSelectGUI, "Menu", lambda self: None)
    conf = tmp_path / "game.conf"
    conf.write_text("[General]\nactiveAccount=1\n", encoding="utf-8")
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text("[Account0]\nDefaultTeam=2\n[Account1]\nDefaultTeam=8\nSupportCharacter=2\nSupportNumber=4\n", encoding="utf-8")
    return SimpleNamespace(strings={}, stageTeams=None, fightOptions=KEYS, accountsFile=str(accounts), confFile=str(conf))


def _Window(config, **options):
    return StageSelectGUI(TYPES, STAGES, StageDefaults(1, 1, 60), config=config, **options)


def _Saved(config, section="Account1"):
    return [IniRead(config.accountsFile, section, key, "") for key in KEYS.values()]


def test_ItOpensOnTheActiveAccount(qapp, config):
    row = _Window(config)._fightOptionsRow
    assert row.Values() == (8, SUPPORT_NUMBER, 4)


def test_StartSavesThemToThatAccount(qapp, config):
    window = _Window(config)
    window._fightOptionsRow.Show(11, SUPPORT_REPLACE, 9)
    window._Confirm()
    assert _Saved(config) == ["11", "1", "9"]
    assert _Saved(config, "Account0")[0] == "2"


def test_ClosingSavesNothing(qapp, config):
    window = _Window(config)
    window._fightOptionsRow.Show(11, SUPPORT_NONE, 1)
    window.close()
    assert _Saved(config) == ["8", "2", "4"]


def test_TheNumberOnlyShowsWithNumber(qapp, config):
    row = _Window(config)._fightOptionsRow
    assert not row.number.isHidden()
    for support in (SUPPORT_NONE, SUPPORT_REPLACE):
        row.Show(8, support, 4)
        assert row.number.isHidden()


def test_AMissingNumberBlocksStart(qapp, config):
    window = _Window(config)
    row = window._fightOptionsRow
    for text in ("", "0"):
        row.number.setText(text)
        assert not window._start.isEnabled()
        window._Confirm()
        assert _Saved(config) == ["8", "2", "4"]
    row.support.setCurrentIndex(0)
    assert window._start.isEnabled()


def test_AnEmptyTeamKeepsTheGamesOwn(qapp, config):
    row = _Window(config)._fightOptionsRow
    row.team.setText("")
    assert row.Values()[0] == 0


@pytest.mark.parametrize(("fieldName", "text", "isAllowed"), [
    ("team", "12", True), ("team", "13", False), ("number", "9", True), ("number", "10", False)])
def test_TheRanges(qapp, config, fieldName, text, isAllowed):
    edit = getattr(_Window(config)._fightOptionsRow, fieldName)
    edit.setText(text)
    assert edit.hasAcceptableInput() == isAllowed


@pytest.fixture
def ownTeam(config):
    config.fightOptions = {**KEYS, "type_team": {"type": 2, "key": "OrnamentTeam"}}
    return config


@pytest.mark.parametrize(("typeID", "isOwn"), [(1, False), (2, True)])
def test_ATypeWithItsOwnTeamShowsThatInstead(qapp, ownTeam, typeID, isOwn):
    row = StageSelectGUI(TYPES, STAGES, StageDefaults(typeID, 1, 60), config=ownTeam)._fightOptionsRow
    assert row.typeTeam.isHidden() != isOwn
    assert row.team.isHidden() == isOwn


def test_BothTeamsAreSavedApart(qapp, ownTeam):
    window = _Window(ownTeam)
    row = window._fightOptionsRow
    assert row.TypeTeam() == 1
    row.typeTeam.setText("7")
    window._Confirm()
    assert IniRead(ownTeam.accountsFile, "Account1", "OrnamentTeam", "") == "7"
    assert _Saved(ownTeam) == ["8", "2", "4"]
    assert _Window(ownTeam)._fightOptionsRow.TypeTeam() == 7


def test_WithoutAnOwnTeamNothingMoreIsWritten(qapp, config):
    window = _Window(config)
    assert window._fightOptionsRow.typeTeam.isHidden()
    window._Confirm()
    assert "Ornament" not in Path(config.accountsFile).read_text(encoding="utf-8")


def test_GamesWithoutThemAndPresetPickersHaveNone(qapp, config):
    assert _Window(config, preset=True)._fightOptionsRow is None
    withOptions = StageLayoutKey(TYPES, None, False, False, None, config)
    config.fightOptions = None
    assert _Window(config)._fightOptionsRow is None
    assert StageLayoutKey(TYPES, None, False, False, None, config) != withOptions


def test_ARowShowsItsFixedTextWhileTheDropdownHoldsTheValue(qapp, tmp_path):
    place = ChoiceSetting("Place", "Place", [[0, "Here"], [3, "There"]], default=0)
    screen = ChoiceSetting("Screen", "Screen", [[0, "Bag"], [1, "Map"]], default=0, fixedWhen=("Place", 3, "Fixed"))
    window = AccountManagerGUI(tmp_path / "Accounts.ini", [Group("Run", [place, screen])])
    label, field = window._rowWidgets["Account0.Screen"]
    assert label.isEnabled() and field.isEnabled() and (field.ShownText() == "Bag")
    window._controls["Account0.Place"].setCurrentIndex(1)
    assert not (label.isEnabled() or field.isEnabled() or label.isHidden() or field.isHidden())
    assert (field.ShownText() == "Fixed") and (field.currentData() == 0)
    window._controls["Account0.Place"].setCurrentIndex(0)
    assert label.isEnabled() and field.isEnabled() and (field.ShownText() == "Bag")
    window._baseline = window._Snapshot()
    window.close()


def test_AnOptionTiedToAnotherDropdownIsOfferedOnlyOnItsValue(qapp, tmp_path):
    place = ChoiceSetting("Place", "Place", [[0, "Here"], [1, "There"]], default=0)
    screen = ChoiceSetting("Screen", "Screen", [[0, "Bag"], [2, "Arena"]], default=0, choiceWhen=(2, "Place", 1))
    window = AccountManagerGUI(tmp_path / "Accounts.ini", [Group("Run", [place, screen])])
    placeField, screenField = window._controls["Account0.Place"], window._controls["Account0.Screen"]
    assert screenField.view().isRowHidden(1)
    placeField.setCurrentIndex(1)
    assert not screenField.view().isRowHidden(1)
    screenField.setCurrentIndex(1)
    placeField.setCurrentIndex(0)
    assert screenField.currentData() == 0
    window._baseline = window._Snapshot()
    window.close()


def test_TheAccountFormShowsTheStatusOfASwitch(qapp, tmp_path):
    switch = BoolSetting("Early", "Early", default=0, status=lambda section: f"{section} until Friday")
    window = AccountManagerGUI(tmp_path / "Accounts.ini", [Group("Run", [switch])])
    assert "Account0 until Friday" in [label.text() for label in window.findChildren(QLabel)]
    window.close()


def test_ASwitchIsGreyedOutWithATextWhileTheDropdownHoldsTheValue(qapp, tmp_path):
    bench = ChoiceSetting("Bench", "Bench", [[0, "Disabled"], [1, "Mondstadt"]], default=0)
    early = BoolSetting("Early", "Early", default=1)
    condense = BoolSetting("Condense", "Condense", default=0, enabledBy="Early", fixedWhen=("Bench", 0, "No bench"))
    window = AccountManagerGUI(tmp_path / "Accounts.ini", [Group("Run", [bench], [early], [condense])])
    [text] = [label for label in window.findChildren(QLabel) if label.text() == "No bench"]
    controls = window._controls
    switch = controls["Account0.Condense"]
    assert (not switch.isEnabled()) and (not text.isHidden())
    controls["Account0.Bench"].setCurrentIndex(1)
    assert switch.isEnabled() and text.isHidden()
    controls["Account0.Early"].setChecked(False)
    assert (not switch.isEnabled()) and text.isHidden()
    controls["Account0.Early"].setChecked(True)
    controls["Account0.Bench"].setCurrentIndex(0)
    assert (not switch.isEnabled()) and (not text.isHidden())
    window._baseline = window._Snapshot()
    window.close()


def test_TheAccountFormDrawsTheNumberBesideTheDropdown(qapp, tmp_path):
    support = ChoiceSetting("SupportCharacter", "Support character", [[0, "None"], [2, "Number"]], default=0)
    number = NumberSetting("SupportNumber", "Support number", default=1, min=1, max=9,
                           shownWhen=("SupportCharacter", 2), beside="SupportCharacter")
    window = AccountManagerGUI(tmp_path / "Accounts.ini", [Group("Run", [support, number])])
    combo = window._controls["Account0.SupportCharacter"]
    spin = window._controls["Account0.SupportNumber"]
    window.show()
    assert spin.isHidden()
    combo.setCurrentIndex(1)
    assert spin.isVisible()
    assert spin.parentWidget() is combo.parentWidget()
    assert spin.x() > combo.x()
    label = window._rowWidgets["Account0.SupportNumber"][0]
    assert not label.isVisible()
    window._baseline = window._Snapshot()
    window.close()
