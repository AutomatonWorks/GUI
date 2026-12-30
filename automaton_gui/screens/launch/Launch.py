from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QMouseEvent, QPainter
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.framework.NotchButton import NotchButton
from automaton_gui.framework.Widgets import ApplyFont, SectionDivider
from automaton_gui.ipc import Reply
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.Game import PRESET_SKIP_KEY, PRESET_TYPE_KEY
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.About import WithVersionFooter
from automaton_gui.screens.launch.LaunchDisplayBox import LAUNCH_DISPLAY_KEYS, LaunchDisplayBox
from automaton_gui.screens.launch.PresetRow import PresetRowMixin
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead
from automaton_gui.screens.teams.DefaultTeamRow import DefaultTeamRowMixin, TeamComboRow
from automaton_gui.theme.Palettes import HexOf, Mix
from automaton_gui.theme.Stylesheet import NOT_WORKING_RED, NOT_WORKING_TINT
from automaton_gui.theme.Theme import theme

# ---- layout constants (edit these to restyle this screen) ----
ROOT_MARGINS = (gc.MARGIN_SCREEN_SIDE, 24, gc.MARGIN_SCREEN_SIDE, 30)
ROOT_SPACING = gc.SPACING_SCREEN
HEADING_FONT_SIZE = 32
SUBTITLE_FONT_SIZE = gc.APP_FONT_POINT_SIZE
LAUNCH_BUTTON_MIN_HEIGHT = 60
LAUNCH_BUTTON_FONT_SIZE = 15
# the drop bonus (x2/x3) after the label: accent text behind a thin rule, no pill
BADGE_RULE_GAP = 10
BADGE_RULE_HEIGHT_RATIO = 0.8
NOT_WORKING_HOVER_TINT = 0.6

# LaunchGUI ported from guis/LaunchGUI.ahk2: the launch-mode picker. A big title,
# a "click to pick" hint, a team-preset dropdown, and a 1-column grid of flat
# launch-mode buttons (single-click selects, hover shows the help tip).
#
# Python stays dumb: the launch options and team presets arrive as constructor
# data (closures/IPC payload supply them), never read from the AHK side here.
# Selection / dismissal / team change report out through callbacks so the IPC
# glue (OpenLaunchGui) maps them to the WM_COPYDATA catalog without the window
# knowing the channel exists.


@dataclass(frozen=True)
class LaunchItem:
    id: str  # the launch mode's key
    label: str
    tip: str = ""
    # True for the preset launch modes (LaunchOption.DAILIES_ENERGY/EVERYTHING) -
    # the game sets this, Python never hardcodes the mode keys (see _select).
    preset: bool = False
    badge: str = ""  # drop-bonus pill ("x2"/"x3"), empty for none
    # The mode is not finished yet: its button is red.
    notWorking: bool = False


@dataclass(frozen=True)
class TeamItem:
    id: int
    label: str


class _LaunchButton(NotchButton):
    """A notch button whose drop bonus (x2/x3) follows the label, the pair centred together; text() stays the
    plain label."""

    def __init__(self, text: str, badge: str = "", notWorking: bool = False) -> None:
        super().__init__(text)
        self._badge = badge
        self._notWorking = notWorking

    def _PlainFill(self, lit: bool) -> int:
        if not self._notWorking:
            return super()._PlainFill(lit)
        return Mix(theme.palette.surface, NOT_WORKING_RED, NOT_WORKING_HOVER_TINT if lit else NOT_WORKING_TINT)

    def _PlainEdge(self) -> int:
        return NOT_WORKING_RED if self._notWorking else super()._PlainEdge()

    def _PaintText(self, painter: QPainter, color: QColor) -> None:
        if not self._badge:
            super()._PaintText(painter, color)
            return
        font = self.font()
        badgeFont = self.font()
        badgeFont.setBold(True)
        labelWidth = QFontMetrics(font).horizontalAdvance(self.text())
        badgeWidth = QFontMetrics(badgeFont).horizontalAdvance(self._badge)
        left = (self.width() - (labelWidth + (2 * BADGE_RULE_GAP) + badgeWidth)) / 2
        middle = self.height() / 2
        painter.setPen(color)
        painter.setFont(font)
        self.DrawLabel(painter, QRectF(left, 0, labelWidth, self.height()), Qt.AlignmentFlag.AlignCenter)
        ruleX = left + labelWidth + BADGE_RULE_GAP
        ruleHalf = (QFontMetrics(font).height() * BADGE_RULE_HEIGHT_RATIO) / 2
        painter.setPen(QColor(HexOf(theme.palette.border)))
        painter.drawLine(QPointF(ruleX, middle - ruleHalf), QPointF(ruleX, middle + ruleHalf))
        painter.setPen(color if self._notWorking else QColor(HexOf(theme.palette.accent)))
        painter.setFont(badgeFont)
        painter.drawText(QRectF(ruleX + BADGE_RULE_GAP, 0, badgeWidth, self.height()),
                         int(Qt.AlignmentFlag.AlignCenter), self._badge)


class LaunchGUI(PresetRowMixin, DefaultTeamRowMixin, GuiApp):
    accessKeys = True
    winWidth = 700
    winHeight = 760

    def __init__(
        self,
        options: list[LaunchItem],
        teams: list[TeamItem] | None = None,
        currentTeam: int | None = None,
        onSelect: Callable[[int], None] | None = None,
        onTeamChange: Callable[[int], None] | None = None,
        onCancel: Callable[[], None] | None = None,
        config=None,
        parent: QWidget | None = None,
    ) -> None:
        self._options = list(options)
        self._teams = list(teams or [])
        self._currentTeam = currentTeam
        self._onSelect = onSelect
        self._onTeamChange = onTeamChange
        self._onCancel = onCancel
        self._config = config
        self._confirmed = False
        self._buttons: list[NotchButton] = []
        self._teamCombo: QComboBox | None = None
        self._displayBox: LaunchDisplayBox | None = None
        self.title = T(
            config.strings if config else None, "launch.title", f"{game_conf.APP_NAME} | Launch Options"
        )
        super().__init__(parent, strings=config.strings if config else None)

    # The shared config menu bar (ported from ZzzGui.Menu) lives on this entry
    # window; build it when the host supplied the config data, else just the
    # base Theme menu (the payload-less preview/manual-poke path).
    def Menu(self) -> None:
        if self._config is not None:
            from automaton_gui.screens.settings.ConfigMenu import BuildConfigMenus

            BuildConfigMenus(self, self._config)
        else:
            super().Menu()

    @BatchIniReads()
    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)

        heading = QLabel(self.T("launch.heading", game_conf.APP_NAME))
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ApplyFont(heading, HEADING_FONT_SIZE, bold=True)
        root.addWidget(heading)

        subtitle = QLabel(self.T("launch.subtitle", "Click a button to select a launch mode"))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setProperty("subtle", True)
        ApplyFont(subtitle, SUBTITLE_FONT_SIZE)
        root.addWidget(subtitle)

        presetRow = self._PresetRow()
        teamRow = self._DefaultTeamRow()
        if teamRow is not None:
            self._teamCombo = self._defaultTeamCombo
        elif self._teams:
            teamRow = self._TeamRow()
        if (presetRow is not None) or (teamRow is not None):
            root.addWidget(SectionDivider(self.T("launch.section_account", "Account")))
            for row in (presetRow, teamRow):
                if row is not None:
                    root.addLayout(row)

        root.addWidget(SectionDivider(self.T("launch.section_modes", "Launch mode")))
        for item in self._options:
            button = _LaunchButton(item.label, item.badge, item.notWorking)
            if item.tip:
                button.setToolTip(item.tip)
            button.setMinimumHeight(LAUNCH_BUTTON_MIN_HEIGHT)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            ApplyFont(button, LAUNCH_BUTTON_FONT_SIZE)
            button.clicked.connect(lambda checked=False, mode=item.id: self._Select(mode))
            self._buttons.append(button)
            root.addWidget(button, 1)

        displayButton = QPushButton() if (self._config is not None) else None
        self.setCentralWidget(WithVersionFooter(central, displayButton))
        if displayButton is not None:
            self._displayBox = LaunchDisplayBox(
                displayButton, self.centralWidget(), self._config.confFile, self._ShowInGeneralSettings, self._strings)

    def _ShowInGeneralSettings(self) -> None:
        from automaton_gui.screens.settings.ConfigMenu import ReloadOpenGeneralSettings

        ReloadOpenGeneralSettings(LAUNCH_DISPLAY_KEYS)

    def SyncLaunchDisplay(self) -> None:
        if self._displayBox is not None:
            self._displayBox.Reload()

    # General settings opened from the tray saves without telling this window
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if (event.type() == QEvent.Type.ActivationChange) and self.isActiveWindow():
            self.SyncLaunchDisplay()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._displayBox is not None:
            self._displayBox.hide()
        super().mousePressEvent(event)

    # A preset-mode click (Do dailies and battery / Do everything) picks its
    # stage IN this still-open window before replying at all: replying is
    # what unblocks AHK's ShowLaunchGui() request and closes this window, so
    # doing that first and picking the stage second would mean a cancelled
    # picker leaves nothing on screen. Only once a stage is actually
    # confirmed - or the account already has one and opted out of asking -
    # does the window close and the reply go out.
    def _Select(self, mode: str) -> None:
        item = next((o for o in self._options if o.id == mode), None)
        if item is not None and item.preset and not self._PresetReadyToLaunch():
            self._PickPresetStageThen(mode)
            return
        self._ConfirmAndClose(mode)

    def _ConfirmAndClose(self, mode: str) -> None:
        self._confirmed = True
        if self._onSelect is not None:
            self._onSelect(mode)
        self.close()

    def _TeamChanged(self, index: int) -> None:
        if index < 0 or self._teamCombo is None:
            return
        self._DefaultTeamChosen(self._teamCombo.itemData(index))

    def _DefaultTeamChosen(self, teamID: int) -> None:
        if self._onTeamChange is not None:
            self._onTeamChange(teamID)

    @BatchIniReads()
    def _RefreshPresetRow(self) -> None:
        super()._RefreshPresetRow()
        self._ReloadDefaultTeam()

    # ---- team row without Team settings data (payload teams only) --------
    def _TeamRow(self) -> QHBoxLayout:
        combo = QComboBox()
        for team in self._teams:
            combo.addItem(team.label, team.id)
        if self._currentTeam is not None:
            index = next(
                (i for i, t in enumerate(self._teams) if t.id == self._currentTeam), 0)
            combo.setCurrentIndex(index)
        combo.currentIndexChanged.connect(self._TeamChanged)
        self._teamCombo = combo
        return TeamComboRow(self.T("default_team.label", "Default team used"), combo)

    @BatchIniReads()
    def _PresetReadyToLaunch(self) -> bool:
        """Mirrors PresetStageChosen's own SkipSelect check on the AHK side:
        if the account opted out of the picker and already has a stage
        configured, a preset-mode click goes straight through - no in-process
        pick needed, matching AHK's bypass for a remote dispatch."""
        section = self._CurrentAccountSection()
        if section is None:
            return True  # no accounts file - AHK's own DecideLaunch handles it
        accountsFile = self._config.accountsFile
        skip = IniRead(accountsFile, section, PRESET_SKIP_KEY, "0").strip() == "1"
        typeID = int(IniRead(accountsFile, section, PRESET_TYPE_KEY, "0") or 0)
        return skip and bool(typeID)

    def _PickPresetStageThen(self, mode: str) -> None:
        section = self._CurrentAccountSection()
        if section is None:
            self._ConfirmAndClose(mode)
            return

        def OnPicked(_typeID: int, _stageID: int) -> None:
            self._RefreshPresetRow()
            # One-shot: tells DecideLaunch the stage for THIS dispatch was
            # already resolved here, so it must not open its own picker too.
            IniApply(self._config.confFile, {("General", "localStageChosen"): 1})
            self._ConfirmAndClose(mode)

        self._presetPicker = self._BuildPresetPicker(section, OnPicked)
        self._presetPicker.ShowCentered()

    # Dismissing without a pick (Escape, X) means cancel. The AHK window called
    # ExitApp here; in the split architecture Python only reports it - AHK owns
    # the exit decision.
    def OnClose(self) -> bool:
        if not self._confirmed and self._onCancel is not None:
            self._onCancel()
        return False


def OpenLaunchGui(
    reply: Reply,
    options: list[LaunchItem],
    teams: list[TeamItem] | None = None,
    currentTeam: int | None = None,
    config=None,
) -> LaunchGUI:
    """Show the LaunchGUI and map its outcome onto the WM_COPYDATA catalog:
    a pick replies `launch_selected {mode, team}`, a dismissal replies
    `cancelled {}`. The team preset is carried in the reply (not a separate
    team-change message) so AHK persists whatever preset was active at pick
    time; `team` is omitted when the launcher has no team dropdown."""

    selectedTeam = currentTeam

    def OnSelect(mode: str) -> None:
        data: dict = {"mode": mode}
        if selectedTeam is not None:
            data["team"] = selectedTeam
        reply("launch_selected", data)

    def OnTeamChange(teamID: int) -> None:
        nonlocal selectedTeam
        selectedTeam = teamID

    def OnCancel() -> None:
        reply("cancelled", {})

    window = LaunchGUI(
        options,
        teams,
        currentTeam,
        onSelect=OnSelect,
        onTeamChange=OnTeamChange,
        onCancel=OnCancel,
        config=config,
    )
    window.ShowCentered()
    return window
