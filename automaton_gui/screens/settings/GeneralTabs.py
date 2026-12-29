"""The General settings window: its three tabs and the rows every game shares.
Each game's GameConf.general_schema() calls GeneralTabs() and slots its own rows in."""

from __future__ import annotations

from dataclasses import replace

from automaton_gui.config.Displays import Display, ListDisplays
from automaton_gui.config.Inischema import IniFile
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceGroup,
    ChoiceSetting,
    FileSetting,
    LabeledSection,
    NormalizeChoices,
    Section,
    Setting,
    SettingTab,
    Tab,
)
from automaton_gui.screens.settings.schema.SharedSettings import (
    LOG_LEVELS,
    CaptureOverlaySection,
    DevToggleSection,
    OverlaySettings,
)

# Same resolutions as SupportedResolutions in automaton_commons.screen.capture.LibScreen, grouped by aspect ratio:
# the widest group first, and inside each group the most pixels first
LAUNCH_RESOLUTIONS = [
    ("21:9", [("UW-QHD", 3440, 1440), ("UW-FHD", 2560, 1080)]),
    ("16:9", [("4K", 3840, 2160), ("QHD", 2560, 1440), ("FHD", 1920, 1080)]),
    ("16:10", [("WQXGA", 2560, 1600), ("WUXGA", 1920, 1200)]),
]

# launch_resolution's value for the monitor's own size, read when the game starts
NATIVE_RESOLUTION = "native"


def GeneralTabs(
    conf: IniFile,
    strings: dict | None,
    *,
    gameExeHelp: str,
    languages: list,
    languageDefault: object,
    launchModes: list,
    accountChoices: list | None,
    activeAccountHelp: str,
    languageHelp: str = "Language for detection strings and labels.",
    launchExtras: tuple | list = (),
    automatonSections: tuple | list = (),
    advancedExtras: tuple | list = (),
) -> list[SettingTab]:
    """Game & launch / Automaton / Advanced. launchExtras go after the game executable,
    automatonSections (the game's own [Section]s) under the columns of the Automaton tab, advancedExtras after the log level."""
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    return [
        Tab(
            Gt("tab_launch", "Game & launch"),
            LaunchSection(conf, strings, gameExeHelp, launchExtras),
        ),
        Tab(
            Gt("tab_automaton", "Automaton"),
            replace(StartSection(conf, strings, languages, languageDefault, languageHelp, launchModes, accountChoices,
                                 activeAccountHelp), column=0),
            replace(FeedbackSection(conf, strings), column=1),
            *(replace(section, below=True) for section in automatonSections),
            columns=2,
        ),
        AdvancedTab(conf, strings, advancedExtras),
    ]


def AdvancedTab(conf: IniFile, strings: dict | None, extras: tuple | list) -> SettingTab:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    logging = LabeledSection(
        "General",
        "",
        ChoiceSetting(
            "log_level",
            Gt("log_level.label", "Log level"),
            LOG_LEVELS,
            default=conf.Default("General", "log_level"),
            fill=True,
            help=Gt("log_level.help", "Minimum severity that gets written to the log."),
        ),
        *extras,
    )
    return Tab(
        Gt("tab_advanced", "Advanced"),
        replace(logging, column=0),
        replace(DevToggleSection(conf, strings), column=0),
        replace(CaptureOverlaySection(conf, strings), column=1),
        columns=2,
    )


def LaunchSection(conf: IniFile, strings: dict | None, gameExeHelp: str, launchExtras: tuple | list) -> Section:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    return LabeledSection(
        "General",
        "",
        FileSetting(
            "game_exe",
            Gt("game_exe.label", "Game executable"),
            filter=T(strings, "common.exe_filter", "Executable (*.exe)"),
            help=Gt("game_exe.help", gameExeHelp),
        ),
        *launchExtras,
        *LaunchDisplaySettings(conf, strings),
    )


def StartSection(
    conf: IniFile,
    strings: dict | None,
    languages: list,
    languageDefault: object,
    languageHelp: str,
    launchModes: list,
    accountChoices: list | None,
    activeAccountHelp: str,
) -> Section:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    return LabeledSection(
        "General",
        "",
        ChoiceSetting(
            "language",
            Gt("language.label", "Language"),
            languages,
            default=languageDefault,
            fill=True,
            help=Gt("language.help", languageHelp),
        ),
        ChoiceSetting(
            "launchMode",
            Gt("launch_mode.label", "Launch mode"),
            launchModes,
            default=conf.Default("General", "launchMode"),
            fill=True,
            help=Gt("launch_mode.help", "The way the game is launched when the script starts."),
        ),
        ChoiceSetting(
            "activeAccount",
            Gt("active_account.label", "Active account"),
            accountChoices or [("0", "Account0")],
            default=str(conf.Default("General", "activeAccount")),
            fill=True,
            help=Gt("active_account.help", activeAccountHelp),
        ),
    )


def FeedbackSection(conf: IniFile, strings: dict | None) -> Section:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    return LabeledSection(
        "General",
        "",
        BoolSetting(
            "show_report",
            Gt("show_report.label", "Show report after macros"),
            default=conf.Default("General", "show_report"),
            help=Gt("show_report.help", "Show a report at the end of a macro to see what it has done."),
        ),
        *OverlaySettings(conf, strings),
    )


def LaunchDisplaySettings(conf: IniFile, strings: dict | None = None) -> list[Setting]:
    def Gt(key: str, default: str) -> str:
        return T(strings, f"general_settings.{key}", default)

    lastUsed = ("", Gt("launch_default", "Last used"))
    unlockerNote = Gt("launch_unlocker_note", "Not applied when Genshin starts through the FPS Unlocker, which has its own settings.")

    def ResolutionChoices(display: Display | None) -> list:
        nativeSize = f"{display.width}x{display.height}" if ((display is not None) and (display.width > 0)) else ""
        native = (NATIVE_RESOLUTION, Gt("launch_native", "Native resolution"), nativeSize)
        return [lastUsed, native, *ResolutionsFitting(display)]

    def OnDisplayChange(editor, section: str, displayPath: object) -> None:
        editor.SetChoices(f"{section}.launch_resolution", ResolutionChoices(_TargetDisplay(ListDisplays(), str(displayPath))))

    return [
        ChoiceSetting(
            "launch_display",
            Gt("launch_display.label", "Launch display"),
            [lastUsed, *((d.path, d.label) for d in ListDisplays())],
            default=conf.Default("General", "launch_display"),
            fill=True,
            placeholder=Gt("launch_display.missing", "Saved monitor (not connected)"),
            help=Gt("launch_display.help", "Monitor the game starts on.") + "\n" + unlockerNote,
            onChange=OnDisplayChange,
        ),
        ChoiceSetting(
            "launch_resolution",
            Gt("launch_resolution.label", "Launch resolution"),
            # every resolution so any saved one loads; the display's onChange narrows the list right after
            ResolutionChoices(None),
            default=conf.Default("General", "launch_resolution"),
            fill=True,
            help=Gt("launch_resolution.help", "Resolution the game starts at.") + "\n" + unlockerNote,
        ),
        BoolSetting(
            "launch_borderless",
            Gt("launch_borderless.label", "Borderless window"),
            default=conf.Default("General", "launch_borderless"),
            help=Gt("launch_borderless.help", "Start the game as a window without borders instead of fullscreen.") + "\n" + unlockerNote,
        ),
    ]


def RelistDisplays(display: Setting) -> None:
    """The connected monitors as the launch display's choices, after its "Last used"."""
    NormalizeChoices(display, [(display.values[0], display.labels[0]), *((d.path, d.label) for d in ListDisplays())])


def _TargetDisplay(displays: list[Display], path: str) -> Display | None:
    """The chosen monitor; with "Last used" the primary one, where the game opens unless told otherwise."""
    for display in displays:
        if (display.path == path) if path else display.primary:
            return display
    return None


def ResolutionName(resolution: str) -> str:
    """"UW-QHD" for "3440x1440", the size itself when it has no name."""
    for _aspect, members in LAUNCH_RESOLUTIONS:
        for name, width, height in members:
            if resolution == f"{width}x{height}":
                return name
    return resolution


def ResolutionsFitting(display: Display | None) -> list:
    """LAUNCH_RESOLUTIONS no bigger than the monitor's desktop, all of them when its size is unknown."""
    known = (display is not None) and (display.width > 0)
    choices = []
    for aspect, members in LAUNCH_RESOLUTIONS:
        fitting = [(name, w, h) for name, w, h in members
                   if (not known) or ((w <= display.width) and (h <= display.height))]
        if fitting:
            choices.append(ChoiceGroup(aspect))
            choices.extend((f"{w}x{h}", f"{w}x{h}", name) for name, w, h in fitting)
    return choices
