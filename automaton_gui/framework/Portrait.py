from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap

# The leaning frame the game cuts its vertical character art to, in the art's own pixels
ART_HEIGHT = 250
FRAME_WIDTH = 184.5
FRAME_LEAN = 71.5
FRAME_SLOPE = FRAME_LEAN / ART_HEIGHT
CORNER_WIDTH = 14.5
CORNER_HEIGHT = 19
CORNER_LEAN = FRAME_LEAN * CORNER_HEIGHT / ART_HEIGHT

BORDER_PX = 1.5
BORDER_COLOR = QColor(0, 0, 0)
# Behind the see-through parts of the art; translucent so that it suits light and dark themes
BACKING_COLOR = QColor(128, 128, 128, 72)
GAP_PX = 4


def _FramePath(left: float, scale: float) -> QPainterPath:
    def Point(x: float, y: float) -> QPointF:
        return QPointF(left + (x * scale), (BORDER_PX / 2) + (y * scale))

    path = QPainterPath(Point(0, 0))
    path.lineTo(Point(FRAME_WIDTH - CORNER_WIDTH, 0))
    path.quadTo(Point(FRAME_WIDTH, 0), Point(FRAME_WIDTH + CORNER_LEAN, CORNER_HEIGHT))
    path.lineTo(Point(FRAME_WIDTH + FRAME_LEAN, ART_HEIGHT))
    path.lineTo(Point(FRAME_LEAN + CORNER_WIDTH, ART_HEIGHT))
    path.quadTo(Point(FRAME_LEAN, ART_HEIGHT), Point(FRAME_LEAN - CORNER_LEAN, ART_HEIGHT - CORNER_HEIGHT))
    path.closeSubpath()
    return path


def _Scale(height: int) -> float:
    return (height - BORDER_PX) / ART_HEIGHT


def PortraitsWidth(count: int, height: int) -> int:
    """The width of `count` portraits of that height side by side."""
    frames = ((count * FRAME_WIDTH) + FRAME_LEAN) * _Scale(height)
    return round(frames + ((count - 1) * GAP_PX) + BORDER_PX)


def FittingPortraitPx(width: int, count: int, largest: int) -> int:
    """The height at which `count` portraits fill that width, up to `largest`."""
    height = largest
    while PortraitsWidth(count, height) > width:
        height -= 1
    return height


def Portraits(paths: Iterable[str], height: int) -> QPixmap | None:
    """The characters' vertical art in one row, each leaning into the next; None when no image loads."""
    loaded = [pixmap for pixmap in (QPixmap(path) for path in paths) if not pixmap.isNull()]
    if not loaded:
        return None
    scale = _Scale(height)
    out = QPixmap(PortraitsWidth(len(loaded), height), height)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    for index, art in enumerate(loaded):
        left = (BORDER_PX / 2) + (index * ((FRAME_WIDTH * scale) + GAP_PX))
        frame = _FramePath(left, scale)
        painter.setClipPath(frame)
        painter.fillPath(frame, BACKING_COLOR)
        painter.drawPixmap(QPointF(left, 0), art.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation))
        painter.setClipping(False)
        painter.setPen(QPen(BORDER_COLOR, BORDER_PX, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(frame)
    painter.end()
    return out
