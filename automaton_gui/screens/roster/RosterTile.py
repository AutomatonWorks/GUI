from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetrics, QMouseEvent
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from automaton_gui.framework.Portrait import Portraits
from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.screens.settings.schema.SettingsSchema import RosterItem
from automaton_gui.screens.teams.TeamCard import MutedPortrait

TILE_WIDTH = 104
TILE_MARGINS = (2, 4, 2, 4)
TILE_SPACING = 4
PORTRAIT_PX = 64
NAME_FONT_SIZE = 9


class RosterTile(QWidget):
    """One character: portrait, checkbox and name. A click anywhere on it toggles it."""

    def __init__(self, item: RosterItem, parent: QWidget) -> None:
        super().__init__(parent)
        self.item = item
        self.setFixedWidth(TILE_WIDTH)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        column = QVBoxLayout(self)
        column.setContentsMargins(*TILE_MARGINS)
        column.setSpacing(TILE_SPACING)

        self._art = QLabel()
        self._art.setFixedHeight(PORTRAIT_PX)
        self._art.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._portrait = Portraits([item.image], PORTRAIT_PX)
        self._muted = MutedPortrait(self._portrait) if (self._portrait is not None) else None
        column.addWidget(self._art)

        self.box = QCheckBox()
        self.box.setAccessibleName(item.name)
        self._name = QLabel(item.name)
        self._name.setWordWrap(True)
        ApplyFont(self._name, NAME_FONT_SIZE)
        self._FitName()
        row = QHBoxLayout()
        row.setSpacing(TILE_SPACING)
        row.addStretch(1)
        row.addWidget(self.box)
        row.addWidget(self._name)
        row.addStretch(1)
        column.addLayout(row)
        column.addStretch(1)

        self.box.toggled.connect(self._ShowState)
        self._ShowState(False)

    # A wrapped label does not reserve its second line by itself, and would climb over the portrait
    def _FitName(self) -> None:
        sideMargins = TILE_MARGINS[0] + TILE_MARGINS[2]
        room = TILE_WIDTH - sideMargins - self.box.sizeHint().width() - TILE_SPACING
        textWidth = QFontMetrics(self._name.font()).horizontalAdvance(self.item.name) + 2
        width = min(textWidth, room)
        self._name.setFixedSize(width, self._name.heightForWidth(width))

    def _ShowState(self, on: bool) -> None:
        self._name.setEnabled(on)
        if self._portrait is not None:
            self._art.setPixmap(self._portrait if on else self._muted)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.box.toggle()
