"""What a team button draws around its portraits while hovered: one entry of HOVER_STYLES per choice in the settings.
Everything is drawn from the top left corner of the portraits, and `progress` goes from 0 to 1 as it slides in."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen, QPixmap, QPolygonF

from automaton_gui.config.SharedKeys import TEAM_HOVER_DEFAULT
from automaton_gui.framework.Portrait import FRAME_SLOPE, GAP_PX
from automaton_gui.theme import HexOf, theme

BAR_PX = 4
BAR_GAP_PX = 4
SLASH_PX = 4
SLASH_GAP_PX = 6
SPREAD_PX = 8
NAME_PLATE_PX = 22
NAME_FONT_SIZE = 10
NAME_FONT_MIN_SIZE = 6
NAME_PAD_PX = 6
CORNER_GAP_PX = 6
CORNER_ARM_PX = 22
CORNER_LINE_PX = 3


@dataclass(frozen=True)
class TeamArt:
    strip: QPixmap
    portraits: tuple[QPixmap, ...]
    name: str

    @property
    def height(self) -> int:
        return self.strip.height()

    @property
    def base(self) -> float:
        """The strip's width along one row, without its lean."""
        return self.strip.width() - (self.height * FRAME_SLOPE)

    @property
    def step(self) -> float:
        return (self.base + GAP_PX) / len(self.portraits)


@dataclass(frozen=True)
class HoverStyle:
    sides: int  # room it needs around the portraits
    above: int
    below: int
    paint: Callable[[QPainter, TeamArt, float], None]


def _Accent() -> QColor:
    return QColor(HexOf(theme.palette.accent))


def _Slab(painter: QPainter, x: float, y: float, width: float, height: float) -> QPolygonF:
    """Fills a bar with the portraits' lean; `x` counts from the strip's left edge at that height."""
    left = x + (y * FRAME_SLOPE)
    bottomLeft = left + (height * FRAME_SLOPE)
    shape = QPolygonF([QPointF(left, y), QPointF(left + width, y),
                       QPointF(bottomLeft + width, y + height), QPointF(bottomLeft, y + height)])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_Accent())
    painter.drawPolygon(shape)
    return shape


def _Underline(painter: QPainter, art: TeamArt, progress: float) -> None:
    painter.drawPixmap(0, 0, art.strip)
    _Slab(painter, 0, art.height + BAR_GAP_PX, art.base * progress, BAR_PX)


def _Bars(painter: QPainter, art: TeamArt, progress: float) -> None:
    painter.drawPixmap(0, 0, art.strip)
    for index in range(len(art.portraits)):
        # one after another
        filled = min(1.0, max(0.0, (progress * len(art.portraits)) - index))
        if filled > 0:
            _Slab(painter, index * art.step, art.height + BAR_GAP_PX, (art.step - GAP_PX) * filled, BAR_PX)


def _Slashes(painter: QPainter, art: TeamArt, progress: float) -> None:
    painter.drawPixmap(0, 0, art.strip)
    length = art.height * progress
    _Slab(painter, -(SLASH_GAP_PX + SLASH_PX), art.height - length, SLASH_PX, length)
    _Slab(painter, art.base + SLASH_GAP_PX, 0, SLASH_PX, length)


def _Spread(painter: QPainter, art: TeamArt, progress: float) -> None:
    middle = (len(art.portraits) - 1) / 2
    for index, portrait in enumerate(art.portraits):
        painter.drawPixmap(QPointF((index * art.step) + ((index - middle) * SPREAD_PX * progress), 0), portrait)
    reach = middle * SPREAD_PX
    _Slab(painter, -reach, art.height + BAR_GAP_PX, (art.base + (2 * reach)) * progress, BAR_PX)


def _NamePlate(painter: QPainter, art: TeamArt, progress: float) -> None:
    painter.drawPixmap(0, 0, art.strip)
    top = art.height + BAR_GAP_PX
    plate = _Slab(painter, 0, top, art.base * progress, NAME_PLATE_PX)
    painter.setFont(_FittingFont(art.name, art.base - (2 * NAME_PAD_PX)))
    painter.setPen(QColor(HexOf(theme.palette.primaryFg)))
    middleLean = (top + (NAME_PLATE_PX / 2)) * FRAME_SLOPE
    painter.setClipRect(plate.boundingRect())
    painter.drawText(QRectF(middleLean, top, art.base, NAME_PLATE_PX), Qt.AlignmentFlag.AlignCenter, art.name)
    painter.setClipping(False)


def _FittingFont(text: str, width: float) -> QFont:
    font = QFont()
    font.setBold(True)
    size = NAME_FONT_SIZE
    font.setPointSize(size)
    while (size > NAME_FONT_MIN_SIZE) and (QFontMetricsF(font).horizontalAdvance(text) > width):
        size -= 1
        font.setPointSize(size)
    return font


def _Corners(painter: QPainter, art: TeamArt, progress: float) -> None:
    painter.drawPixmap(0, 0, art.strip)
    painter.setPen(QPen(_Accent(), CORNER_LINE_PX, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    arm = CORNER_ARM_PX * progress
    top = -CORNER_GAP_PX
    left = top + (top * FRAME_SLOPE)
    bottom = art.height + CORNER_GAP_PX
    right = art.base + CORNER_GAP_PX + (bottom * FRAME_SLOPE)
    painter.drawPolyline(QPolygonF([QPointF(left + (arm * FRAME_SLOPE), top + arm), QPointF(left, top), QPointF(left + arm, top)]))
    painter.drawPolyline(QPolygonF([QPointF(right - (arm * FRAME_SLOPE), bottom - arm), QPointF(right, bottom),
                                    QPointF(right - arm, bottom)]))


HOVER_STYLES: dict[str, HoverStyle] = {
    "underline": HoverStyle(3, 0, BAR_GAP_PX + BAR_PX, _Underline),
    "bars": HoverStyle(3, 0, BAR_GAP_PX + BAR_PX, _Bars),
    "slashes": HoverStyle(SLASH_GAP_PX + SLASH_PX + 1, 0, 0, _Slashes),
    "spread": HoverStyle(SPREAD_PX + 3, 0, BAR_GAP_PX + BAR_PX, _Spread),
    "name_plate": HoverStyle(8, 0, BAR_GAP_PX + NAME_PLATE_PX, _NamePlate),
    "corners": HoverStyle(10, 8, 8, _Corners),
}


def HoverStyleOf(styleId: str) -> HoverStyle:
    return HOVER_STYLES.get(styleId, HOVER_STYLES[TEAM_HOVER_DEFAULT])
