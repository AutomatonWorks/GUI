from __future__ import annotations

import pytest

from automaton_gui.screens.ConfigEditor import IniEditor
from automaton_gui.screens.SettingsSchema import GameKeySetting, HotkeySetting, SettingSection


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
