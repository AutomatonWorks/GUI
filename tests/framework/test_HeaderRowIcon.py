"""A row of the detail header with a picture inside its value."""

import pytest
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QLabel

from automaton_gui.screens.Confirm import ConfirmGUI


@pytest.mark.parametrize("hasPicture", [True, False])
def test_AMissingPictureLeavesTheWords(qapp, tmp_path, hasPicture):
    path = tmp_path / "item.png"
    if hasPicture:
        image = QImage(100, 100, QImage.Format.Format_ARGB32)
        image.fill(0xFF00FF00)
        image.save(str(path))
    row = {"label": "Runs", "value": "1 (3 Items)", "icon": str(path), "iconValue": "1 (3 x {icon})"}
    window = ConfirmGUI(details={"heading": "Stage", "rows": [row, {"label": "Team", "value": "a < b"}]})
    texts = [label.text() for label in window.findChildren(QLabel)]
    assert ("1 (3 Items)" in texts) != hasPicture
    assert any(text.startswith("1 (3 x <img src=\"data:image/png") for text in texts) == hasPicture
    assert "a < b" in texts
