from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

from automaton_gui.theme.Palettes import HexOf
from automaton_gui.theme.Theme import theme

# ---- layout constants (edit these to restyle this widget) ----
BAR_HEIGHT = 8
MARK_OVERHANG = 3
MARK_WIDTH = 2

# RefillGauge: one flat bar of what each source puts toward the amount picked, in spending order
# (energy on hand, then each refill item). A tick marks the amount picked; whatever goes past it
# is drawn striped as the spare left over.


class RefillGauge(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._parts: list[tuple[int, QColor]] = []
        self._target = 0
        self.setFixedHeight(BAR_HEIGHT + (2 * MARK_OVERHANG))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def SetParts(self, parts: list[tuple[int, str]], target: int) -> None:
        self._parts = [(max(0, amount), QColor(color)) for amount, color in parts]
        self._target = target
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        palette = theme.palette
        bar = QRectF(0, MARK_OVERHANG, self.width(), BAR_HEIGHT)
        painter.fillRect(bar, QColor(HexOf(palette.surface2)))
        total = sum(amount for amount, _ in self._parts)
        scale = max(total, self._target, 1)
        left = 0.0
        for amount, color in self._parts:
            width = bar.width() * amount / scale
            self._PaintPart(painter, QRectF(left, bar.top(), width, bar.height()), color, bar.width() * self._target / scale)
            left += width
        markX = bar.width() * self._target / scale
        painter.fillRect(QRectF(min(markX, self.width() - MARK_WIDTH), 0, MARK_WIDTH, self.height()), QColor(HexOf(palette.text)))
        painter.end()

    # the part of a segment past the amount picked is the spare: striped, not solid
    @staticmethod
    def _PaintPart(painter: QPainter, rect: QRectF, color: QColor, markX: float) -> None:
        solidRight = min(rect.right(), max(rect.left(), markX))
        painter.fillRect(QRectF(rect.left(), rect.top(), solidRight - rect.left(), rect.height()), color)
        if rect.right() > solidRight:
            painter.fillRect(QRectF(solidRight, rect.top(), rect.right() - solidRight, rect.height()),
                             QBrush(color, Qt.BrushStyle.VerPattern))
