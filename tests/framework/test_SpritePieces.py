"""Which parts of a stage image count as an icon of their own."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap

from automaton_gui.framework.Widgets import SpritePieces

HEIGHT = 50


def _Sheet(*spans):
    sheet = QPixmap(300, HEIGHT)
    sheet.fill(Qt.GlobalColor.transparent)
    painter = QPainter(sheet)
    for left, width in spans:
        painter.fillRect(left, 0, width, HEIGHT, Qt.GlobalColor.red)
    painter.end()
    return sheet


@pytest.mark.parametrize(("spans", "widths"), [
    ([(10, 80)], [80]),
    ([(10, 80), (150, 60)], [80, 60]),
    ([(10, 80), (95, 8)], [93]),
    ([(5, 1), (10, 80), (150, 60)], [85, 60]),
    ([(10, 80), (140, 8), (150, 60)], [80, 70]),
    ([], [300]),
])
def test_ADetailBelongsToTheNearestIcon(qapp, spans, widths):
    assert [piece.width() for piece in SpritePieces(_Sheet(*spans))] == widths
