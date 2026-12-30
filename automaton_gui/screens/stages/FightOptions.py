from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QLineEdit, QStyledItemDelegate, QWidget

from automaton_gui.framework.input.DigitsValidator import DigitsValidator
from automaton_gui.framework.input.LeadingZeros import DropLeadingZeros
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead
from automaton_gui.screens.teams.TeamPicker import COMBO_MIN_HEIGHT, CaptionLabel, CenteredCombo

# The stage picker's team number and support character, for a game that sends `fight_options` in the
# config block. They are the active account's own settings: read when the picker opens, written on Start.

TEAM_RANGE = (0, 12)  # 0 keeps the team selected in the game
TYPE_TEAM_RANGE = (1, 12)
NUMBER_RANGE = (1, 9)

SUPPORT_NONE = 0
SUPPORT_REPLACE = 1
SUPPORT_NUMBER = 2

# ---- layout constants (edit these to restyle this block) ----
FIELD_WIDTH = 70
FIELD_GAP = 14


@dataclass(frozen=True)
class FightOptions:
    """Where the settings live: the account's section and the game's keys."""
    accountsFile: str
    section: str
    teamKey: str
    supportKey: str
    numberKey: str
    # the stage type with a team setting of its own and its key, 0 for none
    teamType: int = 0
    typeTeamKey: str = ""

    @BatchIniReads()
    def Read(self) -> tuple[int, int, int]:
        """Team, support mode and number; an invalid value reads as its default."""
        return (self._Int(self.teamKey, TEAM_RANGE, 0), self._Int(self.supportKey, (SUPPORT_NONE, SUPPORT_NUMBER), 0),
                self._Int(self.numberKey, NUMBER_RANGE, 1))

    def Write(self, team: int, support: int, number: int) -> None:
        IniApply(self.accountsFile, {
            (self.section, self.teamKey): team,
            (self.section, self.supportKey): support,
            (self.section, self.numberKey): number,
        })

    def ReadTypeTeam(self) -> int:
        return self._Int(self.typeTeamKey, TYPE_TEAM_RANGE, TYPE_TEAM_RANGE[0])

    def WriteTypeTeam(self, team: int) -> None:
        IniApply(self.accountsFile, {(self.section, self.typeTeamKey): team})

    def _Int(self, key: str, valueRange: tuple[int, int], default: int) -> int:
        text = IniRead(self.accountsFile, self.section, key, str(default)).strip()
        value = int(text) if text.isdecimal() else default
        return value if (valueRange[0] <= value <= valueRange[1]) else default


def FightOptionsFor(raw: dict | None, accountsFile: str | Path, section: str) -> FightOptions | None:
    """None for a game that sends no `fight_options`: the block hides."""
    if (not raw) or (not accountsFile):
        return None
    typeTeam = raw.get("type_team", {})
    return FightOptions(str(accountsFile), section, raw["team_key"], raw["support_key"], raw["number_key"],
                        typeTeam.get("type", 0), typeTeam.get("key", ""))


class FightOptionsRow(QWidget):
    """Team number, support dropdown and, while that is on Number, the number beside it. A stage type with a team
    setting of its own shows that in place of the team."""

    changed = Signal()

    def __init__(self, strings: dict | None) -> None:
        super().__init__()
        self.team = self._NumberField(TEAM_RANGE, T(strings, "account_settings.default_team.help", ""))
        self.number = self._NumberField(NUMBER_RANGE, T(strings, "account_settings.support_number.help", ""))
        self.typeTeam = self._NumberField(TYPE_TEAM_RANGE, T(strings, "account_settings.ornament_team.help", ""))
        self.support = CenteredCombo()
        self.support.setItemDelegate(QStyledItemDelegate(self.support))
        self.support.setToolTip(T(strings, "account_settings.support_character.help", ""))
        for value, key, fallback in ((SUPPORT_NONE, "none", "None"), (SUPPORT_REPLACE, "replace", "Replace own"),
                                     (SUPPORT_NUMBER, "number", "Number")):
            self.support.addItem(T(strings, f"account_settings.support_character.option_{key}", fallback), value)

        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(FIELD_GAP)
        grid.setColumnStretch(1, 1)
        teamLabel = T(strings, "account_settings.default_team.label", "Team")
        self._teamParts = self._AddField(grid, 0, teamLabel, self.team)
        self._typeTeamParts = self._AddField(grid, 0, T(strings, "stage_select.type_team", teamLabel), self.typeTeam)
        self._AddField(grid, 1, T(strings, "account_settings.support_character.label", "Support character"), self.support)
        self._numberParts = self._AddField(grid, 2, T(strings, "stage_select.support_number", "Number"), self.number)
        self.ShowTypeTeam(False)
        # hidden it keeps its room, so the dropdown never moves
        for part in self._numberParts:
            policy = part.sizePolicy()
            policy.setRetainSizeWhenHidden(True)
            part.setSizePolicy(policy)

        self.support.currentIndexChanged.connect(self._OnSupportChanged)
        self.number.textChanged.connect(lambda _text: self.changed.emit())
        self._OnSupportChanged()

    @staticmethod
    def _AddField(grid: QGridLayout, column: int, caption: str, fieldWidget: QWidget) -> tuple[QWidget, QWidget]:
        label = CaptionLabel(caption)
        label.setBuddy(fieldWidget)
        grid.addWidget(label, 0, column)
        grid.addWidget(fieldWidget, 1, column)
        return label, fieldWidget

    def ShowTypeTeam(self, isTypeTeam: bool) -> None:
        for part in self._teamParts:
            part.setVisible(not isTypeTeam)
        for part in self._typeTeamParts:
            part.setVisible(isTypeTeam)

    # An empty one is the first
    def TypeTeam(self) -> int:
        return int(self.typeTeam.text() or 0) or TYPE_TEAM_RANGE[0]

    def Show(self, team: int, support: int, number: int) -> None:
        self.team.setText(str(team))
        self.number.setText(str(number))
        self.support.setCurrentIndex(self.support.findData(support))

    # An empty team is the game's own, an unfinished number is not offered to Start (IsComplete)
    def Values(self) -> tuple[int, int, int]:
        return int(self.team.text() or TEAM_RANGE[0]), self.support.currentData(), self._Number() or NUMBER_RANGE[0]

    def IsComplete(self) -> bool:
        return (self.support.currentData() != SUPPORT_NUMBER) or (self._Number() >= NUMBER_RANGE[0])

    def _Number(self) -> int:
        return int(self.number.text() or 0)

    def _OnSupportChanged(self, *_) -> None:
        for part in self._numberParts:
            part.setVisible(self.support.currentData() == SUPPORT_NUMBER)
        self.changed.emit()

    @staticmethod
    def _NumberField(valueRange: tuple[int, int], tip: str) -> QLineEdit:
        edit = QLineEdit()
        edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        edit.setValidator(DigitsValidator(*valueRange, edit))
        DropLeadingZeros(edit)
        edit.setFixedWidth(FIELD_WIDTH)
        edit.setMinimumHeight(COMBO_MIN_HEIGHT)
        edit.setToolTip(tip)
        return edit
