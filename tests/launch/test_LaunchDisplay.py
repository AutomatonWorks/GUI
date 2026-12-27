import pytest

from automaton_gui.config.Displays import Display
from automaton_gui.FakeGame import GameConf
from automaton_gui.screens.settings import GeneralTabs
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.GeneralTabs import LaunchDisplaySettings
from automaton_gui.screens.settings.schema.ChoiceGroups import NOTE_ROLE, IndexOfValue
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import SettingSection

ULTRAWIDE = Display("path-uw", "Display 1: Ultrawide", 3440, 1440, True)
FHD = Display("path-fhd", "Display 2: FHD", 1920, 1080, False)


@pytest.fixture(autouse=True)
def _Monitors(monkeypatch):
    monkeypatch.setattr(GeneralTabs, "ListDisplays", lambda: [ULTRAWIDE, FHD])


def _Editor(conf):
    return IniEditor(conf, [SettingSection("General", *LaunchDisplaySettings(GameConf.CONF))])


def _Options(combo):
    return [combo.itemData(row) for row in range(combo.count()) if combo.itemData(row) is not None]


def _Pick(combo, value):
    combo.setCurrentIndex(IndexOfValue(combo, value))


def test_TheMonitorIsChosenBeforeTheResolution(qapp, tmp_path):
    editor = _Editor(tmp_path / "d.conf")
    keys = list(editor.settings)
    assert keys.index("General.launch_display") < keys.index("General.launch_resolution")


def test_LastUsedListsWhatThePrimaryMonitorFits(qapp, tmp_path):
    combo = _Editor(tmp_path / "d.conf")._controls["General.launch_resolution"]
    assert _Options(combo) == ["", "native", "3440x1440", "2560x1080", "2560x1440", "1920x1080", "1920x1200"]


def test_PickingASmallerMonitorDropsWhatItCannotFit(qapp, tmp_path):
    editor = _Editor(tmp_path / "d.conf")
    _Pick(editor._controls["General.launch_display"], FHD.path)
    assert _Options(editor._controls["General.launch_resolution"]) == ["", "native", "1920x1080"]


def test_NativeStaysChosenAndShowsTheMonitorsSize(qapp, tmp_path):
    editor = _Editor(tmp_path / "d.conf")
    resolution = editor._controls["General.launch_resolution"]
    _Pick(resolution, "native")
    assert resolution.currentData(NOTE_ROLE) == "3440x1440"
    _Pick(editor._controls["General.launch_display"], FHD.path)
    assert resolution.currentData() == "native"
    assert resolution.currentData(NOTE_ROLE) == "1920x1080"


def test_AResolutionTheNewMonitorFitsStaysChosen(qapp, tmp_path):
    editor = _Editor(tmp_path / "d.conf")
    resolution = editor._controls["General.launch_resolution"]
    _Pick(resolution, "1920x1080")
    _Pick(editor._controls["General.launch_display"], FHD.path)
    assert resolution.currentData() == "1920x1080"


def test_AResolutionTheNewMonitorCannotFitFallsBackToLastUsed(qapp, tmp_path):
    editor = _Editor(tmp_path / "d.conf")
    resolution = editor._controls["General.launch_resolution"]
    _Pick(resolution, "3440x1440")
    _Pick(editor._controls["General.launch_display"], FHD.path)
    assert resolution.currentData() == ""


def test_ASavedResolutionThatFitsLoadsUntouched(qapp, tmp_path):
    conf = tmp_path / "d.conf"
    IniApply(conf, {("General", "launch_display"): FHD.path, ("General", "launch_resolution"): "1920x1080"})
    editor = _Editor(conf)
    assert editor._controls["General.launch_resolution"].currentData() == "1920x1080"
    assert not editor.IsDirty()


def test_ASavedMonitorThatIsNotConnectedSaysSoAndIsKept(qapp, tmp_path):
    conf = tmp_path / "d.conf"
    IniApply(conf, {("General", "launch_display"): "path-unplugged", ("General", "launch_resolution"): "3840x2160"})
    editor = _Editor(conf)
    display = editor._controls["General.launch_display"]
    assert display.currentIndex() == -1
    assert display.placeholderText() == "Saved monitor (not connected)"
    assert not editor.IsDirty()
    editor.Save()
    assert IniRead(conf, "General", "launch_display") == "path-unplugged"
    assert IniRead(conf, "General", "launch_resolution") == "3840x2160"


def test_ASavedResolutionTheMonitorCannotFitIsClearedOnSave(qapp, tmp_path):
    conf = tmp_path / "d.conf"
    IniApply(conf, {("General", "launch_display"): FHD.path, ("General", "launch_resolution"): "3440x1440"})
    editor = _Editor(conf)
    assert editor._controls["General.launch_resolution"].currentData() == ""
    assert editor.IsDirty()
    editor.Save()
    assert IniRead(conf, "General", "launch_resolution") == ""
