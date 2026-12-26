from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QCheckBox, QSizePolicy

from automaton_gui.framework.input.KeyFocus import HasKeyFocus
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.I18n import T
from automaton_gui.theme import HexOf, Mix, theme

SWITCH_HEIGHT = 32
# leaves the centred text clear of the knob on either side
SWITCH_MIN_WIDTH = 120
KNOB_WIDTH = 36
KNOB_GAP = 4
TEXT_FONT_SIZE = 9
DISABLED_MIX = 0.55


class ToggleSwitch(QCheckBox):
    """A checkbox drawn as an ON/OFF switch as wide as the fields around it; a click anywhere on it switches it."""

    def __init__(self, strings: dict | None = None) -> None:
        super().__init__()
        self._onText = T(strings, "common.on", "ON")
        self._offText = T(strings, "common.off", "OFF")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def sizeHint(self) -> QSize:
        return QSize(SWITCH_MIN_WIDTH, SWITCH_HEIGHT)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    # a plain checkbox only takes clicks on its box
    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:
        isOn = self.isChecked()
        palette = theme.palette
        track = palette.accent if isOn else palette.surface2
        border = palette.accent if isOn else palette.border
        text = palette.primaryFg if isOn else palette.text
        # on a dark theme the surface colour would not stand out from the track
        knob = palette.primaryFg if isOn else (palette.subtle if palette.dark else palette.surface)
        if not self.isEnabled():
            track, border, text, knob = (Mix(color, palette.bg, DISABLED_MIX) for color in (track, border, text, knob))
        elif self.underMouse():
            track = palette.accentHi if isOn else palette.hover
            border = palette.accentHi if isOn else palette.border

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._PaintBox(painter, QRectF(self.rect()), track, border)
        painter.setPen(QColor(HexOf(text)))
        painter.setFont(self._TextFont())
        # centred on the whole switch, so it stays put when the knob changes sides
        painter.drawText(self.rect(), int(Qt.AlignmentFlag.AlignCenter), self._onText if isOn else self._offText)
        knobLeft = (self.width() - KNOB_WIDTH - KNOB_GAP) if isOn else KNOB_GAP
        self._PaintBox(painter, QRectF(knobLeft, KNOB_GAP, KNOB_WIDTH, self.height() - (2 * KNOB_GAP)), knob,
                       knob if isOn else border)
        if HasKeyFocus(self):
            self._PaintFocus(painter)
        painter.end()

    def _TextFont(self) -> QFont:
        font = QFont(self.font())
        font.setPointSize(TEXT_FONT_SIZE)
        font.setBold(True)
        return font

    @staticmethod
    def _PaintBox(painter: QPainter, box: QRectF, fill: int, border: int) -> None:
        painter.setPen(QPen(QColor(HexOf(border)), 1))
        painter.setBrush(QColor(HexOf(fill)))
        painter.drawRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), gc.CHROME_INPUT_RADIUS, gc.CHROME_INPUT_RADIUS)

    def _PaintFocus(self, painter: QPainter) -> None:
        inset = gc.CHROME_FOCUS_WIDTH / 2
        painter.setPen(QPen(QColor(HexOf(theme.palette.text)), gc.CHROME_FOCUS_WIDTH))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(inset, inset, -inset, -inset),
                                gc.CHROME_INPUT_RADIUS, gc.CHROME_INPUT_RADIUS)
