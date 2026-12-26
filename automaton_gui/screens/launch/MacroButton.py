from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QPainter, QPaintEvent, QPolygonF, QRegion
from PySide6.QtWidgets import QApplication

from automaton_gui.framework.NotchButton import KEY_BADGE_PX, NotchButton
from automaton_gui.framework.Portrait import FRAME_SLOPE
from automaton_gui.screens.launch.TeamHover import HoverStyle, TeamArt

SPREAD_MS = 180
# keeps the smoothed edges of the art and the hover drawing inside the mask
MASK_PAD_PX = 2


class MacroButton(NotchButton):
    """A macro button that distinguishes single- from double-click. QPushButton
    fires `clicked` on the first release of a double-click, so a naive wiring
    would emit BOTH the single and the double action. A short timer (the OS
    double-click interval) holds the single-click action; an arriving double
    cancels it - so exactly one of singleClicked / doubleClicked fires."""

    singleClicked = Signal()
    doubleClicked = Signal()

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(QApplication.doubleClickInterval())
        self._timer.timeout.connect(self.singleClicked.emit)
        self.clicked.connect(self._timer.start)

    def mouseDoubleClickEvent(self, event) -> None:
        super().mouseDoubleClickEvent(event)
        self._timer.stop()
        self.doubleClicked.emit()


class TeamButton(MacroButton):
    """A team's portraits as the button itself, with a drawing around them on hover. The text is the accessible name."""

    def __init__(self, text: str, art: TeamArt, style: HoverStyle) -> None:
        super().__init__(text)
        self._art = art
        self._style = style
        self._spread = QVariantAnimation(self)
        self._spread.setStartValue(0.0)
        self._spread.setEndValue(float(style.spread))
        self._spread.setDuration(SPREAD_MS)
        self._spread.valueChanged.connect(lambda _value: self.update())
        self.setFixedSize(art.strip.width() + (2 * style.sides), style.above + art.height + style.below)
        # only the leaning strip takes the mouse, not the empty corners beside it
        self.setMask(self._LeaningRegion())
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    # its text is never painted
    def AccessText(self) -> str:
        return ""

    def KeyBadgeCorner(self) -> QPointF:
        return QPointF((self._art.strip.width() - KEY_BADGE_PX) / 2, self._art.height - KEY_BADGE_PX)

    def _LeaningRegion(self) -> QRegion:
        topLeft = -(self._style.above * FRAME_SLOPE) - MASK_PAD_PX
        lean = self.height() * FRAME_SLOPE
        width = self._art.base + (2 * (self._style.sides + MASK_PAD_PX))
        shape = QPolygonF([QPointF(topLeft, 0), QPointF(topLeft + width, 0),
                           QPointF(topLeft + width + lean, self.height()), QPointF(topLeft + lean, self.height())])
        return QRegion(shape.toPolygon())

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._SlidePortraits()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        self._SlidePortraits()

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self._SlidePortraits()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self._SlidePortraits()

    def _SlidePortraits(self) -> None:
        apart = self.IsLit()
        if self._spread.currentValue() == (float(self._style.spread) if apart else 0.0):
            return
        self._spread.setDirection(QVariantAnimation.Direction.Forward if apart else QVariantAnimation.Direction.Backward)
        if self._spread.state() != QVariantAnimation.State.Running:
            self._spread.start()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(self._style.sides, self._style.above)
        self._PaintPortraits(painter)
        if self.IsLit():
            self._style.paint(painter, self._art)
        self._PaintKeyBadge(painter)
        painter.end()

    def _PaintPortraits(self, painter: QPainter) -> None:
        apart = self._spread.currentValue()
        if apart == 0:
            painter.drawPixmap(0, 0, self._art.strip)
            return
        for index, portrait in enumerate(self._art.portraits):
            shift = (index - self._art.middle) * apart
            painter.drawPixmap(QPointF((index * self._art.step) + shift, 0), portrait)
