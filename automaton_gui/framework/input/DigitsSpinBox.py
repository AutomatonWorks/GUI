from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QValidator
from PySide6.QtWidgets import QSpinBox, QWidget

from automaton_gui.framework.input.DigitsValidator import DIGITS
from automaton_gui.framework.input.LeadingZeros import DropLeadingZeros


class DigitsSpinBox(QSpinBox):
    """A spin box that takes digits only. `changed` also fires for a text that is no value yet: check hasAcceptableInput()."""

    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        DropLeadingZeros(self.lineEdit())
        self.valueChanged.connect(lambda _value: self.changed.emit())
        self.lineEdit().textEdited.connect(lambda _text: self.changed.emit())
        self.editingFinished.connect(self.changed)

    def validate(self, text: str, position: int):
        if DIGITS.fullmatch(text.strip()) is None:
            return QValidator.State.Invalid, text, position
        return super().validate(text, position)

    # Qt would put the previous value back and the window's Enter would then start with it
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)) and (not self.hasAcceptableInput()):
            event.ignore()
            return
        super().keyPressEvent(event)

    # Stepping from an unfinished text can land on the value it already had, which emits nothing
    def stepBy(self, steps: int) -> None:
        super().stepBy(steps)
        self.changed.emit()
