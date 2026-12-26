"""A section marked `below` sits under the columns: title across the page, fields as wide as the first column."""

from PySide6.QtCore import QPoint

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.SettingsSchema import LabeledSection, Tab, TextSetting


def _Section(label: str, *keys: str, **place):
    section = LabeledSection("General", label, *(TextSetting(key, key) for key in keys))
    for name, value in place.items():
        setattr(section, name, value)
    return section


def test_ItIsAsWideAsTheFirstColumnAndLinesUpWithIt(qapp, tmp_path):
    editor = IniEditor(tmp_path / "a.conf", [Tab(
        "Page", _Section("", "a long label", "b", column=0), _Section("", "c", column=1), _Section("Game", "d", below=True),
        columns=2)], width=760)
    editor.show()
    qapp.processEvents()
    fields = {key: editor._controls[f"General.{key}"] for key in ("a long label", "b", "c", "d")}
    place = {key: field.mapTo(editor, QPoint(0, 0)) for key, field in fields.items()}
    assert place["d"].y() > place["b"].y()
    assert (place["d"].x(), fields["d"].width()) == (place["b"].x(), fields["b"].width())
    assert place["c"].y() == place["a long label"].y()
    editor.close()
