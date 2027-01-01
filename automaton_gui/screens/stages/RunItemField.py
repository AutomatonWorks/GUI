from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from automaton_gui.framework.input.DigitsValidator import DigitsValidator
from automaton_gui.framework.input.LeadingZeros import DropLeadingZeros
from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.screens.stages.StageModel import RunItem, StageType
from automaton_gui.screens.teams.TeamPicker import CaptionLabel

# The amounts of a game with a run item: the energy and the item share one row, field, buttons, a gap, and
# the same again.

STEPPER_FONT_SIZE = 18
COMPACT_FIELD_WIDTH = 76
COMPACT_BUTTON_WIDTH = 30
COMPACT_BUTTON_GAP = 4
COMPACT_FIELDS_GAP = 10
COMPACT_ROW_WIDTH = (2 * (COMPACT_FIELD_WIDTH + COMPACT_BUTTON_GAP + COMPACT_BUTTON_WIDTH)) + COMPACT_FIELDS_GAP


def StepButtons(width: int, height: int, step: Callable[[int], None]) -> QWidget:
    """+ over -, each `width` x `height`; `step` gets 1 or -1."""
    stepper = QWidget()
    buttons = QVBoxLayout(stepper)
    buttons.setContentsMargins(0, 0, 0, 0)
    buttons.setSpacing(0)
    for text, direction in (("+", 1), ("-", -1)):
        button = QPushButton(text)
        button.setFixedSize(width, height)
        if width <= COMPACT_BUTTON_WIDTH:
            # the theme's padding would leave the sign no room
            button.setStyleSheet("padding: 0;")
        button.setAutoRepeat(True)
        ApplyFont(button, STEPPER_FONT_SIZE, bold=True)
        button.clicked.connect(lambda _c=False, d=direction: step(d))
        buttons.addWidget(button)
    return stepper


def RunItemOf(types: list[StageType]) -> RunItem | None:
    """The run item the picker needs a field for; a type without one hides the field."""
    return next((stageType.runItem for stageType in types if stageType.runItem is not None), None)


class RunItemField(QWidget):
    """How many runs an item pays for: caption, field and stepper, 0 to the item's maximum."""

    changed = Signal()

    def __init__(self, item: RunItem, height: int, fontSize: int, captionSpacing: int) -> None:
        super().__init__()
        self._maxCount = item.maxCount
        # a type without the item hides it, and the columns must not move for that
        policy = self.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.setSizePolicy(policy)
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(captionSpacing)
        caption = CaptionLabel(item.label)
        column.addWidget(caption)
        self.field = QLineEdit(str(item.count))
        self.field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.field.setValidator(DigitsValidator(0, item.maxCount, self.field))
        ApplyFont(self.field, fontSize)
        self.field.setFixedSize(COMPACT_FIELD_WIDTH, height)
        DropLeadingZeros(self.field)
        self.field.textChanged.connect(lambda _text: self.changed.emit())
        caption.setBuddy(self.field)
        row = QHBoxLayout()
        row.setSpacing(COMPACT_BUTTON_GAP)
        row.addWidget(self.field)
        self.stepper = StepButtons(COMPACT_BUTTON_WIDTH, height // 2, self._Step)
        row.addWidget(self.stepper)
        column.addLayout(row)

    def Value(self) -> int:
        return int(self.field.text() or 0)

    def SetValue(self, count: int) -> None:
        self.field.setText(str(max(0, min(self._maxCount, count))))

    def _Step(self, direction: int) -> None:
        self.SetValue(self.Value() + direction)
