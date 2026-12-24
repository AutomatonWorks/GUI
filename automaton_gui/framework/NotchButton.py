from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton, QWidget

from automaton_gui.theme import HexOf, Mix, theme

NOTCH_PX = 18
# footer buttons (Save, Cancel) are much smaller than the macro menu's, so their notch is too
SMALL_NOTCH_PX = 12
HOVER_UNDERLINE_PX = 2
TEXT_PAD_PX = 6
DISABLED_TEXT_MIX = 0.55
FOOTER_BUTTON_MIN_WIDTH = 96
FOOTER_BUTTON_MIN_HEIGHT = 32


def _NotchPath(rect: QRectF, notch: int) -> QPainterPath:
    path = QPainterPath(QPointF(rect.left(), rect.top()))
    path.lineTo(rect.right() - notch, rect.top())
    path.lineTo(rect.right(), rect.top() + notch)
    path.lineTo(rect.right(), rect.bottom())
    path.lineTo(rect.left(), rect.bottom())
    path.closeSubpath()
    return path


class NotchButton(QPushButton):
    """A flat button with its top-right corner cut off, painted from the active
    palette. Hover (or keyboard focus) lights the edge and a bottom line in the
    accent colour. A primary one is filled with the accent colour instead, and is
    the window's default (Enter) button."""

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        notch: int = NOTCH_PX,
        primary: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._notch = notch
        self._primary = primary
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        # a mouse click must not leave the accent edge behind; Tab still reaches it
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        if primary:
            self.setDefault(True)

    def paintEvent(self, event: QPaintEvent) -> None:
        lit = self.isEnabled() and (self.underMouse() or self.isDown() or self.hasFocus())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outline = _NotchPath(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self._notch)
        if self._primary and self.isEnabled():
            textColor = self._PaintPrimary(painter, outline, lit)
        else:
            textColor = self._PaintPlain(painter, outline, lit)
        self._PaintText(painter, QColor(HexOf(textColor)))
        painter.end()

    def _PaintText(self, painter: QPainter, color: QColor) -> None:
        painter.setPen(color)
        painter.setFont(self.font())
        textRect = QRectF(self.rect()).adjusted(TEXT_PAD_PX, 0, -TEXT_PAD_PX, 0)
        painter.drawText(textRect, int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), self.text())

    def _PaintPlain(self, painter: QPainter, outline: QPainterPath, lit: bool) -> int:
        palette = theme.palette
        accent = QColor(HexOf(palette.accent))
        painter.fillPath(outline, QColor(HexOf(palette.hover if lit else palette.surface)))
        painter.setPen(QPen(accent if lit else QColor(HexOf(palette.border)), 1))
        painter.drawPath(outline)
        if lit:
            painter.fillRect(QRectF(1, self.height() - 1 - HOVER_UNDERLINE_PX, self.width() - 2, HOVER_UNDERLINE_PX), accent)
        return palette.text if self.isEnabled() else Mix(palette.text, palette.bg, DISABLED_TEXT_MIX)

    def _PaintPrimary(self, painter: QPainter, outline: QPainterPath, lit: bool) -> int:
        palette = theme.palette
        fill = QColor(HexOf(palette.accentHi if lit else palette.accent))
        painter.fillPath(outline, fill)
        painter.setPen(QPen(fill, 1))
        painter.drawPath(outline)
        return palette.primaryFg


def FooterButton(text: str, primary: bool = False) -> NotchButton:
    """Save, Cancel and the like at the bottom of a settings window."""
    button = NotchButton(text, notch=SMALL_NOTCH_PX, primary=primary)
    button.setMinimumSize(FOOTER_BUTTON_MIN_WIDTH, FOOTER_BUTTON_MIN_HEIGHT)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button
