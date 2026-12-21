from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QScrollArea, QSpinBox, QVBoxLayout, QWidget

from automaton_gui.framework.input.SpinWheelGuard import SpinWheelGuard


def _Wheel(widget: QWidget) -> None:
    center = QPointF(widget.rect().center())
    event = QWheelEvent(center, widget.mapToGlobal(center), QPoint(0, 0), QPoint(0, -120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(widget, event)


def test_TheWheelScrollsTheFormInsteadOfChangingTheNumber(qapp):
    guard = SpinWheelGuard()
    qapp.installEventFilter(guard)
    try:
        content = QWidget()
        column = QVBoxLayout(content)
        spin = QSpinBox()
        spin.setValue(5)
        column.addWidget(spin)
        column.addSpacing(2000)
        area = QScrollArea()
        area.setWidget(content)
        area.resize(200, 200)
        area.show()
        qapp.processEvents()
        assert area.verticalScrollBar().maximum() > 0
        _Wheel(spin)
        assert spin.value() == 5
        assert area.verticalScrollBar().value() > 0
        area.close()
    finally:
        qapp.removeEventFilter(guard)
