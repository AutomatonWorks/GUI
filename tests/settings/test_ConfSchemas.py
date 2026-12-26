from automaton_gui.preview.Fakes import (
    FAKE_ACCOUNTS_INI,
    FAKE_LANGUAGE_DEFAULT,
    FAKE_LANGUAGES,
    FAKE_LAUNCH_MODES,
    BuildGeneralPreview,
    BuildKeybindsPreview,
)
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.ConfCommon import (
    GENERAL_TITLE,
    KEYBINDS_TITLE,
    DevEditor,
    GeneralEditor,
    KeybindsEditor,
)
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SharedSettings import LOG_LEVELS


def _General(file, **kw):
    # Runtime carries no fake data; the dev tests inject the AHK-derived dropdown
    # data the same way config_menu does from the real config payload.
    kw.setdefault("languages", FAKE_LANGUAGES)
    kw.setdefault("languageDefault", FAKE_LANGUAGE_DEFAULT)
    kw.setdefault("launchModes", FAKE_LAUNCH_MODES)
    return GeneralEditor(file, **kw)


def test_ActiveAccountListsNamesFromAccountsFile(qapp, tmp_path):
    # Was a raw 0-9 spin box; now a dropdown of the same account names shown
    # in the launch window's own account selector (DisplayAccountName).
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(FAKE_ACCOUNTS_INI, encoding="utf-8")
    editor = _General(tmp_path / "g.conf", accountsFile=str(accounts))
    combo = editor._controls["General.activeAccount"]
    assert [combo.itemText(i) for i in range(combo.count())] == [
        "player.one@example.com",
        "alt.account@example.com",
    ]
    assert [combo.itemData(i) for i in range(combo.count())] == ["0", "2"]


def test_InjectedLanguagesPopulateDropdown(qapp, tmp_path):
    langs = ["Klingon", "Sindarin"]
    editor = _General(tmp_path / "g.conf", languages=langs, languageDefault="Klingon")
    combo = editor._controls["General.language"]
    assert [combo.itemText(i) for i in range(combo.count())] == langs
    assert combo.currentText() == "Klingon"


def test_GeneralRoundTripsToConf(qapp, tmp_path):
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(FAKE_ACCOUNTS_INI, encoding="utf-8")
    conf = tmp_path / "app.conf"
    editor = _General(conf, accountsFile=str(accounts))
    editor._controls["General.log_level"].setCurrentIndex(LOG_LEVELS.index("DEBUG"))
    editor._controls["General.activeAccount"].setCurrentIndex(1)  # Account2 -> "2"
    editor._controls["General.show_report"].setChecked(False)
    editor._controls["General.launchMode"].setCurrentIndex(0)  # open_game
    editor.Save()

    assert IniRead(conf, "General", "log_level") == "DEBUG"
    assert IniRead(conf, "General", "activeAccount") == "2"
    assert IniRead(conf, "General", "show_report") == "0"
    assert IniRead(conf, "General", "launchMode") == "open_game"


def test_AutomatonHasTheDropdownsOnTheLeftAndTheSwitchesOnTheRight(qapp, tmp_path):
    label, columns = _General(tmp_path / "g.conf")._pages[1]
    assert label == "Automaton"
    keys = [[s.key for sec in column for s in sec.settings] for column in columns]
    assert keys[0] == ["language", "launchMode", "activeAccount"]
    assert keys[1][:2] == ["show_report", "overlay_enabled"]


def test_AdvancedHasTheLogAndDevModeOnTheLeftAndTheCaptureOverlayOnTheRight(qapp, tmp_path):
    label, columns = _General(tmp_path / "g.conf")._pages[-1]
    assert label == "Advanced"
    assert [[s.key for sec in column for s in sec.settings] for column in columns] == [
        ["log_level", "Dev"], ["CaptureOverlayHK", "capture_overlay"]]


def test_CaptureOverlayIsInGeneralAndNotInDev(qapp, tmp_path):
    conf = tmp_path / "app.conf"
    editor = _General(conf)
    assert editor._controls["Dev.CaptureOverlayHK"].value() == "~!c"
    editor._controls["Dev.capture_overlay"].setChecked(True)
    editor.Save()
    assert IniRead(conf, "Dev", "capture_overlay") == "1"
    dev = DevEditor(conf)
    assert not {"Dev.CaptureOverlayHK", "Dev.capture_overlay"} & set(dev._controls)


# ---- keybinds schema structure ----
def test_MuteHotkeyDefaultsToAltM(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    assert editor._controls["HotkeySettings.MuteGameHK"].value() == "~!m"


def test_KeybindsRoundTripsToConf(qapp, tmp_path):
    conf = tmp_path / "app.conf"
    editor = KeybindsEditor(conf)
    editor._controls["GameKeySettings.menu_key"].SetValue("v")
    editor._controls["HotkeySettings.RunHK"].SetValue("F10")
    editor._controls["HotkeySettings.MacroMenuHK"].SetValue("~NumpadAdd")
    editor.Save()

    assert IniRead(conf, "GameKeySettings", "menu_key") == "v"
    assert IniRead(conf, "HotkeySettings", "RunHK") == "~F10"
    assert IniRead(conf, "HotkeySettings", "MacroMenuHK") == "~NumpadAdd"


def test_GeneralAndKeybindsWriteSameFile(qapp, tmp_path):
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(FAKE_ACCOUNTS_INI, encoding="utf-8")
    conf = tmp_path / "shared.conf"
    g = _General(conf, accountsFile=str(accounts))
    g._controls["General.activeAccount"].setCurrentIndex(1)  # Account2 -> "2"
    g.Save()
    k = KeybindsEditor(conf)
    k._controls["GameKeySettings.menu_key"].SetValue("n")
    k.Save()
    # both sections coexist in the one file
    assert IniRead(conf, "General", "activeAccount") == "2"
    assert IniRead(conf, "GameKeySettings", "menu_key") == "n"


# ---- preview hooks ----
def test_PreviewsBuild(qapp):
    assert isinstance(BuildGeneralPreview(), IniEditor)
    assert isinstance(BuildKeybindsPreview(), IniEditor)


def test_GeneralIsSingleColumn(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    assert editor._columns == 1
    assert editor._contents[0].layout().count() == 1
    assert editor.title == GENERAL_TITLE


def test_LogLevelsMatchAhk(qapp, tmp_path):
    editor = _General(tmp_path / "g.conf")
    combo = editor._controls["General.log_level"]
    levels = [combo.itemText(i) for i in range(combo.count())]
    assert levels == ["VERBOSE", "DEBUG", "INFO", "WARNING", "ERROR", "FATAL"]


def test_KeybindsAreTwoColumns(qapp, tmp_path):
    editor = KeybindsEditor(tmp_path / "k.conf")
    assert editor._columns == 2
    assert [content.layout().count() for content in editor._contents] == [2] * len(editor._contents)
    assert editor.title == KEYBINDS_TITLE
