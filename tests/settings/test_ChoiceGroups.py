from PySide6.QtCore import Qt

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import ChoiceGroup, ChoiceSetting, SettingSection


def _Editor(conf):
    schema = [SettingSection("General", ChoiceSetting("size", "Size", [
        ("", "Default"),
        ChoiceGroup("Big"),
        ("xl", "XL"),
        ("l", "L"),
        ChoiceGroup("Small"),
        ("s", "S"),
    ], default=""))]
    return IniEditor(conf, schema)


def _Rows(combo):
    return [combo.itemText(row) for row in range(combo.count())]


def test_GroupHeadingsSitBeforeTheirOptions(qapp, tmp_path):
    combo = _Editor(tmp_path / "g.conf")._controls["General.size"]
    assert _Rows(combo) == ["Default", "Big", "XL", "L", "Small", "S"]


def test_GroupHeadingsCannotBePicked(qapp, tmp_path):
    combo = _Editor(tmp_path / "g.conf")._controls["General.size"]
    heading = combo.model().item(_Rows(combo).index("Big"))
    assert not heading.flags() & Qt.ItemFlag.ItemIsEnabled
    assert not heading.flags() & Qt.ItemFlag.ItemIsSelectable


def test_AValueUnderAGroupLoadsAndSavesAsItself(qapp, tmp_path):
    conf = tmp_path / "g.conf"
    IniApply(conf, {("General", "size"): "s"})
    editor = _Editor(conf)
    combo = editor._controls["General.size"]
    assert combo.currentText() == "S"
    combo.setCurrentIndex(_Rows(combo).index("XL"))
    editor.Save()
    assert IniRead(conf, "General", "size") == "xl"
