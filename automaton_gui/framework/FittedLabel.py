from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QFontMetrics, QResizeEvent
from PySide6.QtWidgets import QLabel

from automaton_gui.framework.Widgets import ApplyFont

ELLIPSIS = "\u2026"
UNBOUNDED = 10000


class FittedLabel(QLabel):
    """A label that wraps up to `lines` lines and elides the rest, so its text never widens the layout."""

    def __init__(self, text: str, size: int, *, bold: bool = False, lines: int = 1) -> None:
        super().__init__()
        self._fullText = text
        self._lines = lines
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(lines > 1)
        ApplyFont(self, size, bold=bold)
        self.setText(text)
        self.setFixedHeight(QFontMetrics(self.font()).height())

    def sizeHint(self) -> QSize:
        metrics = QFontMetrics(self.font())
        return QSize(metrics.horizontalAdvance(self._fullText) + 1, self.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(0, self.height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        metrics = QFontMetrics(self.font())
        fitted = self._Fitted(metrics)
        if fitted != self.text():
            self.setText(fitted)
        self.setFixedHeight(self._LineCount(metrics, fitted) * metrics.height())

    def _Fitted(self, metrics: QFontMetrics) -> str:
        if self._lines == 1:
            return metrics.elidedText(self._fullText, Qt.TextElideMode.ElideRight, self.width())
        fitted = self._fullText
        kept = len(fitted)
        while (kept > 0) and (self._LineCount(metrics, fitted) > self._lines):
            kept -= 1
            fitted = self._fullText[:kept].rstrip() + ELLIPSIS
        return fitted

    def _LineCount(self, metrics: QFontMetrics, text: str) -> int:
        if self._lines == 1:
            return 1
        bounds = metrics.boundingRect(QRect(0, 0, self.width(), UNBOUNDED), Qt.TextFlag.TextWordWrap, text)
        return max(1, round(bounds.height() / metrics.height()))
