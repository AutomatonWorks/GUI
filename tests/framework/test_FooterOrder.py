"""Every footer follows the Windows order: the primary button, then the one that dismisses, on the right."""

import pytest
from PySide6.QtWidgets import QPushButton

from automaton_gui.preview.Fakes import BuildAccountManagerPreview, BuildConfigEditorPreview, BuildConfirmPreview
from automaton_gui.screens.accounts.AccountSelect import AccountSelectGUI
from automaton_gui.screens.battery.Refill import RefillGUI
from automaton_gui.screens.roster.RosterPicker import RosterPicker
from automaton_gui.screens.settings.schema.IniFile import IniApply
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption
from automaton_gui.screens.teams.NewTeam import NewTeamGUI, ParseNewTeams
from automaton_gui.screens.teams.TeamSettings import TeamSettingsGUI


SIDE_MARGIN_MAX_PX = 50


def _Refill(tmp_path):
    items = [{"key": "a", "label": "A", "unit": 1, "owned": 9}]
    return RefillGUI({"title": "Refill", "energyLabel": "Battery", "onHand": 1, "target": 5, "items": items}, lambda result: None)


def _TeamSettings(tmp_path):
    IniApply(tmp_path / "Accounts.ini", {("Account0", "mail"): "a"})
    teams = (TeamOption(1, "Team", (), "Slot", "Have", "Mind", "Agent"),)
    return TeamSettingsGUI(tmp_path / "Accounts.ini", StageTeamsConfig(key="T", allTeams=teams, defaultKey="D"), account="Account0")


def _NewTeam(tmp_path):
    return NewTeamGUI(ParseNewTeams([{"id": 1, "label": "Team", "agents": []}]), lambda answers: None, account="One")


def _Roster(tmp_path):
    return RosterPicker("Agents", "Pick", [], [], lambda ids: None)


SCREENS = {
    "confirm": (lambda tmp_path: BuildConfirmPreview(), "OK", "Cancel"),
    "settings": (lambda tmp_path: BuildConfigEditorPreview(), "Save", "Cancel"),
    "accounts": (lambda tmp_path: BuildAccountManagerPreview(), "Save", "Cancel"),
    "roster": (_Roster, "Save", "Cancel"),
    "refill": (_Refill, "Start", "Cancel"),
    "teams": (_TeamSettings, "Save", "Cancel"),
    "new_team": (_NewTeam, "Save", "Ask me later"),
}


def _Span(window, text: str) -> tuple[int, int]:
    [button] = [button for button in window.findChildren(QPushButton) if button.text() == text]
    left = button.mapTo(window, button.rect().topLeft()).x()
    return left, left + button.width()


@pytest.mark.parametrize("screen", SCREENS)
def test_PrimaryComesBeforeCancelOnTheRight(qapp, tmp_path, screen):
    build, primary, dismiss = SCREENS[screen]
    window = build(tmp_path)
    window.show()
    qapp.processEvents()
    dismissLeft, dismissRight = _Span(window, dismiss)
    assert _Span(window, primary)[1] < dismissLeft
    assert (window.width() - dismissRight) < SIDE_MARGIN_MAX_PX


def test_AccountSwitcherCancelIsOnTheRight(qapp):
    window = AccountSelectGUI({"accounts": []}, onChoose=lambda slot: None, onCancel=lambda: None)
    window.show()
    qapp.processEvents()
    assert (window.width() - _Span(window, "Cancel")[1]) < SIDE_MARGIN_MAX_PX
