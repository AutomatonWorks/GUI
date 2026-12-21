from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QComboBox, QScrollArea, QSpinBox, QVBoxLayout, QWidget

from automaton_gui.framework.input.WheelGuard import WheelGuard


def _Wheel(widget: QWidget) -> None:
    center = QPointF(widget.rect().center())
    event = QWheelEvent(center, widget.mapToGlobal(center), QPoint(0, 0), QPoint(0, -120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(widget, event)


def _Spin() -> QSpinBox:
    spin = QSpinBox()
    spin.setValue(5)
    return spin


def _Combo() -> QComboBox:
    combo = QComboBox()
    combo.addItems(["a", "b", "c"])
    return combo


def _Value(picker: QWidget) -> int:
    return picker.value() if isinstance(picker, QSpinBox) else picker.currentIndex()


@pytest.mark.parametrize("makePicker", [_Spin, _Combo])
def test_TheWheelScrollsTheFormInsteadOfChangingThePicker(qapp, makePicker):
    guard = WheelGuard()
    qapp.installEventFilter(guard)
    try:
        content = QWidget()
        column = QVBoxLayout(content)
        picker = makePicker()
        before = _Value(picker)
        column.addWidget(picker)
        column.addSpacing(2000)
        area = QScrollArea()
        area.setWidget(content)
        area.resize(200, 200)
        area.show()
        qapp.processEvents()
        _Wheel(picker)
        assert _Value(picker) == before
        assert area.verticalScrollBar().value() > 0
    finally:
        qapp.removeEventFilter(guard)
