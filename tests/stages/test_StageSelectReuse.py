from dataclasses import replace

from PySide6.QtWidgets import QApplication

from automaton_gui.App import GuiHost
from automaton_gui.ipc import Message
from automaton_gui.screens.stages.StageModel import (
    BONUS_CHOOSE,
    BONUS_NONE,
    COUNT,
    BonusConfig,
    EnergyConfig,
    Stage,
    StageDefaults,
    StageType,
)
from automaton_gui.screens.stages.StageSelect import OpenStageSelectGui, ReuseStageSelectGui, StageLayoutKey

TYPES = [
    StageType(1, "Area Patrol", step=60, minAmount=60, maxAmount=9960),
    StageType(6, "Notorious Hunt", unit=COUNT, minAmount=1, maxAmount=9),
]
STAGES = {1: [Stage(1, "Lumina Square"), Stage(2, "Sixth Street")], 6: [Stage(5, "Dead End Butcher")]}
ENERGY = EnergyConfig(maxUnits=5, unitsCap=5, bonus=BonusConfig(state=BONUS_CHOOSE, on=60, off=80))


class Replies:
    def __init__(self):
        self.kinds = []

    def __call__(self, kind, data):
        self.kinds.append(kind)


def test_AReusedPickerShowsTheNewDefaults(qapp):
    first = Replies()
    window = OpenStageSelectGui(first, TYPES, STAGES, StageDefaults(1, 1, 120), energy=ENERGY, show=False)
    second = Replies()
    reused = ReuseStageSelectGui(window, second, TYPES, STAGES, StageDefaults(6, 5, 3), energy=ENERGY)
    assert reused is window
    assert (window._CurrentTypeId(), window._CurrentStageId()) == (6, 5)
    assert window._amount.text() == "3"
    window.OnEnter()
    assert (first.kinds, second.kinds) == ([], ["stage_confirmed"])


def test_ReusingOnTheTypeAlreadyPickedRefillsItsStages(qapp):
    window = OpenStageSelectGui(Replies(), TYPES, STAGES, StageDefaults(1, 1, 120), energy=ENERGY, show=False)
    more = {1: STAGES[1] + [Stage(3, "Brant Quarter")], 6: STAGES[6]}
    ReuseStageSelectGui(window, Replies(), TYPES, more, StageDefaults(1, 3, 180), energy=ENERGY)
    assert window._CurrentStageId() == 3
    assert window._amount.text() == "180"
    window.close()


def test_TheLayoutKeyIgnoresDefaultsButNotTheWidgetsBuilt():
    key = StageLayoutKey(TYPES, ENERGY, False, False, None, None)
    assert key == StageLayoutKey(list(TYPES), ENERGY, False, False, None, None)
    assert key != StageLayoutKey(TYPES, ENERGY, True, False, None, None)
    for changed in ({"unavailable": "Weekly limit reached"}, {"notWorking": True}):
        assert key != StageLayoutKey([replace(TYPES[0], **changed), TYPES[1]], ENERGY, False, False, None, None)
    noBonus = EnergyConfig(maxUnits=5, unitsCap=5, bonus=BonusConfig(state=BONUS_NONE))
    assert key != StageLayoutKey(TYPES, noBonus, False, False, None, None)


def _Payload(preset=0):
    return {
        "defaults": {"type_id": 1, "stage_id": 1, "amount": 120},
        "preset": preset,
        "config": {
            "types": [{"id": 1, "name": "Area Patrol", "step": 60, "minAmount": 60, "maxAmount": 9960},
                      {"id": 6, "name": "Notorious Hunt", "unit": COUNT, "minAmount": 1, "maxAmount": 9}],
            "stages": {"1": [{"id": 1, "name": "Lumina Square"}], "6": [{"id": 5, "name": "Dead End Butcher"}]},
        },
    }


def test_TheHostReusesThePreparedPickerUntilTheLayoutChanges(qapp):
    host = GuiHost(QApplication.instance(), lambda message: None)
    host.Handle(Message(type="prepare_stage_select", data=_Payload()), Replies())
    prepared = host._stageSelect
    assert not prepared.isVisible()

    host.Handle(Message(type="show_stage_select", data=_Payload()), Replies())
    assert host._stageSelect is prepared
    assert prepared.isVisible()
    prepared.close()

    host.Handle(Message(type="show_stage_select", data=_Payload(preset=1)), Replies())
    assert host._stageSelect is not prepared
    host._stageSelect.close()


def test_TheHostReportsTheWindowItIsShowing(qapp):
    host = GuiHost(QApplication.instance(), lambda message: None)
    assert host.ShownWindowHwnd() == 0

    host.Handle(Message(type="show_stage_select", data=_Payload()), Replies())
    assert host.ShownWindowHwnd() == int(host._stageSelect.winId())

    host._stageSelect.close()
    assert host.ShownWindowHwnd() == 0
