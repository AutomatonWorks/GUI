"""What the picker's amount and the refill window's fields do with symbols, half-typed numbers and pasted text."""

import pytest
from PySide6.QtCore import QLocale, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from automaton_gui.preview.Fakes import FAKE_STAGES, FAKE_TYPES
from automaton_gui.screens.battery.Refill import RefillGUI
from automaton_gui.screens.stages.StageModel import COUNT, StageDefaults
from automaton_gui.screens.stages.StageSelect import StageSelectGUI

TYPED = [("1.00", "100"), ("+99", "99"), ("-5", "5"), ("9 9", "99"), ("+", ""), (".", ""), ("abc", ""), ("99999", "9999")]


@pytest.fixture(autouse=True)
def germanNumbers():
    """German numbers have a dot between the thousands."""
    previous = QLocale()
    QLocale.setDefault(QLocale("de_DE"))
    yield
    QLocale.setDefault(previous)


def _Picker():
    return StageSelectGUI(FAKE_TYPES, FAKE_STAGES, StageDefaults(FAKE_TYPES[0].id, 1, 160))


def _Refill(results=None, onHand=40, **extra):
    data = {"onHand": onHand, "target": 480, "runCost": 40,
            "items": [{"key": "reserved", "label": "Reserved", "unit": 1, "owned": 19},
                      {"key": "fuel", "label": "Fuel", "unit": 60, "owned": 225}], **extra}
    return RefillGUI(data, (results if (results is not None) else []).append)


def _Retype(spin, text):
    spin.selectAll()
    QTest.keyClick(spin, Qt.Key.Key_Delete)
    QTest.keyClicks(spin, text)


@pytest.mark.parametrize("typed, shown", TYPED)
def test_ThePickerAmountTakesDigitsOnly(qapp, typed, shown):
    amount = _Picker()._amount
    amount.clear()
    QTest.keyClicks(amount, typed)
    assert amount.text() == shown


@pytest.mark.parametrize("pasted, shown", [("09999", "9999"), ("0039", "39"), ("1.000", ""), ("99999", "")])
def test_PastedAmounts(qapp, pasted, shown):
    amount = _Picker()._amount
    amount.clear()
    QLineEdit.insert(amount, pasted)
    assert amount.text() == shown


def test_ARunCountKeepsItsLimit(qapp):
    window = _Picker()
    countType = next(stageType for stageType in FAKE_TYPES if stageType.unit == COUNT)
    window._SelectTypeById(countType.id)
    window._amount.clear()
    QTest.keyClicks(window._amount, str(countType.maxAmount + 1))
    assert int(window._amount.text() or 0) <= countType.maxAmount


@pytest.mark.parametrize("typed, shown", [("1.00", "100"), ("+99", "99"), ("-1", "1"), ("+", ""), ("abc", "")])
def test_TheRefillFieldsTakeDigitsOnly(qapp, typed, shown):
    window = _Refill()
    for spin in (window._targetSpin, window._onHand, window._spins[1]):
        _Retype(spin, typed)
        assert spin.text() == shown


@pytest.mark.parametrize("typed", ["", "9"])
def test_AnUnfinishedTargetNeverStartsWithTheOldOne(qapp, typed):
    results = []
    window = _Refill(results)
    _Retype(window._targetSpin, typed)
    assert not window._okButton.isEnabled()
    QTest.keyClick(window._targetSpin, Qt.Key.Key_Return)
    window.OnEnter()
    assert (results, window._targetSpin.text()) == ([], typed)


def test_AClearedFieldBlocksTheStartUntilItIsFilled(qapp):
    window = _Refill()
    for spin in (window._onHand, *window._spins):
        previous = str(spin.value())
        _Retype(spin, "")
        assert not window._okButton.isEnabled()
        _Retype(spin, previous)
        assert window._okButton.isEnabled()


def test_SteppingAnUnfinishedTargetAllowsTheStartAgain(qapp):
    window = _Refill(target=40)
    _Retype(window._targetSpin, "40")
    _Retype(window._targetSpin, "")
    window._targetSpin.stepDown()
    assert (window._targetSpin.text(), window._okButton.isEnabled()) == ("40", True)


def test_WholeRunsCountOnlyWhatTheRunSpends(qapp):
    results = []
    window = _Refill(results, wholeRuns=1)
    _Retype(window._targetSpin, "519")
    assert "59" in window._verdict.text()
    window.OnEnter()
    assert results[0]["target"] == 480


def test_WithoutWholeRunsTheTargetStaysAsTyped(qapp):
    results = []
    window = _Refill(results)
    _Retype(window._targetSpin, "519")
    window.OnEnter()
    assert results[0]["target"] == 519


def test_TheTargetIsCapped(qapp):
    window = _Refill(target=60, runCost=30, targetMax=90)
    _Retype(window._targetSpin, "120")
    assert window._targetSpin.text() == "12"
    _Retype(window._targetSpin, "90")
    window._targetSpin.stepUp()
    assert window._targetSpin.value() == 90


@pytest.mark.parametrize("onHand", [40, None])
def test_TheEnergyOnHandIsCapped(qapp, onHand):
    window = _Refill(onHand=onHand, onHandMax=300)
    _Retype(window._onHand, "999")
    assert window._onHand.value() == 99
    _Retype(window._onHand, "300")
    assert window._onHand.value() == 300
