"""Fake data + preview builders for the standalone previews and the pytest suites.

Dev/test-only: no runtime screen imports this module. It lives in the package so the GUI
and the game suites share it. Everything here imports the real runtime classes and feeds
them placeholder data (in production the data arrives over WM_COPYDATA from AHK)."""

from __future__ import annotations

import atexit
import itertools
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from automaton_gui.runtime.Game import DAILIES_AREA_DEFAULT
from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor, AccountManagerGUI
from automaton_gui.screens.AgentNotice import AgentNoticeGUI
from automaton_gui.screens.Confirm import ConfirmGUI
from automaton_gui.screens.launch.Launch import LaunchGUI, LaunchItem, TeamItem
from automaton_gui.screens.launch.Macro import MacroItem, MacroMenu, MacroSection
from automaton_gui.screens.settings.ConfigMenu import ConfigMenuData
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.ConfCommon import GeneralEditor, KeybindsEditor
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    DateRangeSetting,
    DateSetting,
    FileSetting,
    InfoSetting,
    NumberSetting,
    PasswordSetting,
    SettingSection,
    TextSetting,
)
from automaton_gui.screens.stages.StageModel import COUNT, Stage, StageDefaults, StageType
from automaton_gui.screens.stages.StageSelect import StageSelectGUI

# the sample files the previews read and write, kept out of the package folder
_FAKE_FILES_DIR = tempfile.TemporaryDirectory(prefix="fake_gui_files_")
atexit.register(_FAKE_FILES_DIR.cleanup)

# ---- Launch ------------------------------------------------------------------

# Mirrors ZZZ's LaunchOption.BUTTONS.
FAKE_OPTIONS = [
    LaunchItem("open_game", "Open the game", "Just starts ZZZ and stops at the login screen so you can log in yourself."),
    LaunchItem("log_in", "Log in", "Starts ZZZ, logs in and leaves you in the open world."),
    LaunchItem("dailies", "Do dailies", "Starts ZZZ, logs in and claims your Battle Pass, mail, and daily missions."),
    LaunchItem(
        "dailies_energy", "Do dailies and battery",
        "Starts ZZZ, logs in, does your dailies, then uses all battery.\nCurrently configured auto-farm stage: Lumina Square",
        preset=True, badge="x2",
    ),
    LaunchItem("outposts", "Do outpost", "Starts ZZZ, logs in and runs your Outpost commissions."),
    LaunchItem("hollow_zero", "Do HZ Withered Domain", "Starts ZZZ, logs in and runs Hollow Zero until this week's rewards are all claimed."),
    LaunchItem(
        "everything", "Do everything",
        "Starts ZZZ, logs in, does your dailies, uses all battery, runs Hollow Zero and completes your Outpost commissions.\n"
        "Currently configured auto-farm stage: Lumina Square",
        preset=True, badge="x2",
    ),
    LaunchItem("everything_all", "Do everything for all",
               "Asks which accounts to play, then does everything on each one with its own settings."),
]

# Placeholder team labels (the real ones are built from each preset's charOrder
# on the AHK side and arrive over IPC).
FAKE_TEAMS = [
    TeamItem(1, "Miyabi, Soukaku and Lucy"),
    TeamItem(2, "Yanagi, Soukaku and Lucy"),
    TeamItem(3, "Yanagi, Burnice and Lucy"),
]


def BuildLaunchPreview() -> LaunchGUI:
    return LaunchGUI(FAKE_OPTIONS, FAKE_TEAMS, currentTeam=2, config=FakeConfig())


# ---- Macro -------------------------------------------------------------------

# Mirrors Sections() from gui/MacroMenu.ahk2 (ids are its snake_case keys).
FAKE_SECTIONS = [
    MacroSection(
        "Individual macros",
        3,
        [
            MacroItem("do_errands", "Do Errands"),
            MacroItem("claim_mail", "Claim Mail"),
            MacroItem("claim_bp", "Claim BP"),
            MacroItem("do_temple", "Do Temple"),
            MacroItem("farm_mats", "Farm Mats"),
            MacroItem("recycle_w_engines", "Recycle W-Engines"),
            MacroItem("dismantle_discs", "Dismantle Discs"),
            MacroItem("do_hollow_zero", "Do Hollow Zero"),
            MacroItem("do_outposts", "Do Outposts"),
            MacroItem("enter_vr_training", "Enter VR Training"),
        ],
    ),
    MacroSection(
        "Combination macros",
        4,
        [
            MacroItem("do_dailies", "Do dailies"),
            MacroItem("do_dailies_energy", "Do dailies and battery"),
            MacroItem("do_everything", "Do everything"),
            MacroItem("clean_inventory", "Clean Inventory"),
        ],
    ),
    MacroSection(
        "Combat team",
        4,
        [
            MacroItem("miyabi_yuzuha_astra", "Miyabi-Yuzuha-Astra"),
            MacroItem("ysg_lucia_zhao", "YSG-Lucia-Zhao"),
            MacroItem("ysg_zhao_sunna", "YSG-Zhao-Sunna"),
            MacroItem("remielle_phoenix_velina", "Remielle-Phoenix-Velina"),
        ],
    ),
]


def BuildMacroPreview() -> MacroMenu:
    return MacroMenu(FAKE_SECTIONS, config=FakeConfig())


# ---- Stage select ------------------------------------------------------------

# Mirrors the StageTypeDatabase / StageDatabase shape (id + name; Notorious Hunt
# is the RUNS unit). Real values arrive over IPC from the AHK stage DB.
# Badges as a live Advanced Bounty sends them: one whole type plus a lone stage of another.
FAKE_TYPES = [
    StageType(1, "Area Patrol", badge="x2"),
    StageType(2, "Basic Material", badge="x2"),
    StageType(7, "Expert Challenge"),
    StageType(6, "Notorious Hunt", unit=COUNT, minAmount=1, maxAmount=9),
]

FAKE_STAGES = {
    1: [
        Stage(1, "Lumina Square", badge="x2"),
        Stage(2, "Sixth Street", badge="x2"),
        Stage(3, "Brant Quarter", badge="x2"),
    ],
    2: [
        Stage(10, "Inferno Reap", badge="x2"),
        Stage(11, "Frostbite Abyss"),
        Stage(12, "Pure Static"),
        Stage(13, "Tidal Resonance"),
    ],
    7: [
        Stage(20, "Notorious: Typhon"),
        Stage(21, "Notorious: Newborn Dead"),
    ],
    6: [
        Stage(30, "Hunt: Pompey"),
        Stage(31, "Hunt: Doppelganger"),
    ],
}

FAKE_DEFAULTS = StageDefaults(typeID=1, stageID=1, amount=240)


def BuildStageSelectPreview() -> StageSelectGUI:
    return StageSelectGUI(FAKE_TYPES, FAKE_STAGES, FAKE_DEFAULTS)


# ---- Confirm dialog ----------------------------------------------------------

FAKE_CONFIRM_MESSAGE = (
    "The following was selected:\n\n"
    "Type\t\t\tArea Patrol\n"
    "Stage\t\t\tWind & Pyrois\n"
    "Dailies and battery:\tEnabled\n"
    "Coffee:\t\t\tSpecial (+80)\n"
    "Inputted battery:\t\t160\n"
    "Total battery:\t\t240\n"
    "Battery Runs:\t\t[40, 40, 40, 40, 40, 40]\n\n"
    "Proceed?"
)


def BuildConfirmPreview() -> ConfirmGUI:
    return ConfirmGUI("Confirmation", FAKE_CONFIRM_MESSAGE)


# ---- Agent notice ------------------------------------------------------------

_FAKE_CHARACTERS = Path(__file__).parent.parent / "FakeGame" / ".img" / "characters"


def BuildAgentNoticePreview() -> AgentNoticeGUI:
    suggestions = [{"name": name, "image": str(_FAKE_CHARACTERS / f"{name}.png")} for name in ("Two", "Three")]
    return AgentNoticeGUI(
        "Hollow Zero",
        "One is not supported in Hollow Zero",
        'Choose a supported agent, or enable One in "Account settings \u2192 Hollow Zero agents".',
        image=str(_FAKE_CHARACTERS / "One.png"),
        suggestionsTitle="Try one of these",
        suggestions=suggestions,
    )


# ---- Config editor (generic) -------------------------------------------------

FAKE_SCHEMA = [
    SettingSection(
        "General",
        ChoiceSetting("log_level", "Log level", ["DEBUG", "INFO", "WARN", "ERROR"], default="INFO"),
        ChoiceSetting("end_screen", "End screen", [(0, "Inventory"), (1, "Events"), (2, "Map")], default=0),
        BoolSetting("ignore_locks", "Ignore daily locks", default=0),
        NumberSetting("retry_count", "Retry count", default=3, min=0, max=99),
        TextSetting("game_title", "Game window title", default="ZenlessZoneZero"),
        FileSetting("game_exe", "Game executable", filter="Executables (*.exe)"),
    ),
    SettingSection(
        "Account",
        ChoiceSetting(
            "region", "Region", [("eu", "Europe"), ("na", "America"), ("asia", "Asia")],
            default="", required=True,
        ),
        TextSetting("mail", "Account e-mail"),
        PasswordSetting("password", "Password"),
    ),
    SettingSection(
        "Schedule",
        DateSetting("anchor_date", "Anchor date", default="20260101"),
        DateRangeSetting("event_window", "Event window", default="20260601-20260630"),
        NumberSetting("daily_limit", "Daily energy limit", default=240, min=0, max=9999),
        InfoSetting("note", default="Times are local. Leave the limit at 0 to disable."),
    ),
]


def BuildConfigEditorPreview() -> IniEditor:
    sample = Path(_FAKE_FILES_DIR.name) / "_preview_sample.conf"
    return IniEditor(sample, FAKE_SCHEMA, columns=2, title="ZZZ Automaton | Configuration")


# ---- Dynamic AHK-derived choices (General / Rush / Account dropdowns) ---------

FAKE_LANGUAGES = ["English", "Espanol", "Francais", "Deutsch", "Portugues"]
FAKE_LANGUAGE_DEFAULT = "English"
FAKE_LAUNCH_MODES = ([[option.id, option.label] for option in FAKE_OPTIONS]
                     + [["launch_menu", "Ask every time"]])

FAKE_DAILIES_AREAS = [[1, "Sixth Street"], [2, "Waifei"], [3, "Roscaelifer"]]


def BuildGeneralPreview() -> IniEditor:
    sample = Path(_FAKE_FILES_DIR.name) / "_preview_general.conf"
    return GeneralEditor(
        sample,
        languages=FAKE_LANGUAGES,
        languageDefault=FAKE_LANGUAGE_DEFAULT,
        launchModes=FAKE_LAUNCH_MODES,
    )


def BuildKeybindsPreview() -> IniEditor:
    sample = Path(_FAKE_FILES_DIR.name) / "_preview_keybinds.conf"
    return KeybindsEditor(sample)


# ---- Account manager (accordion) ---------------------------------------------

FAKE_ACCOUNTS_INI = """[Account0]
mail=player.one@example.com
passwd=hunter2
coffee=80
DailiesArea=2
trainingTarget_column=0
trainingTarget_row=0
promoter_column=1
promoter_row=1
auto_temple=0
max_cards_per_run=5
end_screen=0
MiyabiTeam=3
YsgTeam=0
YsgTeam2=0
Miyabi=2
YeShunguang=0

[Account2]
mail=alt.account@example.com
passwd=correcthorse
coffee=60
DailiesArea=1
promoter_column=2
promoter_row=1
end_screen=2
"""


def BuildAccountManagerPreview() -> AccountManagerGUI:
    sample = Path(_FAKE_FILES_DIR.name) / "_preview_accounts.ini"
    sample.write_bytes(FAKE_ACCOUNTS_INI.encode("utf-8"))
    return AccountManagerEditor(
        sample,
        dailiesAreas=FAKE_DAILIES_AREAS,
        dailiesDefault=DAILIES_AREA_DEFAULT,
        stageTypes=FAKE_TYPES,
        stageStages=FAKE_STAGES,
    )


# ---- Config menu bar (Configuration/Locks/Theme/Help) ------------------------

FAKE_LOCK_CATALOG = [
    {"id": "dailies", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": False},
    {"id": "ridu_weekly", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": False},
    {"id": "temple", "reset": "cooldown", "cooldown_hours": 20, "quota": None, "internal": False},
    {"id": "mw_extra", "reset": "daily", "cooldown_hours": 0, "quota": {"max": 5, "period": "weekly"}, "internal": False},
    {"id": "bounty", "reset": "daily", "cooldown_hours": 0, "quota": None, "internal": True},
]


def _Stamp(moment: datetime) -> str:
    return moment.strftime("%Y%m%d%H%M%S")


def _FakeLockState(hoursLeft: int, count: int = 0, by: str = "run", definition: dict | None = None) -> dict:
    now = datetime.now()
    held = hoursLeft > 0
    return {
        "locked_at": _Stamp(now - timedelta(hours=1)) if held else "",
        "unlocks_at": _Stamp(now + timedelta(hours=hoursLeft)) if held else "",
        "count": count,
        "count_resets_at": _Stamp(now + timedelta(days=3)) if count else "",
        "ignore_enabled": False,
        "definition": definition,
        "history": [{"at": _Stamp(now - timedelta(hours=1)), "action": "lock", "by": by, "count": count}] if held else [],
    }


_fakeLocksCount = itertools.count()


def WriteFakeLocks(path: Path | None = None) -> str:
    """A Locks.json like the one AHK writes, with the stamps relative to now."""
    if path is None:
        path = Path(_FAKE_FILES_DIR.name) / f"Locks{next(_fakeLocksCount)}.json"
    root = {
        "version": 1,
        "accounts": {
            "0": {
                "dailies": _FakeLockState(5),
                "temple": _FakeLockState(19, by="menu"),
                "mw_extra": _FakeLockState(40, count=5, definition={
                    "reset": "daily", "cooldown_hours": 0, "count_enabled": True, "count_max": 5,
                    "count_period": "weekly", "internal": False, "group": "",
                }),
            },
            "1": {
                "ridu_weekly": _FakeLockState(7),
                "temple": _FakeLockState(3),
                "mw_extra": _FakeLockState(0, count=2),
            },
        },
    }
    Path(path).write_text(json.dumps(root), encoding="utf-8")
    return str(path)


def FakeConfig(
    confFile: str = "_preview.conf",
    savFile: str = "_preview.sav",
    accountsFile: str = "_preview_accounts.ini",
    locksFile: str | None = None,
) -> ConfigMenuData:
    return ConfigMenuData(
        confFile=confFile,
        savFile=savFile,
        accountsFile=accountsFile,
        logFile="_preview.log",
        repoUrl="https://github.com/AutomatonWorks/ZZZ-Automaton",
        languages=FAKE_LANGUAGES,
        languageDefault=FAKE_LANGUAGE_DEFAULT,
        launchModes=FAKE_LAUNCH_MODES,
        dailiesAreas=FAKE_DAILIES_AREAS,
        dailiesDefault=DAILIES_AREA_DEFAULT,
        stageTypes=FAKE_TYPES,
        stageStages=FAKE_STAGES,
        locks=FAKE_LOCK_CATALOG,
        locksFile=WriteFakeLocks() if locksFile is None else locksFile,
    )
