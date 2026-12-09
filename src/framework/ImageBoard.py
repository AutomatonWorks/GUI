from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

# ---- layout constants (edit these to restyle the board) ----
# the board's height is the picture's at this width, so the window can size itself from the hint
PREFERRED_WIDTH = 720
# share of the board's width each placed field takes, so neighbouring spots never overlap
FIELD_WIDTH_SHARE = 0.14


@dataclass
class _Spot:
    widget: QWidget
    x: float
    y: float


class ImageBoard(QWidget):
    """A picture with widgets centred on spots of it. The picture spans the board's width and keeps
    its bottom edge on the board's, so a board wider than PREFERRED_WIDTH crops the picture's top."""

    def __init__(self, pixmap: QPixmap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = pixmap
        self._spots: list[_Spot] = []
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self._ImageHeight(PREFERRED_WIDTH))

    def Place(self, widget: QWidget, x: float, y: float) -> None:
        """Centres `widget` on (x, y), fractions of the picture's width and height."""
        widget.setParent(self)
        self._spots.append(_Spot(widget, x, y))
        self.updateGeometry()

    def sizeHint(self) -> QSize:
        return QSize(PREFERRED_WIDTH, self.height())

    def minimumSizeHint(self) -> QSize:
        fieldWidth = max((spot.widget.minimumSizeHint().width() for spot in self._spots), default=0)
        return QSize(round(fieldWidth / FIELD_WIDTH_SHARE), self.height())

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipRect(self.rect())
        painter.drawPixmap(QRect(0, self._ImageTop(), self.width(), self._ImageHeight(self.width())), self._pixmap)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._LayoutSpots()

    def _ImageHeight(self, width: int) -> int:
        if self._pixmap.isNull():
            return 0
        return round((width * self._pixmap.height()) / self._pixmap.width())

    def _ImageTop(self) -> int:
        return self.height() - self._ImageHeight(self.width())

    def _LayoutSpots(self) -> None:
        imageTop = self._ImageTop()
        imageHeight = self._ImageHeight(self.width())
        for spot in self._spots:
            width = max(spot.widget.minimumSizeHint().width(), round(self.width() * FIELD_WIDTH_SHARE))
            height = spot.widget.sizeHint().height()
            centreX = round(self.width() * spot.x)
            centreY = imageTop + round(imageHeight * spot.y)
            spot.widget.setGeometry(centreX - (width // 2), centreY - (height // 2), width, height)
