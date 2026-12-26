"""What a team button draws around its portraits while hovered: one entry of HOVER_STYLES per choice in the settings.
Everything is drawn from the top left corner of the portraits."""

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

    @property
    def middle(self) -> float:
        """The place in the row that stays still when the portraits slide apart."""
        return (len(self.portraits) - 1) / 2


@dataclass(frozen=True)
class HoverStyle:
    sides: int  # room it needs around the portraits
    above: int
    below: int
    paint: Callable[[QPainter, TeamArt], None]
    spread: int = 0  # how far the portraits slide apart


def _Accent() -> QColor:
    return QColor(HexOf(theme.palette.accent))


def _Slab(painter: QPainter, x: float, y: float, width: float, height: float) -> None:
    """Fills a bar with the portraits' lean; `x` counts from the strip's left edge at that height."""
    left = x + (y * FRAME_SLOPE)
    bottomLeft = left + (height * FRAME_SLOPE)
    shape = QPolygonF([QPointF(left, y), QPointF(left + width, y),
                       QPointF(bottomLeft + width, y + height), QPointF(bottomLeft, y + height)])
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_Accent())
    painter.drawPolygon(shape)


def _Underline(painter: QPainter, art: TeamArt) -> None:
    _Slab(painter, 0, art.height + BAR_GAP_PX, art.base, BAR_PX)


def _Bars(painter: QPainter, art: TeamArt) -> None:
    for index in range(len(art.portraits)):
        _Slab(painter, index * art.step, art.height + BAR_GAP_PX, art.step - GAP_PX, BAR_PX)


def _Slashes(painter: QPainter, art: TeamArt) -> None:
    _Slab(painter, -(SLASH_GAP_PX + SLASH_PX), 0, SLASH_PX, art.height)
    _Slab(painter, art.base + SLASH_GAP_PX, 0, SLASH_PX, art.height)


def _WideUnderline(painter: QPainter, art: TeamArt) -> None:
    reach = SPREAD_PX * art.middle
    _Slab(painter, -reach, art.height + BAR_GAP_PX, art.base + (2 * reach), BAR_PX)


def _NamePlate(painter: QPainter, art: TeamArt) -> None:
    top = art.height + BAR_GAP_PX
    _Slab(painter, 0, top, art.base, NAME_PLATE_PX)
    painter.setFont(_FittingFont(art.name, art.base - (2 * NAME_PAD_PX)))
    painter.setPen(QColor(HexOf(theme.palette.primaryFg)))
    middleLean = (top + (NAME_PLATE_PX / 2)) * FRAME_SLOPE
    painter.drawText(QRectF(middleLean, top, art.base, NAME_PLATE_PX), Qt.AlignmentFlag.AlignCenter, art.name)


def _FittingFont(text: str, width: float) -> QFont:
    font = QFont()
    font.setBold(True)
    size = NAME_FONT_SIZE
    font.setPointSize(size)
    while (size > NAME_FONT_MIN_SIZE) and (QFontMetricsF(font).horizontalAdvance(text) > width):
        size -= 1
        font.setPointSize(size)
    return font


def _Corners(painter: QPainter, art: TeamArt) -> None:
    painter.setPen(QPen(_Accent(), CORNER_LINE_PX, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.MiterJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    arm = CORNER_ARM_PX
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
    "spread": HoverStyle(SPREAD_PX + 3, 0, BAR_GAP_PX + BAR_PX, _WideUnderline, SPREAD_PX),
    "name_plate": HoverStyle(8, 0, BAR_GAP_PX + NAME_PLATE_PX, _NamePlate),
    "corners": HoverStyle(10, 8, 8, _Corners),
}


def HoverStyleOf(styleId: str) -> HoverStyle:
    return HOVER_STYLES.get(styleId, HOVER_STYLES[TEAM_HOVER_DEFAULT])
