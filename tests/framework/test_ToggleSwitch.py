"""The settings forms show an on/off setting as a switch that fills its column and still works as a checkbox."""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from automaton_gui.framework.ToggleSwitch import ToggleSwitch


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
