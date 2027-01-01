"""The opt-in parts of the stage picker: an item that pays for whole runs, stages that cannot run today, plain teams."""

from dataclasses import replace

import pytest
from FakeReply import FakeReply
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from automaton_gui.runtime.Energy import SPLIT_FILL
from automaton_gui.runtime.Payloads import ParseStageTables
from automaton_gui.screens.stages.StageList import BADGE_ROLE
from automaton_gui.screens.stages.StageModel import EnergyConfig, RunItem, Stage, StageDefaults, StageType
from automaton_gui.screens.stages.StagePreview import RunItemSummary
from automaton_gui.screens.stages.StageSelect import (
    ROOT_MARGINS,
    WIN_WIDTH_RUN_ITEM,
    OpenStageSelectGui,
    StageLayoutKey,
    StageSelectGUI,
)
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamChoiceFor, TeamOption
from automaton_gui.screens.stages.StageTypeChips import CHIP_SPACING

ITEM = RunItem("Condensed Resin", "condensed", 5, 2)
ENERGY = EnergyConfig(split=SPLIT_FILL, stepper=True)
CLOSED = "Only open on Tue"
BOSS = 4
FIRST = StageDefaults(1, 1)


def _Types(resin=160, item=ITEM):
    return [
        StageType(1, "Artifacts", step=20, maxUnits=2, defaultAmount=resin, runItem=item),
        StageType(BOSS, "Trounce Domains", step=30, minAmount=30, maxAmount=30, defaultAmount=30, fixedAmount=True),
    ]


STAGES = {
    1: [Stage(1, "Open", status="Today"), Stage(2, "Closed", unavailable=CLOSED), Stage(3, "Other")],
    BOSS: [Stage(1, "Stormterror")],
}


@pytest.fixture
def Window(qapp):
    windows = []

    def Make(types=None, stages=STAGES, defaults=FIRST, **kwargs):
        window = StageSelectGUI(types or _Types(), stages, defaults, energy=ENERGY, **kwargs)
        windows.append(window)
        window.show()
        return window

    yield Make
    for window in windows:
        window.close()


def _Listed(window):
    items = [window._stageList.item(row) for row in range(window._stageList.count())]
    return [(item.data(Qt.ItemDataRole.UserRole), item.data(BADGE_ROLE)) for item in items]


def _Runs(window):
    return window._factValues["runs"].Text().replace("\u00a0", " ")


def test_ThePayloadCarriesTheNewFields():
    rawTypes = [
        {"id": 1, "name": "A", "runItem": {"label": "Condensed Resin", "runLabel": "condensed", "maxCount": 5, "count": 2}},
        {"id": 2, "name": "B", "fixedAmount": 1},
    ]
    types, stages = ParseStageTables(rawTypes, {"1": [{"id": 1, "name": "a", "unavailable": CLOSED, "status": "Claimed"}]}, {})
    assert [(stageType.runItem, stageType.fixedAmount) for stageType in types] == [(ITEM, False), (None, True)]
    assert (stages[1][0].unavailable, stages[1][0].status) == (CLOSED, "Claimed")


@pytest.mark.parametrize("item", [ITEM, None])
def test_OnlyARunItemPutsItsCountInTheReply(qapp, item):
    reply = FakeReply()
    window = OpenStageSelectGui(reply, _Types(item=item), STAGES, StageDefaults(1, 1), energy=ENERGY)
    window._Confirm()
    [(kind, data)] = reply.replies
    assert kind == "stage_confirmed"
    assert data.get("itemCount") == (2 if item else None)
    assert ("itemCount" in data) is bool(item)


@pytest.mark.parametrize(("count", "runs", "shown"), [
    (2, [40, 40, 20], "5 (2 condensed, 2 x 40, 1 x 20)"), (2, [], "2 (2 condensed)"), (0, [40], "1 (1 x 40)"), (0, [], "0"),
])
def test_TheRunsStartWithTheItem(count, runs, shown):
    assert RunItemSummary(count, "condensed", runs).replace("\u00a0", " ") == shown


def test_StartNeedsSomethingToSpend(Window):
    window = Window(_Types(resin=0, item=replace(ITEM, count=0)))
    assert window._amount.text() == "0"
    assert not window._start.isEnabled()
    window._runItemField.SetValue(1)
    assert window._start.isEnabled()
    assert _Runs(window) == "1 (1 condensed)"


def test_TheItemStopsAtItsMaximum(Window):
    window = Window()
    plus, minus = window._runItemField.stepper.findChildren(QPushButton)
    for button, end in ((plus, 5), (minus, 0)):
        for _ in range(9):
            button.click()
        assert window._runItemField.Value() == end


def test_AReloadShowsTheNewAmounts(Window):
    window = Window()
    window._showUnavailable.setChecked(True)
    types = _Types(resin=0, item=replace(ITEM, count=4))
    window.Reload(types, STAGES, StageDefaults(1, 1), None, None, None, "", ENERGY)
    assert (window._amount.text(), window._runItemField.Value()) == ("0", 4)
    assert not window._showUnavailable.isChecked()
    assert [stageID for stageID, _ in _Listed(window)] == [1, 3]


def test_AFixedAmountIsOnlyShown(Window):
    window = Window(defaults=StageDefaults(BOSS, 1))
    assert (window._amount.text(), window._amount.isReadOnly()) == ("30", True)
    assert not window._stepper.isEnabled()
    assert window._runItemField.isHidden()
    assert window._start.isEnabled()
    window._SelectTypeById(1)
    assert not window._amount.isReadOnly()
    assert window._stepper.isEnabled()
    assert window._runItemField.isVisible()


def test_TheToggleShowsTheUnavailableStages(Window):
    window = Window()
    assert _Listed(window) == [(1, ""), (3, "")]
    window._showUnavailable.setChecked(True)
    assert _Listed(window) == [(1, "Today"), (2, ""), (3, "")]
    assert window._CurrentStageId() == 1
    window._SelectTypeById(BOSS)
    assert window._showUnavailable.isHidden()


def test_AnUnavailableStageCannotStart(Window):
    confirmed = []
    window = Window(onConfirm=lambda *args: confirmed.append(args))
    window._amount.setText("80")
    window._showUnavailable.setChecked(True)
    window._SelectStageById(2)
    assert not window._start.isEnabled()
    assert not window._amount.isEnabled()
    assert window._unavailableNote.text() == CLOSED
    window._Confirm()
    assert confirmed == []
    assert window.isVisible()
    window._SelectStageById(1)
    assert window._start.isEnabled()
    assert window._amount.text() == "80"


def test_HidingAPickedStageClearsThePick(Window):
    window = Window()
    window._showUnavailable.setChecked(True)
    window._SelectStageById(2)
    window._showUnavailable.setChecked(False)
    assert window._CurrentStageId() == 0
    assert not window._start.isEnabled()


def test_TheLayoutKeyKnowsTheNewWidgets():
    def Key(types, stages):
        return StageLayoutKey(types, ENERGY, False, False, None, None, stages)

    key = Key(_Types(), STAGES)
    assert key == Key(_Types(resin=20, item=replace(ITEM, count=0)), STAGES)
    assert key != Key(_Types(item=None), STAGES)
    assert key != Key(_Types(), {1: [Stage(1, "Open")]})


def test_ATeamWithoutASlotIsAlwaysOffered(tmp_path):
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text("[Account0]\n", encoding="utf-8")
    config = StageTeamsConfig("StageTeams", 99, (TeamOption(99, "Current team"), TeamOption(1, "Team 1")))
    assert not config.hasSettings
    assert [team.id for team in TeamChoiceFor(config, accounts, "Account0").teams] == [99, 1]
    assert StageTeamsConfig("StageTeams", 1, (TeamOption(1, "a", slotKey="A"),)).hasSettings


def test_TheChipsFillTheRow(Window):
    window = Window()
    chips = [window._typeChips.Chip(index) for index in range(window._typeChips.count())]
    row = WIN_WIDTH_RUN_ITEM - ROOT_MARGINS[0] - ROOT_MARGINS[2]
    assert sum(chip.width() for chip in chips) + (CHIP_SPACING * (len(chips) - 1)) == row
    assert len({chip.y() for chip in chips}) == 1


def test_TheWindowGrowsToItsLongestStage(Window):
    window = Window()
    assert window.width() == WIN_WIDTH_RUN_ITEM
    name = "Nighttime Whispers in the Echoing Woods " * 3
    window.Reload(_Types(), {**STAGES, 1: [Stage(1, name)]}, FIRST, None, None, None, "", ENERGY)
    assert window.width() > WIN_WIDTH_RUN_ITEM
    assert window._stageList.minimumWidth() > window._stageList.fontMetrics().horizontalAdvance(name)
    window.Reload(_Types(), STAGES, FIRST, None, None, None, "", ENERGY)
    assert window.width() == WIN_WIDTH_RUN_ITEM
