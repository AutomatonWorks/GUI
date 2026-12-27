from dataclasses import replace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from automaton_gui.config.Displays import Display
from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_TEAMS, FakeConfig
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.settings import ConfigMenu, GeneralTabs
from automaton_gui.screens.settings.schema.ChoiceGroups import IndexOfValue
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead

ULTRAWIDE = Display("path-uw", "Display 1: Ultrawide", 3440, 1440, True)
FHD = Display("path-fhd", "Display 2: FHD", 1920, 1080, False)
DISPLAY = "General.launch_display"
RESOLUTION = "General.launch_resolution"
BORDERLESS = "General.launch_borderless"


@pytest.fixture
def conf(monkeypatch, tmp_path):
    monkeypatch.setattr(GeneralTabs, "ListDisplays", lambda: [ULTRAWIDE, FHD])
    monkeypatch.setattr(ConfigMenu, "_openEditors", {})
    path = tmp_path / "z.conf"
    IniApply(path, {("General", "activeAccount"): "0"})
    return path


def _Menu(conf):
    menu = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf), accountsFile=""))
    menu.show()
    return menu, menu._displayBox


def _Save(conf, display="", resolution="", borderless="0"):
    IniApply(conf, {("General", "launch_display"): display, ("General", "launch_resolution"): resolution,
                    ("General", "launch_borderless"): borderless})


def _Saved(conf):
    return tuple(IniRead(conf, "General", key) for key in ("launch_display", "launch_resolution", "launch_borderless"))


def _Pick(combo, value):
    index = IndexOfValue(combo, value)
    combo.setCurrentIndex(index)
    combo.activated.emit(index)


def _Shown(box):
    return box._monitor.currentData(), box._resolution.currentData(), box._borderless.isChecked()


def _Settings(menu):
    data = menu._config
    ConfigMenu._OpenEditor(menu, "general", ConfigMenu._ConfigurationItems(menu, data)[0]["factory"])
    return ConfigMenu._openEditors["general"]


@pytest.mark.parametrize("display, resolution, text", [
    ("", "", "Display: Last used"),
    (FHD.path, "1920x1080", "Display: FHD (FHD)"),
    (ULTRAWIDE.path, "", "Display: Ultrawide (Last used)"),
    (FHD.path, "native", "Display: FHD (Native resolution)"),
    ("", "3440x1440", "Display: Last used (UW-QHD)"),
    ("path-unplugged", "1920x1080", "Display: Saved monitor (not connected)"),
])
def test_TheButtonShowsWhatIsSaved(qapp, conf, display, resolution, text):
    _Save(conf, display, resolution)
    _menu, box = _Menu(conf)
    assert box._button.text().replace("&", "") == text


def test_AFullMenuDoesNotSqueezeTheButton(qapp, conf, tmp_path):
    accounts = tmp_path / "accounts.ini"
    IniApply(accounts, {("Account0", "mail"): "a@x.com"})
    menu = LaunchGUI(FAKE_OPTIONS, FAKE_TEAMS, config=FakeConfig(confFile=str(conf), accountsFile=str(accounts)))
    menu.show()
    qapp.processEvents()
    button = menu._displayBox._button
    assert button.height() >= button.sizeHint().height()


def test_ThereIsNoButtonWithoutAConf(qapp):
    assert LaunchGUI(FAKE_OPTIONS)._displayBox is None


def test_APickIsSavedAtOnce(qapp, conf):
    _menu, box = _Menu(conf)
    box._button.click()
    assert box.isVisible()
    _Pick(box._monitor, FHD.path)
    _Pick(box._resolution, "1920x1080")
    box._borderless.click()
    assert _Saved(conf) == (FHD.path, "1920x1080", "1")
    assert box._button.text().replace("&", "") == "Display: FHD (FHD)"


def test_ASmallerMonitorDropsWhatItCannotFit(qapp, conf):
    _Save(conf, ULTRAWIDE.path, "3440x1440")
    _menu, box = _Menu(conf)
    _Pick(box._monitor, FHD.path)
    assert _Saved(conf)[:2] == (FHD.path, "")
    assert IndexOfValue(box._resolution, "3440x1440") == -1


def test_AnUnpluggedMonitorStaysSaved(qapp, conf):
    _Save(conf, "path-unplugged", "1920x1080")
    _menu, box = _Menu(conf)
    _Pick(box._resolution, "3840x2160")
    assert _Saved(conf)[:2] == ("path-unplugged", "3840x2160")


def test_SavingGeneralSettingsUpdatesTheBox(qapp, conf):
    menu, box = _Menu(conf)
    box._button.click()
    settings = _Settings(menu)
    _Pick(settings._controls[DISPLAY], FHD.path)
    _Pick(settings._controls[RESOLUTION], "1920x1080")
    settings._controls[BORDERLESS].setChecked(True)
    assert _Shown(box) == ("", "", False)
    assert settings.Save()
    assert _Shown(box) == (FHD.path, "1920x1080", True)
    assert box._button.text().replace("&", "") == "Display: FHD (FHD)"


def test_APickUpdatesOpenGeneralSettings(qapp, conf):
    _Save(conf, ULTRAWIDE.path, "3440x1440")
    menu, box = _Menu(conf)
    settings = _Settings(menu)
    settings._controls["General.show_report"].toggle()
    kept = settings.ValueOf("General.show_report")
    _Pick(box._monitor, FHD.path)
    _Pick(box._resolution, "1920x1080")
    box._borderless.click()
    assert [settings.ValueOf(name) for name in (DISPLAY, RESOLUTION, BORDERLESS)] == [FHD.path, "1920x1080", 1]
    # only the user's own edit is still unsaved
    assert settings._ChangedValues() == {"General.show_report": kept}


def test_ClickingBesideTheBoxClosesIt(qapp, conf):
    menu, box = _Menu(conf)
    box._button.click()
    QTest.mouseClick(menu.centralWidget(), Qt.MouseButton.LeftButton, pos=menu.centralWidget().rect().topLeft())
    assert box.isHidden()
    assert menu.isVisible()


def test_AWindowsResolutionChangeUpdatesTheOpenBoxAndSavesNothing(qapp, conf, monkeypatch):
    _Save(conf, ULTRAWIDE.path, "3440x1440")
    _menu, box = _Menu(conf)
    box._button.click()
    monkeypatch.setattr(GeneralTabs, "ListDisplays", lambda: [replace(ULTRAWIDE, width=1920, height=1080)])
    box._DisplaysChanged()
    assert box.isVisible()
    assert box._monitor.count() == 2
    assert IndexOfValue(box._resolution, "3440x1440") == -1
    assert _Saved(conf)[:2] == (ULTRAWIDE.path, "3440x1440")
    monkeypatch.setattr(GeneralTabs, "ListDisplays", lambda: [ULTRAWIDE, FHD])
    box._DisplaysChanged()
    assert _Shown(box) == (ULTRAWIDE.path, "3440x1440", False)
