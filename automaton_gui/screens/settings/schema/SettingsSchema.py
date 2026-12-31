from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor

# IniEditor ported from guis/framework/IniEditor.ahk2: the schema-driven .ini/.conf
# editor every config screen (S10-S12) extends. A project declares its settings
# once as a schema and gets a themed editor window - one row per setting, values
# loaded from the file (schema defaults fill the gaps), written back on Save.
#
#   IniEditor(conf_path, [
#       SettingSection("General",
#           ChoiceSetting("log_level", "Log level", ["DEBUG", "INFO", "WARN"], default="INFO"),
#           ChoiceSetting("end_screen", "End screen", [(0, "Bag"), (1, "Events")], default=0),
#           BoolSetting("ignore_locks", "Ignore daily locks", default=0),
#           NumberSetting("launchMode", "Launch mode", default=0, min=0, max=9999),
#           FileSetting("game_exe", "Game executable", filter="Executable (*.exe)"),
#       ),
#   ], columns=2, title="Edit configuration")
#
# Section names are the literal ini [Section] headers; a big section can be split
# across several SettingSection entries sharing the header (LabeledSection gives
# each part its own on-screen title). Choice options are plain values or
# (value, label) pairs, or (value, label, note) with a small note drawn after the label;
# a ChoiceGroup among them heads the options after it. Every setting accepts help= shown as a tooltip on its
# label. PasswordSetting renders masked with a reveal button.
#
# The fields, and the required / disabledBy / enabledBy / shownBy / shownWhen / fixedWhen / choiceWhen / onChange rules, come from one
# engine (editor_fields.py, field_values.py, field_rules.py) that IniEditor and
# AccountManagerGUI share, so every flag here works on both screens.
#
# Storage is behind three hooks (ReadValue / WriteValue / CommitFile) so a json
# backend (S11 Events editor) can reuse the whole widget/dirty/validate machinery
# with different IO. The default backend reads/writes a real ini file through
# IniFile (configparser): only the edited keys change; unrelated keys/sections and
# their order survive, comments do not.


class SettingType:
    BOOL = "bool"            # ON/OFF switch   -> 1 / 0
    NUMBER = "number"        # spin box        -> clamped to min/max
    CHOICE = "choice"        # dropdown        -> one of `values`
    TEXT = "text"            # free-form edit  -> raw string
    PASSWORD = "password"    # masked edit + reveal toggle -> raw string
    FILE = "file"            # path edit + browse button   -> raw string
    DATE = "date"            # date picker     -> YYYYMMDD
    DATERANGE = "daterange"  # two date pickers -> YYYYMMDD-YYYYMMDD
    DATETIME = "datetime"    # local date + time picker -> Unix seconds
    HOTKEY = "hotkey"        # key-capture field -> AHK hotkey string
    GAME_KEY = "gamekey"     # key-capture field -> the key name the macros send to the game
    ROSTER = "roster"        # button opening a list of characters -> the changes from its defaults
    INFO = "info"           # read-only full-width text, never saved


# onChange callbacks drive dependent dropdowns; signature: (editor, section, value) -> None.
# `section` is the ini section of the setting that changed, so a screen showing the same
# schema for several sections (the account settings) knows which sibling to update.
OnChange = Callable[["IniEditor", str, object], None]


@dataclass(frozen=True)
class RosterItem:
    """One character of a RosterSetting; isDefault is whether it starts enabled."""
    id: int
    name: str
    image: str
    rank: str
    isDefault: bool


@dataclass
class Setting:
    type: str
    key: str
    label: str
    default: object = ""
    min: object = None
    max: object = None
    help: str = ""
    filter: str = ""
    required: bool = False
    # transient settings always load their default, are never written, and are
    # read back by the caller (e.g. via on_save) - the AHK transient flag.
    transient: bool = False
    # key of a BOOL setting in the same section; while it is checked this one is greyed out
    disabledBy: str = ""
    # the reverse: greyed out while that BOOL setting is unchecked
    enabledBy: str = ""
    # key of a text/file setting in the same section; this row is hidden while that one is empty
    shownBy: str = ""
    # (key, value) of a CHOICE setting in the same section; this row is hidden unless that one holds value
    shownWhen: tuple = ()
    # CHOICE: (key, value, text) of another CHOICE setting in the same section; while that one holds value, this row
    # is greyed out and shows text, and keeps its own choice. Also on a BOOL in the account form, text after the switch
    fixedWhen: tuple = ()
    # CHOICE: (option, key, value) of another CHOICE setting in the same section; the option is offered only while that
    # one holds value, and a dropdown that had it picked goes to its default
    choiceWhen: tuple = ()
    # NUMBER, account form only: key of a setting earlier in the same row; this field is drawn right after
    # that one's, without its label
    beside: str = ""
    # fixed field width in the account form; 0 = the form's width for the type
    width: int = 0
    # TEXT only: nothing but digits can be typed
    digitsOnly: bool = False
    # CHOICE only, in the settings windows: the dropdown spans the whole field column, as wide as a
    # file field with its Browse button
    fill: bool = False
    # CHOICE only: shown while the saved value matches no option, "" = the generic "Select an option"
    placeholder: str = ""
    # GAME_KEY only: also accept Ctrl / Alt / Shift held with the key
    allowModifiers: bool = False
    # GAME_KEY only: game keys clash with the others of their group only (a menu key may match a battle
    # key); a HOTKEY clashes with every key, since it is pressed while the game is listening too
    conflictGroup: str = ""
    # HOTKEY only: key of a BOOL setting in the same section drawn as a checkbox in front of the field,
    # which greys the field out while unchecked
    toggle: str = ""
    # BOOL only: drawn by the HOTKEY row that names it in `toggle`, so it gets no row of its own
    inline: bool = False
    # BOOL, account form only: a stage button follows, usable while the switch is on. Its pick, always of the type
    # `stageType`, is saved under `stageKey` at once
    stageKey: str = ""
    stageType: int = 0
    # BOOL, account form only: takes the account's section and returns the small text shown after the switch
    status: Callable[[str], str] | None = None
    onChange: OnChange | None = None
    # ROSTER only: the characters, newest first
    roster: list[RosterItem] = field(default_factory=list)
    # filled by NormalizeChoices for CHOICE
    values: list = field(default_factory=list)
    labels: list = field(default_factory=list)
    # small text drawn after each label in the open dropdown, "" for none
    notes: list = field(default_factory=list)
    # (position in `values` of the first option under it, title), one per ChoiceGroup
    groups: list = field(default_factory=list)
    # Settings windows only: what the setting belongs to is not finished yet, its label is red
    notWorking: bool = False
    # Account settings that must stay on the PC, even when their type is remotely editable.
    localOnly: bool = False


@dataclass(frozen=True)
class ChoiceGroup:
    """In a ChoiceSetting's choices: a heading for the options that follow, never a value."""
    title: str


@dataclass
class Section:
    section: str  # literal ini [Section] header
    label: str    # on-screen title, "" draws none
    settings: list[Setting]
    # when set, the settings are drawn as these rows of "label field" pairs sharing one grid
    rows: list[list[Setting]] | None = None
    # when set, the settings are drawn as fields over this palette-tokened SVG (see SvgArt.PALETTE_TOKENS),
    # each centred on its spot ((x, y) as fractions of the art's size); the art names them, so their
    # labels are not drawn
    image: str = ""
    spots: list[tuple[float, float]] | None = None
    # the page column it goes in, counted from 0; None lets the editor balance the columns
    column: int | None = None
    # drawn under all the columns: its title across the page, its settings as wide as the first column
    below: bool = False


@dataclass
class SettingGroup:
    """A titled band of settings laid out as explicit rows.

    Purely visual, unlike Section: every setting still belongs to whatever ini
    section the screen is writing. `rows` is a list of side-by-side settings, so
    a group can put "Column" and "Row" on one line under one "Training target"
    title instead of spelling the prefix out on every label. An empty title
    draws no separator. `tab` is the manager's tab for the group, by its shown
    name; "" keeps it on the General tab."""
    title: str
    rows: list[list[Setting]]
    tab: str = ""


def Group(title: str, *rows: list[Setting], tab: str = "") -> SettingGroup:
    return SettingGroup(title, [list(r) for r in rows], tab)


def NormalizeChoices(s: Setting, choices: list) -> None:
    s.values = []
    s.labels = []
    s.notes = []
    s.groups = []
    for choice in choices:
        if isinstance(choice, ChoiceGroup):
            s.groups.append((len(s.values), choice.title))
        elif isinstance(choice, (list, tuple)):
            s.values.append(choice[0])
            s.labels.append(str(choice[1]))
            s.notes.append(str(choice[2]) if (len(choice) > 2) else "")
        else:
            s.values.append(choice)
            s.labels.append(str(choice))
            s.notes.append("")


def SettingSection(section: str, *settings: Setting) -> Section:
    return Section(section, section, list(settings))


def LabeledSection(section: str, label: str, *settings: Setting) -> Section:
    return Section(section, label, list(settings))


def GridSection(section: str, label: str, *rows: list[Setting]) -> Section:
    return Section(section, label, [s for row in rows for s in row], [list(row) for row in rows])


def ImageSection(section: str, label: str, image: str, *placed: tuple[Setting, float, float]) -> Section:
    """Settings drawn over the SVG `image`, each as (setting, x, y) with x and y fractions of the art."""
    return Section(section, label, [s for s, _, _ in placed], image=image, spots=[(x, y) for _, x, y in placed])


def BoolSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.BOOL, key, label, **o)


def NumberSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.NUMBER, key, label, **o)


def TextSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.TEXT, key, label, **o)


def PasswordSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.PASSWORD, key, label, **o)


def FileSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.FILE, key, label, **o)


def DateSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.DATE, key, label, **o)


def DateRangeSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.DATERANGE, key, label, **o)


def DateTimeSetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.DATETIME, key, label, **o)


def HotkeySetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.HOTKEY, key, label, **o)


def ToggledHotkeySetting(
    key: str, label: str, toggleKey: str, default: object, toggleDefault: object, **o
) -> list[Setting]:
    return [
        BoolSetting(toggleKey, label, default=toggleDefault, inline=True),
        HotkeySetting(key, label, default=default, toggle=toggleKey, **o),
    ]


def GameKeySetting(key: str, label: str, **o) -> Setting:
    return Setting(SettingType.GAME_KEY, key, label, **o)


def RosterSetting(key: str, label: str, roster: list[RosterItem], **o) -> Setting:
    return Setting(SettingType.ROSTER, key, label, roster=roster, **o)


def InfoSetting(key: str, **o) -> Setting:
    return Setting(SettingType.INFO, key, "", **o)


def ChoiceSetting(key: str, label: str, choices: list, **o) -> Setting:
    s = Setting(SettingType.CHOICE, key, label, **o)
    NormalizeChoices(s, choices)
    return s


@dataclass
class SettingTab:
    """One tab of an IniEditor: its own page of sections, laid out in the editor's columns
    unless `columns` sets this tab's own count (1 stacks every section in one column)."""
    label: str
    sections: list[Section]
    columns: int | None = None


def Tab(label: str, *sections: Section, columns: int | None = None) -> SettingTab:
    return SettingTab(label, list(sections), columns)
