import pytest
from PySide6.QtTest import QTest

from automaton_gui.preview.Fakes import FAKE_STAGES, FAKE_TYPES
from automaton_gui.screens.battery.Refill import RefillGUI
from automaton_gui.screens.stages.StageModel import StageDefaults
from automaton_gui.screens.stages.StageSelect import StageSelectGUI

TYPED = [("0999", "999"), ("0", "0"), ("000", "0"), ("100", "100")]


def _Refill(onHand=40):
    return RefillGUI({"onHand": onHand, "target": 300, "runCost": 10,
                      "items": [{"key": "fuel", "label": "Fuel", "unit": 60, "owned": 2000}]}, lambda result: None)


@pytest.mark.parametrize("typed, shown", TYPED)
def test_RefillFieldsDropLeadingZeros(qapp, typed, shown):
    window = _Refill()
    for spin in (window._targetSpin, window._onHand, window._spins[0]):
        spin.selectAll()
        QTest.keyClicks(spin, typed)
        assert spin.text() == shown
    assert window._onHand.value() == int(shown)


def test_AnUnreadAmountDropsLeadingZeros(qapp):
    window = _Refill(onHand=None)
    QTest.keyClicks(window._onHand, "0999")
    assert window._onHand.value() == 999


@pytest.mark.parametrize("typed, shown", [*TYPED, ("09999", "9999")])
def test_ThePickerAmountDropsLeadingZeros(qapp, typed, shown):
    window = StageSelectGUI(FAKE_TYPES, FAKE_STAGES, StageDefaults(FAKE_TYPES[0].id, 1, 160))
    window._amount.selectAll()
    QTest.keyClicks(window._amount, typed)
    assert window._amount.text() == shown


def test_AZeroTypedInFrontKeepsTheCursorThere(qapp):
    window = _Refill()
    field = window._targetSpin.lineEdit()
    field.setCursorPosition(0)
    QTest.keyClicks(window._targetSpin, "0")
    assert (field.text(), field.cursorPosition()) == ("300", 0)
