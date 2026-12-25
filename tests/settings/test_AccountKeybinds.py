import pytest
from PySide6.QtWidgets import QComboBox

from automaton_gui.FakeGame import GameConf
from automaton_gui.screens.settings.schema.ConfCommon import KeybindsEditor
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.settings.schema.SharedSettings import GameKeysTab, ModsToggleSection

MENU = "GameKeySettings.menu_key"
MODS = "GameKeySettings.mods_toggle_key"
RUN = "HotkeySettings.RunHK"


@pytest.fixture
def files(tmp_path):
    conf = tmp_path / "app.conf"
    conf.write_text("[GameKeySettings]\nmenu_key=n\n", encoding="utf-8")
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(
        "[Account0]\nmail=one@example.com\nAccountName=One\n[Account2]\nmail=two@example.com\nmenu_key=v\n",
        encoding="utf-8",
    )
    return conf, accounts


def _Open(files, account="Account0"):
    conf, accounts = files
    return KeybindsEditor(conf, accountsFile=accounts, account=account)


def _Combos(editor) -> list[QComboBox]:
    return [combo for combo in editor.findChildren(QComboBox) if combo.itemData(0) == "Account0"]


def test_DropdownIsOnlyOnTheGameTabAndStartsOnTheActiveAccount(qapp, files):
    editor = _Open(files, "Account2")
    [combo] = _Combos(editor)
    assert [combo.itemText(i) for i in range(combo.count())] == ["One", "two@example.com"]
    assert combo.currentData() == "Account2"
    tabs = editor._tabWidget
    holders = [tabs.tabText(i) for i in range(tabs.count()) if tabs.widget(i).isAncestorOf(combo)]
    assert holders == ["Game"]


def test_AnAccountShowsItsOwnKeyOrTheSharedOne(qapp, files):
    editor = _Open(files)
    assert editor.ValueOf(MENU) == "n"
    _Combos(editor)[0].setCurrentIndex(1)
    assert editor.ValueOf(MENU) == "v"
    assert not editor.IsDirty()


def test_SaveWritesEveryAccountEditedAndLeavesTheSharedKeyAlone(qapp, files):
    conf, accounts = files
    editor = _Open(files)
    editor._controls[MENU].SetValue("x")
    editor._controls[RUN].SetValue("F10")
    _Combos(editor)[0].setCurrentIndex(1)
    editor._controls[MENU].SetValue("z")
    editor.Save()
    assert IniRead(accounts, "Account0", "menu_key") == "x"
    assert IniRead(accounts, "Account2", "menu_key") == "z"
    assert IniRead(accounts, "Account2", "mail") == "two@example.com"
    assert IniRead(conf, "GameKeySettings", "menu_key") == "n"
    assert IniRead(conf, "HotkeySettings", "RunHK") == "~F10"


def test_UnsavedKeysSurviveSwitchingAndCountAsChanges(qapp, files):
    editor = _Open(files)
    editor._controls[MENU].SetValue("x")
    [combo] = _Combos(editor)
    combo.setCurrentIndex(1)
    assert editor.IsDirty()
    combo.setCurrentIndex(0)
    assert editor.ValueOf(MENU) == "x"
    editor._controls[MENU].SetValue("n")
    assert not editor.IsDirty()


def test_WithoutAccountsTheSharedKeysAreEdited(qapp, files):
    conf, accounts = files
    accounts.write_text("", encoding="utf-8")
    editor = _Open(files)
    editor._controls[MENU].SetValue("x")
    editor.Save()
    assert IniRead(conf, "GameKeySettings", "menu_key") == "x"


def test_ModsToggleIsSharedAndNeverSwapsWithAnAccountKey(qapp, files, monkeypatch):
    conf, accounts = files
    schema = GameConf.KeybindsSchema
    # the fake game has no mods key of its own
    modsConf = type("ModsConf", (), {"Default": staticmethod(lambda section, key: "F6")})
    monkeypatch.setattr(GameConf, "KeybindsSchema",
                        lambda strings=None: [*schema(strings), GameKeysTab(strings, ModsToggleSection(modsConf, strings))])
    from automaton_gui.runtime import Game
    monkeypatch.setattr(Game, "KeybindsSchema", GameConf.KeybindsSchema, raising=False)
    editor = _Open(files)
    assert editor._SwapGameKey(MENU, "F6") == ""
    assert editor._HotkeyConflict(MENU, "F6") != ""
    editor._controls[MODS].SetValue("F9")
    editor.Save()
    assert IniRead(conf, "GameKeySettings", "mods_toggle_key") == "F9"
    assert IniRead(accounts, "Account0", "mods_toggle_key", "") == ""
