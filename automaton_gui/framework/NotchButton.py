from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton, QWidget

from automaton_gui.framework.input.AccessKeys import KeyIndex, PaintsAccessKey
from automaton_gui.framework.input.KeyFocus import HasKeyFocus
from automaton_gui.theme import HexOf, Mix, theme
from automaton_gui.theme.Stylesheet import NOT_WORKING_RED, NOT_WORKING_TINT

NOTCH_PX = 18
# footer buttons (Save, Cancel) are much smaller than the macro menu's, so their notch is too
SMALL_NOTCH_PX = 12
HOVER_UNDERLINE_PX = 2
PRIMARY_FOCUS_PX = 2
TEXT_PAD_PX = 6
DISABLED_TEXT_MIX = 0.55
FOOTER_BUTTON_MIN_WIDTH = 96
FOOTER_BUTTON_MIN_HEIGHT = 32
# the access key of a button whose text does not contain it
KEY_BADGE_PX = 22
KEY_BADGE_FONT_SIZE = 11
NOT_WORKING_HOVER_TINT = 0.6


def _NotchPath(rect: QRectF, notch: int) -> QPainterPath:
    path = QPainterPath(QPointF(rect.left(), rect.top()))
    path.lineTo(rect.right() - notch, rect.top())
    path.lineTo(rect.right(), rect.top() + notch)
    path.lineTo(rect.right(), rect.bottom())
    path.lineTo(rect.left(), rect.bottom())
    path.closeSubpath()
    return path


class NotchButton(PaintsAccessKey, QPushButton):
    """A flat button with its top-right corner cut off, painted from the active
    palette. Hover (or focus by keyboard) lights the edge and a bottom line in the
    accent colour. A primary one is filled with the accent colour instead, and is
    the window's default (Enter) button."""

    # What it starts is not finished yet: the button is red
    notWorking = False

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

    def IsLit(self) -> bool:
        return self.isEnabled() and (self.underMouse() or self.isDown() or HasKeyFocus(self))

    def KeyBadgeCorner(self) -> QPointF:
        return QPointF(0, 0)

    def paintEvent(self, event: QPaintEvent) -> None:
        lit = self.IsLit()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        outline = _NotchPath(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), self._notch)
        if self._primary and self.isEnabled():
            textColor = self._PaintPrimary(painter, outline, lit)
        else:
            textColor = self._PaintPlain(painter, outline, lit)
        self._PaintText(painter, QColor(HexOf(textColor)))
        if KeyIndex(self.text(), self.accessKey) < 0:
            self._PaintKeyBadge(painter)
        painter.end()

    def _PaintText(self, painter: QPainter, color: QColor) -> None:
        painter.setPen(color)
        painter.setFont(self.font())
        textRect = QRectF(self.rect()).adjusted(TEXT_PAD_PX, 0, -TEXT_PAD_PX, 0)
        self.DrawLabel(painter, textRect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap)

    def _PaintKeyBadge(self, painter: QPainter) -> None:
        key = self.accessKey or self.fixedKey
        if not key:
            return
        corner = self.KeyBadgeCorner()
        badge = QRectF(corner.x(), corner.y(), KEY_BADGE_PX, KEY_BADGE_PX)
        painter.fillRect(badge, QColor(HexOf(theme.palette.accent)))
        font = QFont(self.font())
        font.setPointSize(KEY_BADGE_FONT_SIZE)
        font.setBold(True)
        font.setUnderline(bool(self.accessKey))
        painter.setFont(font)
        painter.setPen(QColor(HexOf(theme.palette.primaryFg)))
        painter.drawText(badge, int(Qt.AlignmentFlag.AlignCenter), key)

    def _PlainFill(self, lit: bool) -> int:
        if self.notWorking:
            return Mix(theme.palette.surface, NOT_WORKING_RED, NOT_WORKING_HOVER_TINT if lit else NOT_WORKING_TINT)
        return theme.palette.hover if lit else theme.palette.surface

    def _PlainEdge(self) -> int:
        return NOT_WORKING_RED if self.notWorking else theme.palette.border

    def _PaintPlain(self, painter: QPainter, outline: QPainterPath, lit: bool) -> int:
        palette = theme.palette
        accent = QColor(HexOf(palette.accent))
        painter.fillPath(outline, QColor(HexOf(self._PlainFill(lit))))
        painter.setPen(QPen(accent if lit else QColor(HexOf(self._PlainEdge())), 1))
        painter.drawPath(outline)
        if lit:
            painter.fillRect(QRectF(1, self.height() - 1 - HOVER_UNDERLINE_PX, self.width() - 2, HOVER_UNDERLINE_PX), accent)
        return palette.text if self.isEnabled() else Mix(palette.text, palette.bg, DISABLED_TEXT_MIX)

    def _PaintPrimary(self, painter: QPainter, outline: QPainterPath, lit: bool) -> int:
        palette = theme.palette
        fill = QColor(HexOf(palette.accentHi if lit else palette.accent))
        painter.fillPath(outline, fill)
        # on the accent fill the lit shade alone is too close to tell
        focused = HasKeyFocus(self)
        painter.setPen(QPen(QColor(HexOf(palette.text)), PRIMARY_FOCUS_PX) if focused else QPen(fill, 1))
        painter.drawPath(outline)
        return palette.primaryFg


def FooterButton(text: str, primary: bool = False) -> NotchButton:
    """Save, Cancel and the like at the bottom of a settings window."""
    button = NotchButton(text, notch=SMALL_NOTCH_PX, primary=primary)
    button.setMinimumSize(FOOTER_BUTTON_MIN_WIDTH, FOOTER_BUTTON_MIN_HEIGHT)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button
