"""The shared config menu bar (ported from ZzzGui.Menu) on the Launch + Macro
entry windows: structure, conditional items, in-process editor opening, and the
settings-saved / lock callbacks wired to GuiBridge notifications."""

from __future__ import annotations

import pytest

from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_SECTIONS, FAKE_STAGES, FAKE_TYPES, FakeConfig
from automaton_gui.screens.accounts.AccountsFile import DisplayAccountName
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.launch.Macro import MacroMenu
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor

RELEASE_ALL = f"Release all {DisplayAccountName(FakeConfig().accountsFile, 'Account0')} locks"
INTERNAL = "Internal locks"


def _Titles(window) -> list[str]:
    return [a.text().replace("&", "") for a in window.menuBar().actions()]


# Read the menu off window._menus (the framework's retained references), not
# action.menu(): PySide ties that returned QMenu wrapper to the transient QAction
# wrapper, so it reports "already deleted" once the action goes out of scope.
def _Menu(window, title: str):
    for menu in window._menus:
        if menu.title().replace("&", "") == title:
            return menu
    raise KeyError(title)


def _Items(window, menuTitle: str) -> list[str]:
    return [a.text() for a in _Menu(window, menuTitle).actions()]


def _Trigger(window, menuTitle: str, itemText: str) -> None:
    for act in _Menu(window, menuTitle).actions():
        if act.text() == itemText:
            act.trigger()
            return
    raise KeyError(itemText)


@pytest.mark.parametrize("build", [
    lambda: LaunchGUI(FAKE_OPTIONS, config=FakeConfig()),
    lambda: MacroMenu(FAKE_SECTIONS, config=FakeConfig()),
])


def test_WindowsHaveFullMenuBar(qapp, build):
    win = build()
    try:
        assert _Titles(win) == ["Configuration", "Locks", "Theme", "Help"]
    finally:
        win.close()


def test_NoConfigFallsBackToThemeOnly(qapp):
    win = LaunchGUI(FAKE_OPTIONS)
    try:
        assert _Titles(win) == ["Theme"]
    finally:
        win.close()


def test_ConfigItemsWhenAllFilesPresent(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        assert _Items(win, "Configuration") == [
            "General settings",
            "Account settings",
            "Hotkey settings",
        ]
    finally:
        win.close()


def test_ConfigItemsOmitAbsentFiles(qapp):
    cfg = FakeConfig()
    cfg.accountsFile = ""  # AHK sends "" when the file does not exist
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        assert _Items(win, "Configuration") == [
            "General settings",
            "Hotkey settings",
        ]
    finally:
        win.close()


def test_GeneralOpensEditorInProcess(qapp, tmp_path):
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\nlog_level=INFO\r\n", encoding="utf-8")
    cfg = FakeConfig(confFile=str(conf))
    cfg.accountsFile = ""
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        _Trigger(win, "Configuration", "General settings")
        assert len(win._configEditors) == 1
        editor = win._configEditors[0]
        assert isinstance(editor, IniEditor)
        assert str(editor.file) == str(conf)
    finally:
        for editor in getattr(win, "_configEditors", []):
            editor.close()
        win.close()


def test_SecondOpenRaisesTheOpenEditor(qapp, tmp_path):
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\n", encoding="utf-8")
    cfg = FakeConfig(confFile=str(conf))
    cfg.accountsFile = ""
    launch = LaunchGUI(FAKE_OPTIONS, config=cfg)
    macro = MacroMenu(FAKE_SECTIONS, config=cfg)
    try:
        _Trigger(launch, "Configuration", "Hotkey settings")
        _Trigger(launch, "Configuration", "Hotkey settings")
        _Trigger(macro, "Configuration", "Hotkey settings")
        assert len(launch._configEditors) == 1
        assert macro._configEditors == []
        launch._configEditors[0].close()
        _Trigger(macro, "Configuration", "Hotkey settings")
        assert len(macro._configEditors) == 1
    finally:
        launch.close()
        macro.close()


def _ChangeHotkey(editor):
    editor._controls["HotkeySettings.MacroMenuHK"].SetValue("^+F12")


def _ChangeLogLevel(editor):
    editor._controls["General.log_level"].setCurrentIndex(0)


@pytest.mark.parametrize("item, content, change", [
    ("Hotkey settings", "[GameKeySettings]\r\ncharacters_key=c\r\n", _ChangeHotkey),
    ("General settings", "[General]\r\n", _ChangeLogLevel),
])
def test_ConfigEditorSaveFiresSettingsSaved(qapp, tmp_path, item, content, change):
    conf = tmp_path / "z.conf"
    conf.write_text(content, encoding="utf-8")
    fired: list[bool] = []
    cfg = FakeConfig(confFile=str(conf))
    cfg.accountsFile = ""
    cfg.onSettingsSaved = lambda: fired.append(True)
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        _Trigger(win, "Configuration", item)
        editor = win._configEditors[0]
        change(editor)
        editor.Save()
        assert fired == [True]
    finally:
        win.close()


def _LockMenu(win):
    return _Menu(win, "Locks")


def _Submenu(menu, text):
    for act in menu.actions():
        if act.text() == text:
            return act.menu()
    raise KeyError(text)


def _Rows(submenu):
    return [(a.text(), a.isEnabled()) for a in submenu.actions() if not a.isSeparator() and a.menu() is None]


def test_LocksMenuListsLocksInDeclarationOrder(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        assert [t for t in _Items(win, "Locks") if t] == [
            "dailies [Locked]",
            "ridu_weekly [Unlocked]",
            "temple [Locked]",
            "mw_extra [Locked] (5/5)",
            INTERNAL,
            RELEASE_ALL,
        ]
    finally:
        win.close()


def test_InternalLocksSitInTheirOwnSubmenu(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        internal = _Submenu(_LockMenu(win), INTERNAL)
        assert [a.text() for a in internal.actions()] == ["bounty [Unlocked]"]
    finally:
        win.close()


def test_UnlockedLockOffersLock(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        rows = _Rows(_Submenu(_LockMenu(win), "ridu_weekly [Unlocked]"))
        assert rows == [("Lock", True), ("Ignore", True)]
    finally:
        win.close()


def test_QuotaLockShowsCountAndWhy(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        sub = _Submenu(_LockMenu(win), "mw_extra [Locked] (5/5)")
        rows = _Rows(sub)
        assert rows[0] == ("Release", True)
        assert ("Set counter...", True) in rows
        assert ("Why: quota reached (5/5)", False) in rows
    finally:
        win.close()


def test_QuotaLockThatIsFreeLocksWithPlusOne(qapp, tmp_path):
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\nactiveAccount=1\r\n", encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf)))
    try:
        rows = _Rows(_Submenu(_LockMenu(win), "mw_extra [Unlocked] (2/5)"))
        assert rows[0] == ("Lock (+1)", True)
    finally:
        win.close()


def test_HistorySubmenuListsNewestFirst(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        history = _Submenu(_Submenu(_LockMenu(win), "temple [Locked]"), "History")
        rows = [a.text() for a in history.actions()]
        assert len(rows) == 1
        assert "lock  menu" in rows[0]
    finally:
        win.close()


def test_ActionsAreSentWithTheActiveAccount(qapp):
    sent: list[tuple[str, str, str]] = []
    cfg = FakeConfig()
    cfg.onLockAction = lambda action, which, account, value="": sent.append((action, which, account))
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        menu = _LockMenu(win)
        _Submenu(menu, "dailies [Locked]").actions()[0].trigger()
        _Submenu(menu, "ridu_weekly [Unlocked]").actions()[0].trigger()
        _Submenu(menu, "dailies [Locked]").actions()[1].trigger()
        _Trigger(win, "Locks", RELEASE_ALL)
        assert sent == [
            ("release", "dailies", "0"),
            ("lock", "ridu_weekly", "0"),
            ("ignore", "dailies", "0"),
            ("release_all", "", "0"),
        ]
    finally:
        win.close()


def test_IgnoredLockIsMarkedAndTogglesBack(qapp, tmp_path):
    import json

    from automaton_gui.preview.Fakes import WriteFakeLocks

    path = tmp_path / "Locks.json"
    WriteFakeLocks(path)
    root = json.loads(path.read_text(encoding="utf-8"))
    root["accounts"]["0"]["dailies"]["ignore_enabled"] = True
    path.write_text(json.dumps(root), encoding="utf-8")
    sent: list[tuple[str, str, str]] = []
    cfg = FakeConfig(locksFile=str(path))
    cfg.onLockAction = lambda action, which, account, value="": sent.append((action, which, account))
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        sub = _Submenu(_LockMenu(win), "dailies [Ignored]")
        ignore = next(a for a in sub.actions() if a.text() == "Ignore")
        assert ignore.isChecked()
        ignore.trigger()
        assert sent == [("unignore", "dailies", "0")]
    finally:
        win.close()


def test_MenuRereadsTheFileEveryTimeItOpens(qapp, tmp_path):
    import json

    from automaton_gui.preview.Fakes import WriteFakeLocks

    path = tmp_path / "Locks.json"
    WriteFakeLocks(path)
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(locksFile=str(path)))
    try:
        menu = _LockMenu(win)
        assert any(a.text() == "dailies [Locked]" for a in menu.actions())
        root = json.loads(path.read_text(encoding="utf-8"))
        root["accounts"]["0"]["dailies"]["unlocks_at"] = ""
        path.write_text(json.dumps(root), encoding="utf-8")
        menu.aboutToShow.emit()
        assert any(a.text() == "dailies [Unlocked]" for a in menu.actions())
    finally:
        win.close()


def test_ReleaseAllIsDisabledWhenNothingIsLocked(qapp, tmp_path):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(locksFile=str(tmp_path / "missing.json")))
    try:
        releaseAll = next(a for a in _LockMenu(win).actions() if a.text() == RELEASE_ALL)
        assert not releaseAll.isEnabled()
    finally:
        win.close()


def test_LocksMenuFollowsTheActiveAccount(qapp, tmp_path):
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\nactiveAccount=1\r\n", encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf)))
    try:
        assert [t for t in _Items(win, "Locks") if t] == [
            "dailies [Unlocked]",
            "ridu_weekly [Locked]",
            "temple [Locked]",
            "mw_extra [Unlocked] (2/5)",
            INTERNAL,
            "Release all Account1 locks",
        ]
    finally:
        win.close()


def test_GroupedLocksLiveInTheirGroupSubmenu(qapp):
    cfg = FakeConfig()
    cfg.locks = cfg.locks + [
        {"id": "g_free", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": False, "group": "Wonder"},
        {"id": "g_hidden", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": True, "group": "Wonder"},
    ]
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        items = [t for t in _Items(win, "Locks") if t]
        assert "Wonder" in items
        assert "g_free [Unlocked]" not in items
        group = _Submenu(_LockMenu(win), "Wonder")
        assert [a.text() for a in group.actions()] == ["g_free [Unlocked]", INTERNAL]
        assert [a.text() for a in _Submenu(group, INTERNAL).actions()] == ["g_hidden [Unlocked]"]
    finally:
        win.close()


def test_TheDefinitionStoredInTheFileWinsOverTheCatalog(qapp, tmp_path):
    import json

    from automaton_gui.preview.Fakes import WriteFakeLocks

    path = tmp_path / "Locks.json"
    WriteFakeLocks(path)
    root = json.loads(path.read_text(encoding="utf-8"))
    root["accounts"]["0"]["mw_extra"]["definition"] = {
        "reset": "daily", "cooldown_hours": 0, "count_enabled": True, "count_max": 7,
        "count_period": "weekly", "internal": False, "group": "",
    }
    path.write_text(json.dumps(root), encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(locksFile=str(path)))
    try:
        assert "mw_extra [Locked] (5/7)" in _Items(win, "Locks")
    finally:
        win.close()


def test_ALockWithAParentHangsInTheParentSubmenu(qapp):
    cfg = FakeConfig()
    cfg.locks = cfg.locks + [
        {"id": "extra", "reset": "weekly", "cooldown_hours": 0, "quota": None, "internal": False, "parent": "dailies"},
    ]
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        assert "extra [Unlocked]" not in [t for t in _Items(win, "Locks") if t]
        parent = _Submenu(_LockMenu(win), "dailies [Locked]")
        assert "extra [Unlocked]" in [a.text() for a in parent.actions()]
    finally:
        win.close()


def test_AParentThatDoesNotExistLeavesTheLockInPlace(qapp):
    cfg = FakeConfig()
    cfg.locks = cfg.locks + [
        {"id": "lost", "reset": "weekly", "cooldown_hours": 0, "quota": None, "internal": False, "parent": "nope"},
    ]
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        assert "lost [Unlocked]" in [t for t in _Items(win, "Locks") if t]
    finally:
        win.close()


def test_SubmenuOrderIsActionsHistoryChildrenThenInfo(qapp):
    cfg = FakeConfig()
    cfg.locks = cfg.locks + [
        {"id": "extra", "reset": "weekly", "cooldown_hours": 0, "quota": None, "internal": False, "parent": "dailies"},
    ]
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        sub = _Submenu(_LockMenu(win), "dailies [Locked]")
        rows = ["-" if a.isSeparator() else a.text() for a in sub.actions()]
        assert rows[:2] == ["Release", "Ignore"]
        assert rows[2:5] == ["-", "History", "extra [Unlocked]"]
        assert rows[5] == "-"
        assert rows[6].startswith("Locked: ") and rows[7].startswith("Releases: ") and rows[8] == "Why: locked by run"
        assert len(rows) == 9
        assert [a.isEnabled() for a in sub.actions()[-3:]] == [False, False, False]
    finally:
        win.close()


def test_ASubmenuWithNothingToReportHasNoTrailingSeparator(qapp):
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    try:
        sub = _Submenu(_LockMenu(win), "ridu_weekly [Unlocked]")
        assert not sub.actions()[-1].isSeparator()
    finally:
        win.close()


def test_SetCounterAsksForANumberAndSendsIt(qapp, monkeypatch):
    from automaton_gui.screens.data import LockMenu

    asked: list[tuple[str, int, int]] = []

    def FakeAsk(strings, name, current, maximum):
        asked.append((name, current, maximum))
        return 3

    monkeypatch.setattr(LockMenu, "AskCount", FakeAsk)
    sent: list[tuple[str, str, str, str]] = []
    cfg = FakeConfig()
    cfg.onLockAction = lambda action, which, account, value="": sent.append((action, which, account, value))
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        sub = _Submenu(_LockMenu(win), "mw_extra [Locked] (5/5)")
        next(a for a in sub.actions() if a.text() == "Set counter...").trigger()
        assert asked == [("mw_extra", 5, 5)]
        assert sent == [("set_count", "mw_extra", "0", "3")]
    finally:
        win.close()


def test_CancellingTheCounterDialogSendsNothing(qapp, monkeypatch):
    from automaton_gui.screens.data import LockMenu

    monkeypatch.setattr(LockMenu, "AskCount", lambda *args: None)
    sent: list[tuple] = []
    cfg = FakeConfig()
    cfg.onLockAction = lambda *args: sent.append(args)
    win = LaunchGUI(FAKE_OPTIONS, config=cfg)
    try:
        sub = _Submenu(_LockMenu(win), "mw_extra [Locked] (5/5)")
        next(a for a in sub.actions() if a.text() == "Set counter...").trigger()
        assert sent == []
    finally:
        win.close()


def test_ThemeLoadsFromConfAndPersistsOnPick(qapp, tmp_path):
    # Theme persistence is Python-owned now (no AHK GUI): the saved palette is
    # read from [General] theme= when the menu is built, and a pick writes it
    # back to the conf surgically.
    from automaton_gui.screens.settings.schema.IniFile import IniRead
    from automaton_gui.theme.Theme import theme

    conf = tmp_path / "z.conf"
    conf.write_text("[General]\ntheme=ModernDark\n", encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf)))
    try:
        assert theme.mode == "ModernDark"
        win.SetTheme("Win11Dark")
        assert IniRead(conf, "General", "theme") == "Win11Dark"
    finally:
        win.close()


def test_AccountSettingsSaveRefreshesLaunchWindowsPresetRow(qapp, tmp_path):
    # The launch window's own preset-stage button/checkbox are read once at
    # build time; saving Account settings in a still-open Configuration menu
    # must not leave that button showing stale "not set" state.
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text("[Account0]\r\nmail=a@x.com\r\n", encoding="utf-8")
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\nactiveAccount=0\r\n", encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf), accountsFile=str(accounts)))
    try:
        assert "not set" in win._presetButton.text()
        _Trigger(win, "Configuration", "Account settings")
        editor = win._configEditors[0]

        # the picker writes Accounts.ini immediately on confirm, same as the
        # launch window's own "Preset stage" button
        editor._OpenPresetStagePicker("Account0")
        picker = editor._childEditors[-1]
        pickedType = FAKE_TYPES[0].id
        pickedStage = FAKE_STAGES[pickedType][0]
        picker._SelectTypeById(pickedType)
        picker._SelectStageById(pickedStage.id)
        picker._Confirm()

        editor.Save()

        assert win._presetButton.toolTip() == pickedStage.name
        assert "not set" not in win._presetButton.text()
    finally:
        for editor in getattr(win, "_configEditors", []):
            editor.close()
        win.close()


def test_GeneralSettingsSaveResyncsLaunchWindowsAccountCombo(qapp, tmp_path):
    # activeAccount moved from the launch window's own combo into General
    # settings as a second name dropdown over the same key - changing it there
    # in a still-open Configuration menu must not leave the launch window's
    # combo pointing at the old account.
    accounts = tmp_path / "Accounts.ini"
    accounts.write_text(
        "[Account0]\r\nmail=a@x.com\r\n\r\n[Account1]\r\nmail=b@x.com\r\n", encoding="utf-8"
    )
    conf = tmp_path / "z.conf"
    conf.write_text("[General]\r\nactiveAccount=0\r\n", encoding="utf-8")
    win = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf), accountsFile=str(accounts)))
    try:
        assert win._accountCombo.currentData() == "Account0"

        _Trigger(win, "Configuration", "General settings")
        editor = win._configEditors[0]
        editor._controls["General.activeAccount"].setCurrentIndex(1)  # Account1
        editor.Save()

        assert win._accountCombo.currentData() == "Account1"
    finally:
        for editor in getattr(win, "_configEditors", []):
            editor.close()
        win.close()
