from __future__ import annotations

from PySide6.QtGui import QColor, QPixmap

from automaton_gui.screens.ConfigEditor import IniEditor
from automaton_gui.screens.IniFile import IniRead
from automaton_gui.screens.SettingsSchema import GameKeySetting, ImageSection

IMAGE_WIDTH, IMAGE_HEIGHT = 400, 100
SPOTS = {"left": 0.25, "right": 0.75}
KEY_Y = 0.5


def _Editor(tmp_path) -> IniEditor:
    image = tmp_path / "board.png"
    pixmap = QPixmap(IMAGE_WIDTH, IMAGE_HEIGHT)
    pixmap.fill(QColor("gray"))
    pixmap.save(str(image))
    section = ImageSection(
        "Keys", "Lanes", str(image),
        (GameKeySetting("left", "Left lane", default="a"), SPOTS["left"], KEY_Y),
        (GameKeySetting("right", "Right lane", default="b"), SPOTS["right"], KEY_Y),
    )
    return IniEditor(tmp_path / "keys.conf", [section])


def test_FieldsSitOnTheirSpotsWithoutLabels(qapp, tmp_path):
    editor = _Editor(tmp_path)
    editor.resize(900, 500)
    editor.show()
    qapp.processEvents()
    left = editor._controls["Keys.left"]
    right = editor._controls["Keys.right"]
    board = left.parentWidget()
    assert board is right.parentWidget()
    # the picture keeps its bottom edge on the board's
    imageHeight = round((board.width() * IMAGE_HEIGHT) / IMAGE_WIDTH)
    imageTop = board.height() - imageHeight
    for field, x in ((left, SPOTS["left"]), (right, SPOTS["right"])):
        assert abs(field.geometry().center().x() - (board.width() * x)) <= 1
        assert abs(field.geometry().center().y() - (imageTop + (imageHeight * KEY_Y))) <= 1
    label, _ = editor._rowWidgets["Keys.left"]
    assert not label.isVisible()
    assert left.geometry().right() < right.geometry().left()


def test_FieldsOverThePictureSaveLikeAnyOther(qapp, tmp_path):
    editor = _Editor(tmp_path)
    editor._controls["Keys.left"].SetValue("j")
    editor.Save()
    assert IniRead(tmp_path / "keys.conf", "Keys", "left") == "j"
