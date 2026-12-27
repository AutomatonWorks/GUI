from PySide6.QtCore import Qt

from automaton_gui.FakeGame import GameConf
from automaton_gui.screens.settings import GeneralTabs
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.GeneralTabs import LaunchDisplaySettings
from automaton_gui.screens.settings.schema.ChoiceGroups import NOTE_ROLE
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


def test_LaunchResolutionsAreGroupedByAspectLargestFirst(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(GeneralTabs, "ListDisplays", list)
    editor = IniEditor(tmp_path / "r.conf", [SettingSection("General", *LaunchDisplaySettings(GameConf.CONF))])
    combo = editor._controls["General.launch_resolution"]
    assert _Rows(combo) == [
        "Last used", "Native resolution",
        "21:9", "3440x1440", "2560x1080",
        "16:9", "3840x2160", "2560x1440", "1920x1080",
        "16:10", "2560x1600", "1920x1200",
    ]
    notes = [combo.itemData(row, NOTE_ROLE) for row in range(combo.count())]
    assert [note for note in notes if note] == ["UW-QHD", "UW-FHD", "4K", "QHD", "FHD", "WQXGA", "WUXGA"]
