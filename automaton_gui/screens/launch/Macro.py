from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor, QMouseEvent
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.config.SharedKeys import TEAM_HOVER_DEFAULT, TEAM_HOVER_KEY
from automaton_gui.framework.layout.Anchor import CenterWindow
from automaton_gui.framework.layout.TabOrder import ChainTabOrder
from automaton_gui.framework.layout.Window import FIXED_SIZE_DIALOG_FLAGS, GuiApp
from automaton_gui.framework.Portrait import FittingPortraitPx, Portraits
from automaton_gui.framework.Widgets import ApplyFont, SectionDivider
from automaton_gui.ipc import Message, Notify, Reply
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.I18n import T
from automaton_gui.runtime.Version import VersionedTitle
from automaton_gui.screens.About import FOOTER_CORNER_MARGINS, WithVersionFooter
from automaton_gui.screens.accounts.AccountSelect import AccountSelectGUI
from automaton_gui.screens.launch.GameWindowBox import GameWindowBox
from automaton_gui.screens.launch.MacroButton import MacroButton, TeamButton
from automaton_gui.screens.launch.PresetRow import PresetRowMixin
from automaton_gui.screens.launch.TeamHover import HoverStyle, HoverStyleOf, TeamArt
from automaton_gui.screens.settings.schema.IniFile import IniRead
from automaton_gui.screens.teams.DefaultTeamRow import DefaultTeamRowMixin

# ---- layout constants (edit these to restyle this screen) ----
ROOT_MARGINS = (gc.MARGIN_SCREEN_SIDE, 16, gc.MARGIN_SCREEN_SIDE, 30)
ROOT_SPACING = gc.SPACING_SCREEN
HEADING_FONT_SIZE = 28
SECTION_GRID_SPACING = 8
MACRO_BUTTON_MIN_HEIGHT = 66
MACRO_BUTTON_FONT_SIZE = 12
MACRO_PORTRAIT_MAX_PX = 104
SECTION_NOTE_FONT_SIZE = 13

HELP_DIALOG_WIDTH = 500
HELP_DIALOG_HEIGHT = 520
HELP_ROOT_MARGINS = (20, 15, 20, 15)
HELP_ROOT_SPACING = 12
HELP_TITLE_FONT_SIZE = 14
HELP_HEADER_FONT_SIZE = gc.APP_FONT_POINT_SIZE

# MacroMenu ported from guis/MacroMenu.ahk2: the macro launcher. Button sections
# built from ONE data table (Sections() in the AHK) - each section is a titled
# grid of macro buttons. Single-click chooses (run=false: AHK confirms first),
# double-click runs straight away (run=true), matching the AHK GuiEvent.CLICK vs
# DOUBLECLICK split where single-click popped a confirm MsgBox and double-click
# ran immediately.
#
# Python stays dumb: the sections arrive as constructor data, and the chosen
# macro reports out through a callback so the IPC glue (OpenMacroGui) maps it
# onto `macro_chosen {id, run}` without the window knowing the channel exists.


@dataclass(frozen=True)
class MacroItem:
    id: str
    label: str
    # image paths shown in a row instead of the label (a team's agents)
    portraits: tuple[str, ...] = ()
    tooltip: str = ""
    enabled: bool = True


@dataclass(frozen=True)
class MacroSection:
    title: str
    columns: int
    items: list[MacroItem] = field(default_factory=list)
    # buttons per row; empty = `columns` per row
    rows: list[int] = field(default_factory=list)
    # a line shown over the buttons (Genshin's navigation: where the player is now)
    note: str = ""


class MacroMenu(PresetRowMixin, DefaultTeamRowMixin, GuiApp):
    accessKeys = True
    winWidth = 900
    winHeight = 760

    def __init__(
        self,
        sections: list[MacroSection],
        onChoose: Callable[[str, bool], None] | None = None,
        onCancel: Callable[[], None] | None = None,
        config=None,
        parent: QWidget | None = None,
        title: str | None = None,
        heading: str | None = None,
        showHelp: bool = True,
        showPresetRow: bool = False,
        showAccountSwitcher: bool = True,
        onRefresh: Callable[[], None] | None = None,
        onOpenAccounts: Callable[[], None] | None = None,
        onChooseAccount: Callable[[int], None] | None = None,
        onGameWindow: Callable[[dict], None] | None = None,
        gameWindow: dict | None = None,
    ) -> None:
        self._sections = list(sections)
        self._onChoose = onChoose
        self._onCancel = onCancel
        self._onRefresh = onRefresh
        self._onOpenAccounts = onOpenAccounts
        self._onChooseAccount = onChooseAccount
        self._onGameWindow = onGameWindow
        self._gameWindow = gameWindow or {}
        self._gameWindowBox: GameWindowBox | None = None
        self._accountSelect: AccountSelectGUI | None = None
        self._config = config
        self._hoverStyle = self._SavedHoverStyle()
        self._picked = False
        self._buttons: list[MacroButton] = []
        self._grids: list[QGridLayout] = []
        self._sectionBoxes: list[QWidget] = []
        self._notes: list[QLabel] = []
        self._heading = heading
        self._showHelp = showHelp
        self._showPresetRow = showPresetRow
        self._showAccountSwitcher = showAccountSwitcher
        strings = config.strings if config else None
        # title/heading overrides let a second, structurally identical menu (e.g.
        # Genshin's Navigation teleport menu) reuse this screen without colliding
        # on the shared "macro.*" strings.
        self.title = title or T(strings, "macro.title", f"{game_conf.APP_NAME} | Macro menu")
        super().__init__(parent, strings=strings)

    # The shared config menu bar (ported from ZzzGui.Menu) lives on this entry
    # window; build it when the host supplied the config data, else just the
    # base Theme menu (the payload-less preview/manual-poke path).
    def Menu(self) -> None:
        if self._config is not None:
            from automaton_gui.screens.settings.ConfigMenu import BuildConfigMenus

            BuildConfigMenus(self, self._config)
        else:
            super().Menu()

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)

        if self._showHelp:
            helpRow = QHBoxLayout()
            helpRow.addStretch(1)
            helpButton = QPushButton(self.T("macro.help_button", "HELP"))
            helpButton.clicked.connect(self._OpenHelp)
            helpRow.addWidget(helpButton)
            root.addLayout(helpRow)

        heading = QLabel(self._heading or self.T("macro.heading", "Macro menu"))
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ApplyFont(heading, HEADING_FONT_SIZE, bold=True)
        root.addWidget(heading)

        presetRow = self._PresetRow() if self._showPresetRow else None
        teamRow = self._DefaultTeamRow()
        if presetRow is not None or teamRow is not None:
            for row in (presetRow, teamRow):
                if row is not None:
                    centered = QHBoxLayout()
                    centered.addStretch(1)
                    centered.addLayout(row)
                    centered.addStretch(1)
                    root.addLayout(centered)

        for section in self._sections:
            root.addWidget(self._SectionBox(section))
        self._ShowFilledSections()

        root.addStretch(1)
        # only the menu whose macro side answers for the game's window has the button
        windowButton = None
        if self._onGameWindow is not None:
            windowButton = QPushButton()
        self.setCentralWidget(WithVersionFooter(central, windowButton))
        if windowButton is not None:
            self._gameWindowBox = GameWindowBox(windowButton, self.centralWidget(), self._onGameWindow, self._strings)
            self._gameWindowBox.ShowOnButton(self._gameWindow)

    def ShowGameWindow(self, state: dict) -> None:
        if self._gameWindowBox is not None:
            self._gameWindowBox.Answer(state)

    def FollowGame(self) -> None:
        """Over the game on its new monitor and in front, the mouse on the same spot of the menu as before."""
        mouse = QCursor.pos()
        before = self.frameGeometry()
        CenterWindow(self)
        # a mouse the user took elsewhere meanwhile stays there
        if before.contains(mouse):
            QCursor.setPos(self.frameGeometry().topLeft() + (mouse - before.topLeft()))
        self.BringToFront()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._gameWindowBox is not None:
            self._gameWindowBox.hide()
        super().mousePressEvent(event)

    def _SectionBox(self, section: MacroSection) -> QWidget:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(ROOT_SPACING)
        layout.addWidget(SectionDivider(section.title))
        note = QLabel()
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ApplyFont(note, SECTION_NOTE_FONT_SIZE)
        self._notes.append(note)
        layout.addWidget(note)
        self._ShowNote(note, section)
        grid = QGridLayout()
        grid.setSpacing(SECTION_GRID_SPACING)
        self._grids.append(grid)
        self._FillGrid(grid, section)
        layout.addLayout(grid)
        self._sectionBoxes.append(box)
        return box

    @staticmethod
    def _ShowNote(note: QLabel, section: MacroSection) -> None:
        note.setText(section.note)
        note.setVisible(bool(section.note))

    # A section whose buttons are all hidden (e.g. no team enabled) drops out with its title
    def _ShowFilledSections(self) -> None:
        for box, section in zip(self._sectionBoxes, self._sections):
            box.setVisible(bool(section.items))

    def _ClearGrid(self, grid: QGridLayout) -> None:
        for col in range(grid.columnCount()):
            grid.setColumnStretch(col, 0)
        while grid.count():
            widget = grid.takeAt(0).widget()
            if widget is not None:
                self._buttons.remove(widget)
                widget.deleteLater()

    def SetLocks(self, locks: list) -> None:
        if self._config is not None:
            self._config.locks = locks

    def SetSections(self, sections: list[MacroSection]) -> None:
        """Rebuild only the sections whose buttons changed, in place."""
        if len(sections) != len(self._sections):
            return
        hoverStyle = self._SavedHoverStyle()
        hoverChanged = (hoverStyle is not self._hoverStyle)
        self._hoverStyle = hoverStyle
        for index, (grid, note, old, new) in enumerate(zip(self._grids, self._notes, self._sections, sections)):
            if (old != new) or (hoverChanged and any(item.portraits for item in new.items)):
                self._ShowNote(note, new)
                self._ClearGrid(grid)
                self._FillGrid(grid, new)
                self._sections[index] = new
        self._ShowFilledSections()
        ChainTabOrder([grid.itemAt(index).widget() for grid in self._grids for index in range(grid.count())])

    def RefreshHoverStyle(self) -> None:
        self.SetSections(list(self._sections))

    def _FillGrid(self, grid: QGridLayout, section: MacroSection) -> None:
        columns = max(1, section.columns)
        # each row spans the full width: grid cells are the lcm of the row sizes, a button spans its share
        placements = []
        if section.rows:
            columns = math.lcm(*section.rows)
            for row, count in enumerate(section.rows):
                span = columns // count
                for index in range(count):
                    placements.append((row, index * span, span))
        else:
            for slot in range(len(section.items)):
                placements.append((slot // columns, slot % columns, 1))
        for (row, col, span), item in zip(placements, section.items):
            button = self._Button(section, item)
            button.setToolTip(item.tooltip)
            button.setEnabled(item.enabled)
            button.singleClicked.connect(
                lambda macroId=item.id: self._Pick(macroId, False)
            )
            button.doubleClicked.connect(
                lambda macroId=item.id: self._Pick(macroId, True)
            )
            self._buttons.append(button)
            grid.addWidget(button, row, col, 1, span)
            if isinstance(button, TeamButton):
                grid.setAlignment(button, Qt.AlignmentFlag.AlignCenter)
        for col in range(columns):
            grid.setColumnStretch(col, 1)

    def _Button(self, section: MacroSection, item: MacroItem) -> MacroButton:
        if item.portraits:
            height = self._PortraitPx(section, len(item.portraits))
            strip = Portraits(item.portraits, height)
            if strip is not None:
                singles = [Portraits([path], height) for path in item.portraits]
                portraits = tuple(single for single in singles if (single is not None))
                return TeamButton(item.label, TeamArt(strip, portraits, item.tooltip or item.label), self._hoverStyle)
        button = MacroButton(item.label)
        button.setMinimumHeight(MACRO_BUTTON_MIN_HEIGHT)
        ApplyFont(button, MACRO_BUTTON_FONT_SIZE)
        return button

    def _SavedHoverStyle(self) -> HoverStyle:
        if self._config is None:
            return HoverStyleOf(TEAM_HOVER_DEFAULT)
        return HoverStyleOf(IniRead(self._config.confFile, "General", TEAM_HOVER_KEY, TEAM_HOVER_DEFAULT).strip())

    # One size for the section, from its fullest row
    def _PortraitPx(self, section: MacroSection, count: int) -> int:
        perRow = max(section.rows) if section.rows else max(1, section.columns)
        sides = ROOT_MARGINS[0] + ROOT_MARGINS[2] + FOOTER_CORNER_MARGINS[0] + FOOTER_CORNER_MARGINS[2]
        rowWidth = self.winWidth - sides - ((perRow - 1) * SECTION_GRID_SPACING)
        return FittingPortraitPx((rowWidth // perRow) - (2 * self._hoverStyle.sides), count, MACRO_PORTRAIT_MAX_PX)

    def _Pick(self, macroId: str, run: bool) -> None:
        if self._DefaultTeamMissing():
            self._defaultTeamCombo.showPopup()
            return
        self._picked = True
        # closed first: the macro side brings the game to the front as soon as it hears the pick
        self.close()
        if self._onChoose is not None:
            self._onChoose(macroId, run)

    # The macro side answers with the accounts, which ShowAccounts opens over this menu
    def _OpenAccountSwitcher(self) -> None:
        if self._onOpenAccounts is not None:
            self._onOpenAccounts()

    def ShowAccounts(self, data: dict) -> AccountSelectGUI:
        if self._accountSelect is not None:
            return self._accountSelect
        window = AccountSelectGUI(data, onChoose=self._PickAccount, onCancel=self._AccountsCancelled, parent=self,
                                  config=self._config, onRefresh=self._AccountsEdited)
        window.setWindowModality(Qt.WindowModality.WindowModal)
        window.ShowCentered()
        self._accountSelect = window
        return window

    # Account settings were saved from the switcher: this menu shows them too
    def _AccountsEdited(self) -> None:
        self.RequestRefresh()
        self._SyncAccountCombo()
        self._OpenAccountSwitcher()

    # The host deletes closed windows, so a closed switcher is not kept
    def _AccountsCancelled(self) -> None:
        self._accountSelect = None

    def _PickAccount(self, slot: int) -> None:
        self._picked = True
        self.close()
        if self._onChooseAccount is not None:
            self._onChooseAccount(slot)

    def _RefreshPresetRow(self) -> None:
        super()._RefreshPresetRow()
        self._ReloadDefaultTeam()

    def RequestRefresh(self) -> bool:
        if self._onRefresh is None:
            return False
        self._onRefresh()
        return True

    def _OpenHelp(self) -> None:
        MacroHelpDialog(self, strings=self._strings).exec()

    # Dismissing with no pick (Escape, X) reports a plain close. The AHK window
    # called ExitApp here; in the split architecture Python only reports it.
    def OnClose(self) -> bool:
        if not self._picked and self._onCancel is not None:
            self._onCancel()
        return False


class MacroHelpDialog(QDialog):
    """The HELP page ported from MacroMenu.OpenHelpPage - a static explainer of
    the macro categories."""

    def __init__(self, parent: QWidget | None = None, strings: dict | None = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(FIXED_SIZE_DIALOG_FLAGS)
        self.setWindowTitle(VersionedTitle(T(strings, "macro.help.window_title", "Help")))
        self.resize(HELP_DIALOG_WIDTH, HELP_DIALOG_HEIGHT)

        root = QVBoxLayout(self)
        root.setContentsMargins(*HELP_ROOT_MARGINS)
        root.setSpacing(HELP_ROOT_SPACING)

        title = QLabel(T(strings, "macro.help.title", f"{game_conf.APP_NAME} - Macro Interface Help"))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ApplyFont(title, HELP_TITLE_FONT_SIZE, bold=True)
        root.addWidget(title)

        for paragraph in (
            T(
                strings,
                "macro.help.intro1",
                "The Macro Interface provides interactive button sections for "
                "executing different macro types.",
            ),
            T(
                strings,
                "macro.help.intro2",
                "The layout and behavior of these sections are defined in one data "
                "table, which controls the columns, title and buttons.",
            ),
            T(
                strings,
                "macro.help.intro3",
                "Each macro corresponds to a function in the project - either as a "
                "single action or part of a combined sequence.",
            ),
        ):
            body = QLabel(paragraph)
            body.setWordWrap(True)
            root.addWidget(body)

        header = QLabel(T(strings, "macro.help.category_header", "Category Overview"))
        ApplyFont(header, HELP_HEADER_FONT_SIZE, bold=True)
        root.addWidget(header)

        for line in (
            T(strings, "macro.help.category1", "-  Unique - Standalone macros."),
            T(strings, "macro.help.category2", "-  Combo - Predefined combinations of macros."),
            T(strings, "macro.help.category3", "-  Combat - Used for combat automaton in-game."),
        ):
            root.addWidget(QLabel(line))

        root.addStretch(1)

        footer = QLabel(T(strings, "macro.help.footer", "Press ESC or click the X to close this window."))
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setProperty("subtle", True)
        ApplyFont(footer, italic=True)
        root.addWidget(footer)


def OpenMacroGui(
    reply: Reply,
    notify: Notify,
    sections: list[MacroSection],
    config=None,
    title: str | None = None,
    heading: str | None = None,
    showHelp: bool = True,
    which: str = "macro",
    showPresetRow: bool = False,
    showAccountSwitcher: bool = True,
    gameWindow: dict | None = None,
) -> MacroMenu:
    """Show the MacroMenu and map its outcome onto the WM_COPYDATA catalog: a pick
    replies `macro_chosen {id, run}` (run=true on double-click / run-now), an account
    picked in the switcher over it replies `account_chosen {slot}`, a dismissal replies `gui_closed {which}`. `which` (default "macro") lets a
    reused instance - e.g. Genshin's Navigation menu - tag its own dismissal."""

    def OnChoose(macroId: str, run: bool) -> None:
        reply("macro_chosen", {"id": macroId, "run": run})

    def OnCancel() -> None:
        reply("gui_closed", {"which": which})

    def OnRefresh() -> None:
        notify(Message(type="macro_refresh", data={}))

    def OnOpenAccounts() -> None:
        notify(Message(type="macro_accounts", data={}))

    def OnChooseAccount(slot: int) -> None:
        reply("account_chosen", {"slot": slot})

    def OnGameWindow(change: dict) -> None:
        notify(Message(type="game_window", data=change))

    window = MacroMenu(
        sections,
        onChoose=OnChoose,
        onCancel=OnCancel,
        onRefresh=OnRefresh if which == "macro" else None,
        onOpenAccounts=OnOpenAccounts,
        onChooseAccount=OnChooseAccount,
        onGameWindow=OnGameWindow if which == "macro" else None,
        gameWindow=gameWindow,
        config=config,
        title=title,
        heading=heading,
        showHelp=showHelp,
        showPresetRow=showPresetRow,
        showAccountSwitcher=showAccountSwitcher,
    )
    window.ShowCentered()
    return window
