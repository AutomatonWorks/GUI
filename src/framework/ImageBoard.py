from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

# ---- layout constants (edit these to restyle the board) ----
PREFERRED_WIDTH = 720
# share of the board's width each placed field takes, so neighbouring spots never overlap
FIELD_WIDTH_SHARE = 0.14
CAPTION_GAP = 6


@dataclass
class _Spot:
    widget: QWidget
    caption: QLabel
    x: float
    y: float


class ImageBoard(QWidget):
    """A picture scaled to the board's width, with widgets centred on spots of it and each
    spot's caption centred under the picture at the same x."""

    def __init__(self, pixmap: QPixmap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmap = pixmap
        self._spots: list[_Spot] = []
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def Place(self, widget: QWidget, x: float, y: float, caption: QLabel) -> None:
        """Centres `widget` on (x, y), fractions of the picture's width and height."""
        widget.setParent(self)
        caption.setParent(self)
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._spots.append(_Spot(widget, caption, x, y))
        self.updateGeometry()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._ImageHeight(width) + CAPTION_GAP + self._CaptionHeight()

    def sizeHint(self) -> QSize:
        return QSize(PREFERRED_WIDTH, self.heightForWidth(PREFERRED_WIDTH))

    def minimumSizeHint(self) -> QSize:
        fieldWidth = max((spot.widget.minimumSizeHint().width() for spot in self._spots), default=0)
        width = round(fieldWidth / FIELD_WIDTH_SHARE)
        return QSize(width, self.heightForWidth(width))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(QRect(0, 0, self.width(), self._ImageHeight(self.width())), self._pixmap)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # QFormLayout ignores height-for-width, so the board claims its height for the width it got
        self.setMinimumHeight(self.heightForWidth(self.width()))
        self._LayoutSpots()

    def _ImageHeight(self, width: int) -> int:
        if self._pixmap.isNull():
            return 0
        return round((width * self._pixmap.height()) / self._pixmap.width())

    def _CaptionHeight(self) -> int:
        return max((spot.caption.sizeHint().height() for spot in self._spots), default=0)

    def _LayoutSpots(self) -> None:
        imageHeight = self._ImageHeight(self.width())
        captionTop = imageHeight + CAPTION_GAP
        for spot in self._spots:
            width = max(spot.widget.minimumSizeHint().width(), round(self.width() * FIELD_WIDTH_SHARE))
            height = spot.widget.sizeHint().height()
            centreX = round(self.width() * spot.x)
            centreY = round(imageHeight * spot.y)
            spot.widget.setGeometry(centreX - (width // 2), centreY - (height // 2), width, height)
            spot.caption.setGeometry(centreX - (width // 2), captionTop, width, self._CaptionHeight())
