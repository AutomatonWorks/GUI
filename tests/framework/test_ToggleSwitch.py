"""The settings forms show an on/off setting as a switch that fills its column and still works as a checkbox."""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from automaton_gui.framework.ToggleSwitch import ToggleSwitch
from automaton_gui.theme import Palettes, theme


@pytest.fixture
def switch(qapp):
    window = QWidget()
    column = QVBoxLayout(window)
    window.field = QLineEdit()
    toggle = ToggleSwitch({"common.on": "SI", "common.off": "NO"})
    column.addWidget(window.field)
    column.addWidget(toggle)
    window.resize(400, 120)
    window.show()
    qapp.processEvents()
    yield toggle
    window.close()


def _TextMiddle(switch, isOn: bool) -> float:
    """The middle of what is drawn between the two places the knob can be in."""
    switch.setChecked(isOn)
    image = switch.grab().toImage()
    ratio = image.width() / switch.width()
    row = [x for x in range(round(45 * ratio), image.width() - round(45 * ratio))
           if any(image.pixelColor(x, y) != image.pixelColor(round(45 * ratio), image.height() // 2)
                  for y in range(image.height() // 3, (2 * image.height()) // 3))]
    return (row[0] + row[-1]) / 2 / ratio


def test_TheTextStaysInTheMiddleWhenItIsSwitched(switch):
    switch._onText = switch._offText = "OO"
    off, on = _TextMiddle(switch, False), _TextMiddle(switch, True)
    assert off == on
    # the test font leaves uneven room around its letters
    assert off == pytest.approx(switch.width() / 2, abs=4)


def test_ItIsAsWideAsTheFieldAboveIt(switch):
    assert switch.width() == switch.window().field.width()


@pytest.mark.parametrize("side", ["left", "middle", "right"])
def test_AClickAnywhereSwitchesIt(switch, side):
    x = {"left": 3, "middle": switch.width() // 2, "right": switch.width() - 3}[side]
    seen = []
    switch.toggled.connect(seen.append)
    QTest.mouseClick(switch, Qt.MouseButton.LeftButton, pos=QPoint(x, switch.height() // 2))
    QTest.keyClick(switch, Qt.Key.Key_Space)
    assert seen == [True, False]


def test_ADisabledOneIgnoresClicks(switch):
    switch.setEnabled(False)
    QTest.mouseClick(switch, Qt.MouseButton.LeftButton)
    assert not switch.isChecked()


@pytest.mark.parametrize("pid", Palettes.AllIds())
def test_OnOffAndDisabledLookDifferentInEveryTheme(switch, pid):
    before = theme.mode
    try:
        theme.SetMode(pid)
        shots = []
        for isOn, isEnabled in ((False, True), (True, True), (True, False)):
            switch.setChecked(isOn)
            switch.setEnabled(isEnabled)
            shots.append(switch.grab().toImage())
        assert (shots[0] != shots[1]) and (shots[1] != shots[2])
    finally:
        theme.SetMode(before)
