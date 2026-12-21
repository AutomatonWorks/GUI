from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, QSize
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

from automaton_gui.framework.artwork.SvgArt import PaletteSvgRenderer

# ---- layout constants (edit these to restyle the board) ----
# the board's height is the picture's at this width, so the window can size itself from the hint
PREFERRED_WIDTH = 720
# share of the board's width each placed field takes, so neighbouring spots never overlap
FIELD_WIDTH_SHARE = 0.14
CORNER_MARGIN = 6


@dataclass
class _Spot:
    widget: QWidget
    x: float
    y: float


class ImageBoard(QWidget):
    """Palette-tokened SVG art (see SvgArt.PALETTE_TOKENS) with widgets centred on spots of it. The art
    spans the board's width and keeps its bottom edge on the board's, so a board wider than
    PREFERRED_WIDTH crops the art's top. It is drawn in the active theme's colours on every paint."""

    def __init__(self, svgPath: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._svgPath = svgPath
        renderer = PaletteSvgRenderer(svgPath)
        self._artSize = renderer.defaultSize() if renderer is not None else QSize()
        self._spots: list[_Spot] = []
        self._corner: QWidget | None = None
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(self._ImageHeight(PREFERRED_WIDTH))

    def Place(self, widget: QWidget, x: float, y: float) -> None:
        """Centres `widget` on (x, y), fractions of the art's width and height."""
        widget.setParent(self)
        self._spots.append(_Spot(widget, x, y))
        self.updateGeometry()

    def SetCornerWidget(self, widget: QWidget) -> None:
        """Puts `widget`, at its own size, in the board's top-right corner."""
        widget.setParent(self)
        self._corner = widget

    def sizeHint(self) -> QSize:
        return QSize(PREFERRED_WIDTH, self.height())

    def minimumSizeHint(self) -> QSize:
        fieldWidth = max((spot.widget.minimumSizeHint().width() for spot in self._spots), default=0)
        return QSize(round(fieldWidth / FIELD_WIDTH_SHARE), self.height())

    def paintEvent(self, event) -> None:
        renderer = PaletteSvgRenderer(self._svgPath)
        if renderer is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipRect(self.rect())
        renderer.render(painter, QRectF(0, self._ImageTop(), self.width(), self._ImageHeight(self.width())))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._LayoutSpots()

    def _ImageHeight(self, width: int) -> int:
        if self._artSize.isEmpty():
            return 0
        return round((width * self._artSize.height()) / self._artSize.width())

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
        if self._corner is not None:
            size = self._corner.sizeHint()
            self._corner.setGeometry(self.width() - size.width() - CORNER_MARGIN, CORNER_MARGIN,
                                     size.width(), size.height())
