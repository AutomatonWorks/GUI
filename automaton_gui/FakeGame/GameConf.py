"""A stand-in game for the tests: the names the screens read from a game's GameConf, and no more."""

from __future__ import annotations

from automaton_gui.config.Inischema import FindSchema, LoadSchema
from automaton_gui.screens.settings.GeneralTabs import GeneralTabs, LaunchDisplaySettings
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    GameKeySetting,
    GridSection,
    Group,
    HotkeySetting,
    LabeledSection,
    NumberSetting,
    PasswordSetting,
    Setting,
    SettingGroup,
    SettingTab,
    TextSetting,
)
from automaton_gui.screens.settings.schema.SharedSettings import AutomatonControlsTab, GameKeysTab, MacrosTab

APP_NAME = "Fake-Automaton"
GAME_EXE_NAMES = ("FakeGame.exe",)
# the game's id in HoYoPlay, to find its executable; "" for a game that is not there
HOYOPLAY_ID = ""

INI_FILES = LoadSchema(FindSchema(__file__)).FILES
CONF = INI_FILES["conf"]
ACCOUNTS = INI_FILES["accounts"]

ACCOUNT_NAME_KEY = "AccountName"
PRESET_SKIP_KEY = "PresetSkip"
PRESET_TYPE_KEY = "PresetType"
PRESET_STAGE_KEY = "PresetStage"
DAILIES_AREA_DEFAULT = 1
OPTIMIZE_RUNS = True


def GeneralSchema(
    languages: list,
    languageDefault: object,
    launchModes: list,
    accountChoices: list | None = None,
    strings: dict | None = None,
) -> list[SettingTab]:
    return GeneralTabs(
        CONF,
        strings,
        gameExeHelp="Path to the game exe.",
        languages=languages,
        languageDefault=languageDefault,
        launchModes=launchModes,
        accountChoices=accountChoices,
        activeAccountHelp="Which account the automaton runs as.",
    )


def LaunchOptions(strings: dict | None = None) -> list[Setting]:
    return LaunchDisplaySettings(CONF, strings)


def KeybindsSchema(strings: dict | None = None) -> list[SettingTab]:
    return [
        MacrosTab(
            strings,
            LabeledSection("HotkeySettings", "Hotkeys", HotkeySetting("RunHK", "Run", default=CONF.Default("HotkeySettings", "RunHK"))),
        ),
        AutomatonControlsTab(CONF, strings),
        GameKeysTab(
            strings,
            GridSection("GameKeySettings", "Game keys",
                        [GameKeySetting("menu_key", "Menu", default=CONF.Default("GameKeySettings", "menu_key"))]),
        ),
    ]


def AccountSchema(dailiesAreas: list, dailiesDefault: object, strings: dict | None = None) -> list[SettingGroup]:
    return [
        Group(
            "Account",
            [TextSetting(ACCOUNT_NAME_KEY, "Name"), TextSetting("mail", "Mail")],
            [PasswordSetting("passwd", "Password")],
        ),
        Group(
            "Daily run",
            [ChoiceSetting("boost", "Boost", [80, 60], default=ACCOUNTS.Default("Account", "boost")),
             BoolSetting("use_backup", "Use backup", default=ACCOUNTS.Default("Account", "use_backup"))],
            [NumberSetting("column", "Column", default=ACCOUNTS.Default("Account", "column"), min=1, max=8),
             ChoiceSetting("end_screen", "End screen", [[1, "Home"], [0, "Menu"], [2, "Map"]],
                           default=ACCOUNTS.Default("Account", "end_screen"))],
        ),
        Group("Preset stage", [BoolSetting(PRESET_SKIP_KEY, "Skip stage picker", default=0)]),
    ]
