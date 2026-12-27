from dataclasses import replace

import pytest
from PySide6.QtWidgets import QPushButton

from automaton_gui.preview.Fakes import FAKE_DEFAULTS, FAKE_STAGES, FAKE_TYPES
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime.Energy import SPLIT_FILL
from automaton_gui.runtime.Payloads import ParseStageTables
from automaton_gui.screens.stages.StageList import BADGE_ROLE
from automaton_gui.screens.stages.StageModel import (
    BONUS_CHOOSE,
    BONUS_NONE,
    BONUS_OFF,
    COUNT,
    FACT_RUNS,
    FACT_SPENT,
    FACT_UNITS,
    BonusConfig,
    EnergyConfig,
    Stage,
    StageDefaults,
    StageType,
)
from automaton_gui.screens.stages.StageSelect import OpenStageSelectGui, StageSelectGUI

# What ZZZ's StageDatabase energy hooks send for these three types.
COFFEE_TYPES = [
    StageType(1, "Area Patrol", step=60, minAmount=60, maxAmount=9960, bonusMode=BONUS_OFF, bonusStep=40),
    StageType(2, "Agent Promotion", step=20, maxUnits=5, unitsAdjustable=True, minAmount=20, maxAmount=9980,
              bonusMode=BONUS_CHOOSE, bonusStep=20),
    StageType(6, "Notorious Hunt", unit=COUNT, minAmount=1, maxAmount=9),
]
COFFEE_STAGES = {1: [Stage(1, "s1")], 2: [Stage(1, "s2")], 6: [Stage(1, "s6")]}


def test_EnergySurvivesAVisitToACountType(qapp):
    window = _CoffeeWindow(_Coffee(), defaultType=1, amount=160)
    window._SelectTypeById(6)
    assert window._amount.text() == "1"
    window._SelectTypeById(1)
    assert window._amount.text() == "160"


def test_OptimizeOnlyShowsForAdjustableTypes(qapp, monkeypatch):
    monkeypatch.setattr(game_conf, "OPTIMIZE_RUNS", True)
    window = _CoffeeWindow(_Coffee(), defaultType=2, amount=160)
    window.show()
    assert window._optimize.isVisible()
    for typeID in (1, 6):
        window._SelectTypeById(typeID)
        assert not window._optimize.isVisible()


def test_BreakdownFollowsTheStageUnits(qapp):
    types = [StageType(7, "Expert Challenge", step=40, minAmount=40, maxAmount=9960)]
    stages = {7: [Stage(1, "normal"), Stage(2, "burnout", maxUnits=2)]}
    window = StageSelectGUI(types, stages, StageDefaults(7, 1, 160), energy=EnergyConfig())
    assert window._factValues["runs"].Text() == "4 (4\u00a0x\u00a040)"
    window._SelectStageById(2)
    assert window._factValues["runs"].Text() == "2 (2\u00a0x\u00a080)"


def test_AHugeAmountDoesNotSqueezeTheStageList(qapp):
    window = _CoffeeWindow(_Coffee(), defaultType=2, amount=160)
    window.show()
    qapp.processEvents()
    listWidth = window._stageList.width()
    window._amount.setText("9999")
    qapp.processEvents()
    assert " x " in window._factValues["runs"].Text()
    assert window._stageList.width() == listWidth


def _Coffee(state=BONUS_CHOOSE, checked=False):
    return BonusConfig(state=state, on=60, off=80, checked=checked)


def _CoffeeWindow(bonus, defaultType=1, amount=None, **kwargs):
    window = StageSelectGUI(
        COFFEE_TYPES, COFFEE_STAGES, StageDefaults(defaultType, 1, 0),
        energy=EnergyConfig(maxUnits=5, unitsCap=5, bonus=bonus), **kwargs,
    )
    if amount is not None:
        window._amount.setText(str(amount))
    return window


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _Window(**kwargs):
    return StageSelectGUI(FAKE_TYPES, FAKE_STAGES, FAKE_DEFAULTS, **kwargs)


def test_TypeChipsMatchTypes(qapp):
    window = _Window()
    names = [window._typeChips.Chip(i).text() for i in range(window._typeChips.count())]
    assert names == [t.name for t in FAKE_TYPES]


def test_RowsCarryTheirBadge(qapp):
    window = _Window()
    typeBadges = [window._typeChips.Chip(i).badge for i in range(window._typeChips.count())]
    assert typeBadges == [t.badge for t in FAKE_TYPES]
    stageBadges = [window._stageList.item(i).data(BADGE_ROLE) for i in range(window._stageList.count())]
    assert stageBadges == [s.badge for s in FAKE_STAGES[FAKE_DEFAULTS.typeID]]


def test_ParseStageTablesAppliesOnlyListedBadges():
    types, stages = ParseStageTables(
        [{"id": 1, "name": "Area Patrol"}, {"id": 2, "name": "Basic Material"}, {"id": 3, "name": "Agent Skill"}],
        {"1": [{"id": 1, "name": "a"}], "2": [{"id": 3, "name": "b"}, {"id": 4, "name": "c"}]},
        {"types": {"1": "x3", "2": "x3"}, "stages": {"1:1": "x3", "2:4": "x3"}},
    )
    assert [t.badge for t in types] == ["x3", "x3", ""]
    assert [s.badge for s in stages[1]] == ["x3"]
    assert [s.badge for s in stages[2]] == ["", "x3"]


def _ChipIds(window):
    return [window._typeChips.Chip(i).typeID for i in range(window._typeChips.count())]


def test_PresetPickerLeavesOutTheTypesThePresetCannotFarm(qapp):
    types, stages = ParseStageTables(
        [{"id": 1, "name": "Area Patrol"}, {"id": 6, "name": "Notorious Hunt", "presetAllowed": 0},
         {"id": 7, "name": "Expert Challenge", "presetAllowed": 0}],
        {"1": [{"id": 1, "name": "a"}], "6": [{"id": 1, "name": "b"}], "7": [{"id": 1, "name": "c"}]},
        {},
    )
    savedOnAHiddenType = StageDefaults(6, 1, 0)
    preset = StageSelectGUI(types, stages, savedOnAHiddenType, preset=True)
    assert _ChipIds(preset) == [1]
    assert preset._CurrentTypeId() == 1
    assert _ChipIds(StageSelectGUI(types, stages, savedOnAHiddenType)) == [1, 6, 7]


def test_SelectingTypeFiltersStages(qapp):
    window = _Window()
    window._SelectTypeById(2)
    names = [window._stageList.item(i).text() for i in range(window._stageList.count())]
    assert names == [s.name for s in FAKE_STAGES[2]]


def test_ChangingTypeClearsStageAndDisablesStart(qapp):
    window = _Window()
    assert window._start.isEnabled()  # default type+stage selected
    window._SelectTypeById(2)
    assert window._CurrentStageId() == 0
    assert not window._start.isEnabled()


def test_StartDisabledUntilStageSelected(qapp):
    window = StageSelectGUI(FAKE_TYPES, FAKE_STAGES, StageDefaults(typeID=1))
    assert not window._start.isEnabled()
    window._SelectStageById(1)
    assert window._start.isEnabled()


def test_RunsUnitFlipsAmountLabel(qapp):
    window = _Window()
    assert window._amountTitle.text() == "Energy"
    window._SelectTypeById(next(t.id for t in FAKE_TYPES if t.unit == COUNT))
    assert window._amountTitle.text() == "Runs"


@pytest.mark.parametrize("confirm", ["_Confirm", "OnEnter"])
def test_ConfirmReportsSelection(qapp, confirm):
    confirmed = []
    window = _Window(onConfirm=lambda t, s, a, e, c, q: confirmed.append((t, s, a, e)))
    getattr(window, confirm)()
    assert confirmed == [(1, 1, FAKE_DEFAULTS.amount, False)]


def test_ConfirmBlockedWithoutStage(qapp):
    confirmed = []
    window = StageSelectGUI(
        FAKE_TYPES,
        FAKE_STAGES,
        StageDefaults(typeID=1),
        onConfirm=lambda t, s, a, e, c, q: confirmed.append((t, s, a, e)),
    )
    window._Confirm()
    assert confirmed == []


def test_OpenStageSelectGuiRepliesConfirmed(qapp):
    reply = FakeReply()
    window = OpenStageSelectGui(
        reply, types=FAKE_TYPES, stages=FAKE_STAGES, defaults=FAKE_DEFAULTS
    )
    window._Confirm()
    assert reply.replies == [
        ("stage_confirmed", {"typeId": 1, "stageId": 1, "amount": FAKE_DEFAULTS.amount, "bonus": 0,
          "maxUnits": 1, "quickFarm": 0})
    ]


def test_DismissRepliesStageCancelled(qapp):
    reply = FakeReply()
    window = OpenStageSelectGui(
        reply, types=FAKE_TYPES, stages=FAKE_STAGES, defaults=FAKE_DEFAULTS
    )
    window.close()
    assert reply.replies == [("stage_cancelled", {})]


def test_ConfirmThenCloseDoesNotDoubleReport(qapp):
    reply = FakeReply()
    window = OpenStageSelectGui(
        reply, types=FAKE_TYPES, stages=FAKE_STAGES, defaults=FAKE_DEFAULTS
    )
    window._Confirm()
    window.close()
    assert reply.replies == [
        ("stage_confirmed", {"typeId": 1, "stageId": 1, "amount": FAKE_DEFAULTS.amount, "bonus": 0,
          "maxUnits": 1, "quickFarm": 0})
    ]


def test_EnterFocusesMissingSelection(qapp):
    window = StageSelectGUI(FAKE_TYPES, FAKE_STAGES, StageDefaults(typeID=1))
    window.OnEnter()
    assert window.focusWidget() is window._stageList


# ---- coffee (the bonus toggle) ----
def test_CoffeeAreaPatrolTotal(qapp):
    # 181 battery rounds to 160 (step 40, +80 special), +80 => Total 240 (matches v1).
    window = _CoffeeWindow(_Coffee(), defaultType=1, amount=181)
    assert "(+80)" in window._bonusText.text()
    assert window._factValues[FACT_SPENT].Text() == "240"
    assert window._factValues[FACT_RUNS].Text() == "4 (4\u00a0x\u00a060)"
    assert not window._bonusCheck.isEnabled()  # Area Patrol locks it to Special
    assert not window._bonusCheck.isChecked()


def test_CoffeeEnabledToggleReportsEspresso(qapp):
    confirmed = []
    window = _CoffeeWindow(
        _Coffee(checked=False), defaultType=2, amount=100,
        onConfirm=lambda t, s, a, e, c, q: confirmed.append(e),
    )
    assert "(+80)" in window._bonusText.text()
    window._bonusCheck.setChecked(True)
    assert "(+60)" in window._bonusText.text()
    window._Confirm()
    assert confirmed == [True]


def test_CardsSplitEvenly(qapp):
    # 160 with no coffee: 80,80 rather than the greedy 100,60
    window = _CoffeeWindow(_Coffee(state=BONUS_NONE), defaultType=2, amount=160)
    assert window._factValues[FACT_RUNS].Text() == "2 (2\u00a0x\u00a080)"


def test_SubStepAmountPreviewsNothing(qapp):
    window = _CoffeeWindow(_Coffee(state=BONUS_NONE), defaultType=2, amount=15)
    assert window._factValues[FACT_SPENT].Text() == "0"
    assert window._factValues[FACT_RUNS].Text() == "0"


def test_OptimizeReportsTheCardsItPicked(qapp):
    confirmed = []
    window = _CoffeeWindow(
        _Coffee(state=BONUS_NONE), defaultType=2, amount=120,
        onConfirm=lambda t, s, a, e, c, q: confirmed.append(c),
    )
    window._maxUnits = 1
    window._RefreshBreakdown()
    assert window._factValues[FACT_RUNS].Text() == "6 (6\u00a0x\u00a020)"
    window._OptimizeRuns()
    assert window._factValues[FACT_RUNS].Text() == "2 (2\u00a0x\u00a060)"
    window._Confirm()
    assert confirmed == [5]


# ---- preset mode (the picker the preset launch modes open) ----
def _PresetWindow(**kwargs):
    return _CoffeeWindow(_Coffee(), defaultType=2, amount=100, preset=True, **kwargs)


def test_PresetHidesEverythingButTheStage(qapp):
    window = _PresetWindow()
    assert not window._presetNote.isHidden()
    for widget in (window._amountTitle, window._amount, window._stepper, window._breakdown,
                   window._optimize, window._bonusCheck, window._bonusText):
        assert widget.isHidden()


def test_PresetSurvivesATypeChange(qapp):
    # _RefreshInputs would otherwise un-hide the breakdown it just hid
    window = _PresetWindow()
    window._typeChips.SelectIndex(0)
    window._typeChips.SelectIndex(2)
    assert window._breakdown.isHidden()
    assert not window._presetNote.isHidden()


def test_PresetReportsNoAmount(qapp):
    confirmed = []
    window = _PresetWindow(onConfirm=lambda t, s, a, e, c, q: confirmed.append((t, s, a)))
    window._Confirm()
    assert confirmed == [(2, 1, 0)]


def test_PresetOffersEveryStageType(qapp):
    window = _PresetWindow()
    names = [window._typeChips.Chip(i).text() for i in range(window._typeChips.count())]
    assert names == [t.name for t in COFFEE_TYPES]


def test_NormalOpenIsUntouched(qapp):
    window = _CoffeeWindow(_Coffee(), defaultType=2, amount=100)
    assert window._presetNote.isHidden()
    assert not window._amount.isHidden()
    assert not window._breakdown.isHidden()


def test_CoffeeHiddenForNotorious(qapp):
    window = _CoffeeWindow(_Coffee(), defaultType=6)
    assert window._bonusCheck.isHidden()


def test_NoCoffeeWidgetWhenStateNone(qapp):
    window = _CoffeeWindow(_Coffee(state=BONUS_NONE), defaultType=2)
    assert window._bonusCheck is None


def test_StepperHiddenUnlessTheGameAsks(qapp):
    window = _CoffeeWindow(_Coffee(), defaultType=2)
    assert window._stepper.isHidden()


# ---- attempts: HSR's numbers (fill split, stepper, weekly limit) ----
HSR_TYPES = [
    StageType(2, "Calyx (Golden)", step=10, maxUnits=24, minAmount=10, maxAmount=9990),
    StageType(6, "Echo of War", step=30, maxUnits=3, minAmount=30, maxAmount=90, defaultAmount=90),
]
HSR_STAGES = {2: [Stage(1, "Bud of Memories")], 6: [Stage(1, "Destruction's Beginning")]}
HSR_ENERGY = EnergyConfig(split=SPLIT_FILL, previewRoundsUp=True, facts=(FACT_UNITS, FACT_RUNS), stepper=True)


def _HsrWindow(typeID=2, amount=None, types=HSR_TYPES, **kwargs):
    window = StageSelectGUI(types, HSR_STAGES, StageDefaults(typeID, 1, 0), energy=HSR_ENERGY, **kwargs)
    if amount is not None:
        window._amount.setText(str(amount))
    return window


QUICK_FARM_TYPES = [replace(HSR_TYPES[0], quickFarm=True, quickFarmOn=True), HSR_TYPES[1]]


def test_QuickFarmShowsOnlyForTheTypesThatHaveIt(qapp):
    confirmed = []
    window = _HsrWindow(types=QUICK_FARM_TYPES, onConfirm=lambda *args: confirmed.append(args[-1]))
    window.show()
    assert window._quickFarm.isVisible()
    assert window._quickFarm.isChecked()
    window._SelectTypeById(6)
    window._SelectStageById(1)
    assert not window._quickFarm.isVisible()
    window._Confirm()
    assert confirmed == [False]


@pytest.mark.parametrize("isOn", [True, False])
def test_QuickFarmStartsAsSentAndTheChoiceIsReplied(qapp, isOn):
    reply = FakeReply()
    types = [replace(QUICK_FARM_TYPES[0], quickFarmOn=isOn), HSR_TYPES[1]]
    window = OpenStageSelectGui(reply, types=types, stages=HSR_STAGES, defaults=StageDefaults(2, 1, 50), energy=HSR_ENERGY)
    assert window._quickFarm.isChecked() == isOn
    window._quickFarm.click()
    window._Confirm()
    assert reply.replies[0][1]["quickFarm"] == (0 if isOn else 1)


def test_AReopenedPickerStartsQuickFarmAsSentAgain(qapp):
    window = _HsrWindow(types=QUICK_FARM_TYPES)
    window._quickFarm.click()
    window.Reload(QUICK_FARM_TYPES, HSR_STAGES, StageDefaults(2, 1, 50), None, None, None, "", HSR_ENERGY)
    assert window._quickFarm.isChecked()


def test_APresetPickerHasNoQuickFarm(qapp):
    window = _HsrWindow(types=QUICK_FARM_TYPES, preset=True)
    window.show()
    assert not window._quickFarm.isVisible()
    assert not window._QuickFarmChoice()


def test_TheQuickFarmFieldsAreParsed():
    types, _ = ParseStageTables([{"id": 2, "name": "Calyx", "quickFarm": 1, "quickFarmOn": 1}, {"id": 6, "name": "Echo"}],
                                {}, {})
    assert [(stageType.quickFarm, stageType.quickFarmOn) for stageType in types] == [(True, True), (False, False)]


def test_OnlyTheTypesSentAsNotWorkingAreRed(qapp):
    types, _ = ParseStageTables([{"id": 2, "name": "Calyx"}, {"id": 6, "name": "Echo", "notWorking": 1}], {}, {})
    window = _HsrWindow(types=types)
    chips = [window._typeChips.Chip(index) for index in range(window._typeChips.count())]
    assert [chip.property("notWorking") for chip in chips] == [False, True]


def _StepperButtons(window):
    return window._stepper.findChildren(QPushButton)


def test_AttemptsAndPowerPerRun(qapp):
    window = _HsrWindow(amount=250)
    assert window._factValues[FACT_UNITS].Text() == "25"
    assert window._factValues[FACT_RUNS].Text() == "2 (1\u00a0x\u00a0240, 1\u00a0x\u00a010)"
    assert FACT_SPENT not in window._factValues
    window._amount.setText("490")
    assert window._factValues[FACT_UNITS].Text() == "49"
    assert window._factValues[FACT_RUNS].Text() == "3 (2\u00a0x\u00a0240, 1\u00a0x\u00a010)"


def test_BelowOneAttemptPreviewsOne(qapp):
    for amount in (6, 0):
        window = _HsrWindow(amount=amount)
        assert window._factValues[FACT_UNITS].Text() == "1"
        assert window._factValues[FACT_RUNS].Text() == "1 (1\u00a0x\u00a010)"


def test_PickingEchoFillsItsDefault(qapp):
    window = _HsrWindow()
    window._SelectTypeById(6)
    assert window._amount.text() == "90"
    assert window._factValues[FACT_UNITS].Text() == "3"
    assert window._factValues[FACT_RUNS].Text() == "1 (1\u00a0x\u00a090)"


def test_EchoPreviewStopsAtItsMax(qapp):
    window = _HsrWindow(typeID=6, amount=150)
    assert window._factValues[FACT_RUNS].Text() == "1 (1\u00a0x\u00a090)"


def test_StepperMovesToTheNextMultiple(qapp):
    window = _HsrWindow(typeID=6)
    plus, minus = _StepperButtons(window)
    for start, button, expected in ((45, minus, "30"), (45, plus, "60"), (6, plus, "30"), (6, minus, "30"),
                                    (90, plus, "90"), (30, minus, "30"), (60, minus, "30")):
        window._amount.setText(str(start))
        button.click()
        assert window._amount.text() == expected, (start, button.text())


def test_StepperTopsOutUnderTenThousand(qapp):
    window = _HsrWindow(amount=9985)
    plus, _minus = _StepperButtons(window)
    plus.click()
    assert window._amount.text() == "9990"
    plus.click()
    assert window._amount.text() == "9990"


def test_StepperButtonsAreHalfTheFieldHeight(qapp):
    window = _HsrWindow()
    assert not window._stepper.isHidden()
    plus, minus = _StepperButtons(window)
    assert (plus.text(), minus.text()) == ("+", "-")
    for button in (plus, minus):
        assert 2 * button.height() == window._amount.height()
        assert button.width() == 2 * button.height()
        assert button.font().bold()


def test_HoldingAStepperButtonKeepsStepping(qapp):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QSignalSpy, QTest

    window = _HsrWindow(amount=10)
    window.show()
    plus, _minus = _StepperButtons(window)
    assert plus.autoRepeat()
    repeats = QSignalSpy(plus.clicked)
    QTest.mousePress(plus, Qt.MouseButton.LeftButton)
    for _attempt in range(8):
        if repeats.count() >= 4:
            break
        repeats.wait(1000)
    QTest.mouseRelease(plus, Qt.MouseButton.LeftButton)
    assert repeats.count() >= 4
    assert int(window._amount.text()) == 10 + (10 * repeats.count())


def _LockedTypes():
    return [HSR_TYPES[0], replace(HSR_TYPES[1], unavailable="Weekly Limit Reached")]


def test_UnavailableTypeBlocksTheRun(qapp):
    confirmed = []
    window = _HsrWindow(typeID=6, types=_LockedTypes(), onConfirm=lambda *a: confirmed.append(a))
    assert window._amount.text() == "0"
    assert not window._amount.isEnabled()
    assert not window._stepper.isEnabled()
    assert not window._start.isEnabled()
    assert not window._unavailableNote.isHidden()
    assert window._unavailableNote.text() == "Weekly Limit Reached"
    assert window._breakdown.isHidden()
    window._Confirm()
    assert confirmed == []

    window._SelectTypeById(2)
    window._SelectStageById(1)
    assert window._amount.isEnabled()
    assert window._unavailableNote.isHidden()
    assert window._start.isEnabled()


def test_ATypeAtItsLimitIsGreenUnlessItDoesNotWork(qapp):
    types = [*_LockedTypes(), replace(HSR_TYPES[0], id=9, unavailable="Weekly Limit Reached", notWorking=True)]
    window = _HsrWindow(types=types)
    chips = [window._typeChips.Chip(index) for index in range(window._typeChips.count())]
    assert [chip.property("done") for chip in chips] == [False, True, False]


def test_TheNoteOfATypeStandsUnderItsAmount(qapp):
    types, _ = ParseStageTables([{"id": 2, "name": "Calyx"}, {"id": 6, "name": "Echo", "note": "2 of 3 left"}], {}, {})
    window = _HsrWindow(typeID=6, types=types)
    assert window._unavailableNote.text() == "2 of 3 left"
    assert not window._unavailableNote.isHidden()
    assert window._amount.isEnabled()
    window._SelectTypeById(2)
    assert window._unavailableNote.isHidden()


def test_UnavailableTypeCanStillBeSavedAsPreset(qapp):
    window = _HsrWindow(typeID=6, types=_LockedTypes(), preset=True)
    assert window._start.isEnabled()


GROUPED_TYPES = [StageType(1, "Calyx")]
GROUPED_STAGES = {
    1: [
        Stage(1, "Bud of A (X)", group="Bud of A", label="X"),
        Stage(2, "Bud of A (Y)", group="Bud of A", label="Y"),
        Stage(3, "Bud of B (Z)", group="Bud of B", label="Z"),
    ]
}


def _GroupedWindow():
    window = StageSelectGUI(GROUPED_TYPES, GROUPED_STAGES, StageDefaults(1, 0, 0))
    window._SelectTypeById(1)
    return window


def test_GroupHeadersPrecedeTheirStages(qapp):
    window = _GroupedWindow()
    texts = [window._stageList.item(i).text() for i in range(window._stageList.count())]
    assert texts == ["Bud of A", "X", "Y", "Bud of B", "Z"]


def test_GroupHeadersCannotBePicked(qapp):
    from PySide6.QtCore import Qt

    window = _GroupedWindow()
    header = window._stageList.item(0)
    assert header.flags() == Qt.ItemFlag.NoItemFlags
    assert header.data(Qt.ItemDataRole.UserRole) is None


def test_StageIdsSurviveTheHeaderRows(qapp):
    window = _GroupedWindow()
    window._SelectStageById(3)
    assert window._stageList.currentRow() == 4
    assert window._CurrentStageId() == 3


def test_GroupHeadersDoNotReactToHover(qapp):
    from PySide6.QtWidgets import QStyle, QStyleOptionViewItem

    window = _GroupedWindow()
    delegate = window._stageList.itemDelegate()
    model = window._stageList.model()
    for row, hovered in ((0, False), (1, True)):
        option = QStyleOptionViewItem()
        option.state |= QStyle.StateFlag.State_MouseOver
        delegate.initStyleOption(option, model.index(row, 0))
        assert bool(option.state & QStyle.StateFlag.State_MouseOver) is hovered


def test_ArrowsSkipGroupHeaders(qapp):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    window = _GroupedWindow()
    window.show()
    stageList = window._stageList
    window._SelectStageById(2)
    QTest.keyClick(stageList, Qt.Key.Key_Down)
    assert window._CurrentStageId() == 3
    QTest.keyClick(stageList, Qt.Key.Key_Up)
    assert window._CurrentStageId() == 2
    window._SelectStageById(1)
    QTest.keyClick(stageList, Qt.Key.Key_Up)
    assert window._CurrentStageId() == 1
    QTest.keyClick(stageList, Qt.Key.Key_Home)
    assert window._CurrentStageId() == 1
    QTest.keyClick(stageList, Qt.Key.Key_End)
    assert window._CurrentStageId() == 3


def test_PressingAGroupHeaderNeverMovesTheSelection(qapp):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    window = _GroupedWindow()
    window.show()
    window._SelectStageById(2)
    viewport = window._stageList.viewport()
    rect = window._stageList.visualItemRect(window._stageList.item(3))
    onHeader = rect.center()
    onNextStage = QPoint(rect.center().x(), rect.bottom() + 10)
    for _ in range(20):
        QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=onHeader)
        QTest.mouseMove(viewport, onNextStage)
        QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=onNextStage)
        QTest.mouseDClick(viewport, Qt.MouseButton.LeftButton, pos=onHeader)
        assert window._CurrentStageId() == 2
        assert window._start.isEnabled()
