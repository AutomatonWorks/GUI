from __future__ import annotations

from pathlib import Path

from automaton_gui.FakeGame import GameConf
from automaton_gui.screens.settings.schema.IniFile import IniApply
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption
from automaton_gui.screens.teams.TeamSettings import TeamSettingsGUI

CHARACTERS = Path(GameConf.__file__).parent / ".img" / "characters"
SUNNA = str(CHARACTERS / "One.png")
ASTRA = str(CHARACTERS / "Two.png")
MIYABI = str(CHARACTERS / "Three.png")

M0 = ("Sunna, Astra and Miyabi", (SUNNA, ASTRA, MIYABI))
M1 = ("Miyabi, Astra and Sunna", (MIYABI, ASTRA, SUNNA))
VARIANTS = (M0,) + ((M1,) * 6)

TEAMS = (
    TeamOption(1, M1[0], M1[1], "SlotA", "HaveA", "MindMiyabi", "Miyabi", VARIANTS),
    TeamOption(2, M1[0], M1[1], "SlotB", "HaveB", "MindMiyabi", "Miyabi", VARIANTS),
    TeamOption(3, "Plain team", (ASTRA,), "SlotC", "HaveC", "", ""),
)
CONFIG = StageTeamsConfig(key="StageTeams", allTeams=TEAMS, defaultKey="DefaultTeam")


def _Window(tmp_path, keys: dict) -> TeamSettingsGUI:
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account0", key): value for key, value in {"mail": "a", **keys}.items()})
    window = TeamSettingsGUI(f, CONFIG, account="Account0")
    window._ConfirmDiscard = lambda: True
    return window


def _PortraitCount(card) -> int:
    return len(card._portraits)


def _DefaultLabels(window) -> list[str]:
    combo = window._defaultCombo
    return [combo.itemText(i) for i in range(combo.count())]


def test_CardOpensWithTheOrderOfTheSavedMindscape(qapp, tmp_path):
    window = _Window(tmp_path, {"HaveA": 1, "MindMiyabi": 2, "DefaultTeam": 1})
    first = window._cards[0]
    assert first.Label() == M1[0]
    assert _PortraitCount(first) == 3
    assert _DefaultLabels(window) == [M1[0]]


def test_ChangingTheMindscapeReordersTheCard(qapp, tmp_path):
    window = _Window(tmp_path, {"HaveA": 1, "MindMiyabi": 1, "DefaultTeam": 1})
    first = window._cards[0]
    first.mindscape.setValue(0)
    assert first.Label() == M0[0]
    assert _PortraitCount(first) == 3
    assert _DefaultLabels(window) == [M0[0]]


def test_TheCardSharingTheMindscapeReordersToo(qapp, tmp_path):
    window = _Window(tmp_path, {"MindMiyabi": 3})
    first, second, _plain = window._cards
    first.mindscape.setValue(0)
    assert second.mindscape.value() == 0
    assert second.Label() == M0[0]


def test_ATeamWithoutVariantsKeepsItsOwnPortraits(qapp, tmp_path):
    window = _Window(tmp_path, {"HaveC": 1, "DefaultTeam": 3})
    plain = window._cards[2]
    assert plain.Label() == "Plain team"
    assert _PortraitCount(plain) == 1


def test_MutedPortraitsStayMutedAfterAReorder(qapp, tmp_path):
    window = _Window(tmp_path, {"MindMiyabi": 1})
    first = window._cards[0]
    first.mindscape.setValue(0)
    for art, _portrait, muted in first._portraits:
        assert art.pixmap().cacheKey() == muted.cacheKey()
