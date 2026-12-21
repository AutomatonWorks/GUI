from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.SettingsSchema import GameKeySetting, HotkeySetting, SettingSection


def _Editor(tmp_path) -> IniEditor:
    schema = [SettingSection(
        "Keys",
        GameKeySetting("open", "Open", default="c", conflictGroup="menu"),
        GameKeySetting("menu2", "Other menu", default="j", conflictGroup="menu"),
        GameKeySetting("dodge", "Dodge", default="x", conflictGroup="battle"),
        HotkeySetting("macro", "Macro", default="F5"),
    )]
    return IniEditor(tmp_path / "keys.conf", schema)


@pytest.mark.parametrize(("setting", "value", "clashesWith"), [
    ("Keys.dodge", "c", ""),
    ("Keys.menu2", "c", "Open"),
    ("Keys.macro", "x", "Dodge"),
    ("Keys.dodge", "F5", "Macro"),
], ids=["other-group-may-match", "same-group-clashes", "hotkey-vs-key", "key-vs-hotkey"])
def test_HotkeyConflictFollowsTheConflictGroups(qapp, tmp_path, setting, value, clashesWith):
    assert _Editor(tmp_path)._HotkeyConflict(setting, value) == clashesWith


VK_C, VK_J, VK_X, VK_F5 = 0x43, 0x4A, 0x58, 0x74


def _Tap(editor: IniEditor, name: str, vk: int) -> None:
    edit = editor._controls[name].edit
    edit.StartListening()
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QApplication.sendEvent(edit, QKeyEvent(kind, 0, Qt.KeyboardModifier.NoModifier, 0x40, vk, 0, "", False, 1))


def _Values(editor: IniEditor) -> dict[str, str]:
    return {name: editor._controls[name].value() for name in ("Keys.open", "Keys.menu2", "Keys.dodge", "Keys.macro")}


def test_GameKeyTakenInItsGroupSwaps(qapp, tmp_path):
    editor = _Editor(tmp_path)
    _Tap(editor, "Keys.menu2", VK_C)
    assert _Values(editor) == {"Keys.open": "j", "Keys.menu2": "c", "Keys.dodge": "x", "Keys.macro": "~F5"}
    assert editor._controls["Keys.open"].warning.text() == "Swapped with Other menu."
    assert editor._controls["Keys.menu2"].warning.text() == "Swapped with Open."


def test_SwapDoesNotMoveOnToTheSwappedRow(qapp, tmp_path):
    editor = _Editor(tmp_path)
    _Tap(editor, "Keys.open", VK_J)
    assert not editor._controls["Keys.open"].edit.advanceAfterCapture()
    _Tap(editor, "Keys.dodge", VK_X)
    assert editor._controls["Keys.dodge"].edit.advanceAfterCapture()


@pytest.mark.parametrize(("setting", "vk"), [("Keys.dodge", VK_F5), ("Keys.macro", VK_X)],
                         ids=["game-key-onto-hotkey", "hotkey-onto-game-key"])
def test_ClashWithAHotkeyIsStillRefused(qapp, tmp_path, setting, vk):
    editor = _Editor(tmp_path)
    before = _Values(editor)
    _Tap(editor, setting, vk)
    assert _Values(editor) == before
    assert editor._controls[setting].warning.text().startswith("Already used by")
