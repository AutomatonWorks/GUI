"""The fake game's INI files: just the keys the GUI screens and the commons read their defaults from."""

from automaton_gui.config.Inischema import IniFile, Key, RenameKey, Section, SetKey
from automaton_gui.config.SharedKeys import (
    SETUP_DONE_KEY,
    BackupKeys,
    ContextActionKeys,
    DevKeys,
    HoldClickKeys,
    LaunchDisplayKeys,
    OverlayHotkeyKeys,
    OverlayKeys,
    SetupKeys,
)

CONF = IniFile(
    version=2,
    sections=[
        Section("General", [
            Key("game_exe", ""),
            *LaunchDisplayKeys(),
            Key("log_level", "INFO"),
            Key("language", "en"),
            Key("theme", "Win11Light"),
            Key("launchMode", "launch_menu"),
            Key("show_report", 1),
            *OverlayKeys(),
            Key("activeAccount", 0),
            *SetupKeys(),
        ]),
        Section("GameKeySettings", [Key("menu_key", "m")]),
        Section("HotkeySettings", [
            Key("RunHK", "F7"),
            Key("MacroMenuHK", "Home"),
            Key("PauseHK", "Pause"),
            Key("ReloadHK", "Insert"),
            Key("ExitHK", "Delete"),
            *OverlayHotkeyKeys(),
            *HoldClickKeys(),
            *ContextActionKeys(),
        ]),
        Section("Backups", BackupKeys()),
        Section("Dev", DevKeys()),
    ],
    migrations={
        # a conf from before the setup wizard belongs to an install that is already set up
        1: [SetKey("General", SETUP_DONE_KEY, 1)],
        2: [RenameKey("General", "game_path", "game_exe")],
    },
)

ACCOUNTS = IniFile(
    sections=[
        Section("Account", [
            Key("AccountName", ""),
            Key("mail", ""),
            Key("passwd", "", secret=True),
            Key("boost", 80),
            Key("use_backup", 0),
            Key("column", 1),
            Key("end_screen", 1),
            Key("PresetSkip", 0),
            Key("PresetType", 0),
            Key("PresetStage", 0),
        ], repeated=True),
        Section("Accounts", [Key("nextId", 0)]),
    ],
)

SAV = IniFile(sections=[Section("State", [Key("StageID", 1)])])

FILES = {"conf": CONF, "accounts": ACCOUNTS, "sav": SAV}
