from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import GameKeySetting, ImageSection

IMAGE_WIDTH, IMAGE_HEIGHT = 400, 100
SPOTS = {"left": 0.25, "right": 0.75}
KEY_Y = 0.5
ART = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{IMAGE_WIDTH}" height="{IMAGE_HEIGHT}">'
       f'<rect width="{IMAGE_WIDTH}" height="{IMAGE_HEIGHT}" fill="#fe0001"/></svg>')


def _Editor(tmp_path) -> IniEditor:
    image = tmp_path / "board.svg"
    image.write_text(ART, encoding="utf-8")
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
        # the input itself sits on the spot: the fields carry no reset button of their own
        centre = field.edit.mapTo(board, field.edit.rect().center())
        assert abs(centre.x() - (board.width() * x)) <= 1
        assert abs(centre.y() - (imageTop + (imageHeight * KEY_Y))) <= 1
    label, _ = editor._rowWidgets["Keys.left"]
    assert not label.isVisible()
    assert left.geometry().right() < right.geometry().left()


def test_OneButtonRestoresEveryFieldOverThePicture(qapp, tmp_path):
    editor = _Editor(tmp_path)
    editor._controls["Keys.left"].SetValue("j")
    editor._controls["Keys.right"].SetValue("k")
    board = editor._controls["Keys.left"].parentWidget()
    [resetAll] = [button for button in board.findChildren(QPushButton, options=Qt.FindChildOption.FindDirectChildrenOnly)]
    resetAll.click()
    assert editor._controls["Keys.left"].value() == "a"
    assert editor._controls["Keys.right"].value() == "b"


def test_FieldsOverThePictureSaveLikeAnyOther(qapp, tmp_path):
    editor = _Editor(tmp_path)
    editor._controls["Keys.left"].SetValue("j")
    editor.Save()
    assert IniRead(tmp_path / "keys.conf", "Keys", "left") == "j"
