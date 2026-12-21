from automaton_gui.runtime.Energy import SPLIT_EVEN, SPLIT_FILL, PlanRefill, RoundEnergy, SplitEnergy


def _ZzzBatteryToArray(value, denominations):
    """ZZZ's BatteryToArray before the split moved to commons, kept to prove the even split matches it."""
    combo = {}
    remaining = value
    turns = 0
    for denom in denominations:
        count = remaining // denom
        if count > 0:
            combo[denom] = count
            remaining -= count * denom
            turns += count
    for denom in denominations:
        if denom == 100:
            continue
        if value % denom == 0:
            count = value // denom
            if count <= turns:
                combo = {denom: count}
                turns = count
    runs = []
    for denom, count in combo.items():
        runs.extend([denom] * count)
    return sorted(runs, reverse=True)


ZZZ_PALETTES = {
    5: [100, 80, 60, 40, 20],
    4: [80, 60, 40, 20],
    3: [60, 40, 20],
    2: [40, 20],
    1: [20],
}


def test_EvenSplitMatchesZzz():
    for cards, palette in ZZZ_PALETTES.items():
        for value in range(0, 2001, 20):
            assert SplitEnergy(value, 20, cards, SPLIT_EVEN) == _ZzzBatteryToArray(value, palette), (cards, value)
    for value in range(0, 1201, 20):
        assert SplitEnergy(value, 60, 1, SPLIT_EVEN) == _ZzzBatteryToArray(value, [60]), value
        assert SplitEnergy(value, 40, 2, SPLIT_EVEN) == _ZzzBatteryToArray(value, [80, 40]), value
        assert SplitEnergy(value, 40, 1, SPLIT_EVEN) == _ZzzBatteryToArray(value, [40]), value


def test_FillSplitExamples():
    assert SplitEnergy(250, 10, 24, SPLIT_FILL) == [240, 10]
    assert SplitEnergy(490, 10, 24, SPLIT_FILL) == [240, 240, 10]
    assert SplitEnergy(400, 40, 6, SPLIT_FILL) == [240, 160]
    assert SplitEnergy(270, 30, 8, SPLIT_FILL) == [240, 30]
    assert SplitEnergy(90, 30, 3, SPLIT_FILL) == [90]
    assert SplitEnergy(0, 30, 3, SPLIT_FILL) == []


def test_RoundWithoutBonus():
    assert RoundEnergy(6, 40, 9960) == 40
    assert RoundEnergy(0, 40, 9960) == 40
    assert RoundEnergy(250, 40, 9960) == 240
    assert RoundEnergy(150, 30, 90) == 90
    assert RoundEnergy(6, 40, 9960, roundUp=False) == 0


def test_RoundWithBonus():
    # Area Patrol: 181 + Special (80) floored to a multiple of 40
    assert RoundEnergy(181, 60, 9960, 80, 40) == 160
    assert RoundEnergy(0, 20, 9980, 60, 20) == 0
    assert RoundEnergy(115, 20, 9980, 60, 20) == 100


# ZZZ: backup charge (1 each) then ether batteries (60 each)
def test_RefillSpendsTheFirstItemBeforeTheNextLikeTheGame():
    assert PlanRefill(236, 960, [1, 60], [79, 323]) == [79, 11]


def test_RefillTakesOnlyTheGapOfTheFirstItem():
    assert PlanRefill(50, 80, [1, 60], [79, 323]) == [30, 0]


def test_RefillIsEmptyWhenTheEnergyOnHandIsEnough():
    assert PlanRefill(300, 240, [1, 60], [79, 323]) == [0, 0]


def test_RefillLeavesAnUnknownLeadingItemAtZero():
    assert PlanRefill(236, 960, [1, 60], [None, None]) == [0, 13]


def test_RefillCapsTheLastItemAtWhatYouOwn():
    assert PlanRefill(0, 960, [1, 60], [0, 5]) == [0, 5]
