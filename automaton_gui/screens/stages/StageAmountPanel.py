from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.framework.artwork.SvgArt import IsSvg, ThemedSvgPixmap
from automaton_gui.framework.InlineIcon import InlineIconUri
from automaton_gui.framework.input.DigitsValidator import DigitsValidator
from automaton_gui.framework.input.LeadingZeros import DropLeadingZeros
from automaton_gui.framework.Widgets import ApplyFont, SpritePieces, StackPieces, TrimTransparent
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.screens.settings.editor.WrappingValue import WrappingValue
from automaton_gui.screens.stages.FightOptions import FightOptionsRow
from automaton_gui.screens.stages.RunItemField import (
    COMPACT_BUTTON_GAP,
    COMPACT_BUTTON_WIDTH,
    COMPACT_FIELD_WIDTH,
    COMPACT_FIELDS_GAP,
    COMPACT_ROW_WIDTH,
    RunItemField,
    RunItemOf,
    StepButtons,
)
from automaton_gui.screens.stages.StageModel import (
    AMOUNT_RANGE_ENERGY,
    BONUS_CHOOSE,
    BONUS_CLAIMED,
    BONUS_HIDDEN,
    BONUS_OFF,
    ENERGY,
    FACT_RUNS,
    FACT_SPENT,
    FACT_UNITS,
    RunItem,
    StageType,
    UnitItem,
)
from automaton_gui.screens.stages.StagePreview import (
    ItemRunsSummary,
    OptimalRuns,
    RunItemSummary,
    RunsSummary,
    SpentAndRuns,
)
from automaton_gui.screens.teams.TeamPicker import CaptionLabel, TeamPicker

# ---- layout constants (edit these to restyle the amount column) ----
AMOUNT_COLUMN_SPACING = 6
# The stage art is two icons side by side: stacked next to the amount fields while
# there are any, side by side over the team in the preset pickers.
# The art beside the amount fields is sized by its icons, not by the sheet: a lone icon draws
# larger than each of a pair, so both read with the same weight next to the fields.
ICON_SINGLE_BOX = (128, 120)
ICON_PAIR_PIECE_BOX = (104, 96)
ICON_PAIR_GAP = 10
# empty space above a pair, so it sits lower in the row
ICON_PAIR_TOP_PAD = 24
ICON_STACKED_SIZE = (ICON_SINGLE_BOX[0], (2 * ICON_PAIR_PIECE_BOX[1]) + ICON_PAIR_GAP + ICON_PAIR_TOP_PAD)
ICON_WIDE_SIZE = (240, 96)
ICON_GAP = 24
BONUS_TOP_GAP = 10
PRESET_BLOCK_GAP = 30
TEAM_PORTRAIT_PX = 76
TEAM_PORTRAIT_PX_PRESET = 96
AMOUNT_FIELD_FONT_SIZE = 24
AMOUNT_FIELD_MIN_HEIGHT = 46
AMOUNT_FIELD_WIDTH = 200
FACT_SPACING = 2
FACT_NAME_GAP = 12
# bonus text and the spent / units / runs lines all read as one
# block of supporting detail, so they share one size
INFO_FONT_SIZE = 14
PRESET_NOTE_FONT_SIZE = 14
OPTIMIZE_BUTTON_MIN_HEIGHT = 40
OPTIMIZE_BUTTON_FONT_SIZE = 13
ROW_SPACING = gc.SPACING_ROW


class StageAmountPanel:
    """StageSelectGUI's right column: the stage icon, the amount field with its stepper, the
    bonus toggle, the live breakdown of what the amount turns into, the team and Optimize
    runs. Needs the window's `_preset`, `_pickOnly`, `_energy`, `_bonus`, `_maxUnits`,
    `_placeholder`, `_teamChoice`, `_fightOptions`, `t`, `_CurrentType` and `_CurrentStage`."""

    # Three groups spread over the column's height: amount fields with the art beside
    # them, the team, and Optimize at the bottom.
    def _AmountColumn(self) -> QVBoxLayout:
        if self._preset:
            return self._PresetColumn()
        col = QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(self._PresetNoteLabel())
        top = QHBoxLayout()
        top.setSpacing(0)
        fields = QWidget()
        fields.setLayout(self._AmountFields())
        fields.layout().setContentsMargins(0, 0, 0, 0)
        # the row is as tall as two stacked icons; the fields sit in its middle, so one icon
        # or two always centre on them
        top.addWidget(fields, 0, Qt.AlignmentFlag.AlignVCenter)
        # the art fills the rest of the row and centres in it: even space on all four sides
        top.addWidget(self._IconSlot(ICON_STACKED_SIZE, fill=True), 1)
        col.addLayout(top)
        col.addStretch(1)
        team = self._TeamBlock(TEAM_PORTRAIT_PX)
        if team is not None:
            col.addWidget(team)
            col.addStretch(1)
        if self._fightOptions is not None:
            col.addWidget(self._FightOptionsBlock())
        # Bottom of the column, styled like Start Combat: both are actions, and
        # this one belongs with the numbers it rewrites rather than beside it.
        col.addWidget(self._OptimizeButton())
        return col

    # No amount to type: the art and the team, centred. The amount widgets are still
    # built (half this class reads them unconditionally) and stay hidden.
    def _PresetColumn(self) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(PRESET_BLOCK_GAP)
        col.addStretch(1)
        col.addWidget(self._PresetNoteLabel())
        col.addWidget(self._IconSlot(ICON_WIDE_SIZE), 0, Qt.AlignmentFlag.AlignHCenter)
        team = self._TeamBlock(TEAM_PORTRAIT_PX_PRESET)
        if team is not None:
            col.addWidget(team)
        col.addLayout(self._AmountFields())
        col.addWidget(self._OptimizeButton())
        col.addStretch(1)
        self._HideAmountInputs()
        return col

    def _AmountFields(self) -> QVBoxLayout:
        fields = QVBoxLayout()
        fields.setSpacing(AMOUNT_COLUMN_SPACING)
        self._amountTitle = CaptionLabel(self.T("stage_select.energy", "Energy"))
        self._amount = self._AmountField()
        self._amountTitle.setBuddy(self._amount)
        runItem = RunItemOf(self._types)
        if runItem is None:
            fields.addWidget(self._amountTitle)
            # each button is twice as wide as it is tall
            fields.addLayout(self._AmountRow(AMOUNT_FIELD_MIN_HEIGHT))
        else:
            fields.addLayout(self._CompactAmounts(runItem))
        fields.addSpacing(BONUS_TOP_GAP)
        fields.addLayout(self._BonusRow())
        fields.addWidget(self._QuickFarmToggle())
        fields.addWidget(self._BreakdownBlock())
        self._unavailableNote = self._NoteLabel("")
        self._unavailableNote.setVisible(False)
        fields.addWidget(self._unavailableNote)
        fields.addStretch(1)
        return fields

    def _TeamBlock(self, portraitPx: int) -> TeamPicker | None:
        if self._teamChoice is None:
            return None
        self._teamPicker = TeamPicker(
            self._teamChoice.teams, self.T("stage_select.team", "Team"), portraitPx, self._teamChoice.placeholder)
        self._teamPicker.SetTeam(self._teamChoice.TeamFor(0, 0))
        return self._teamPicker

    def _FightOptionsBlock(self) -> FightOptionsRow:
        self._fightOptionsRow = FightOptionsRow(self._strings)
        self._fightOptionsRow.changed.connect(self._RefreshStart)
        return self._fightOptionsRow

    def _IconSlot(self, size: tuple[int, int], fill: bool = False) -> QLabel:
        self._icon = QLabel()
        self._iconSize = size
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if fill:
            # the window's own right margin counts as space beside the art, so it centres
            # between the field and the window edge
            self._icon.setContentsMargins(gc.MARGIN_SCREEN_SIDE, 0, 0, 0)
            self._icon.setMinimumSize(size[0] + (2 * ICON_GAP) + gc.MARGIN_SCREEN_SIDE, size[1])
            self._icon.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        else:
            self._icon.setFixedSize(*size)
        self._icon.setProperty("subtle", True)
        return self._icon

    def _NoteLabel(self, text: str) -> QLabel:
        note = QLabel(text)
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setProperty("subtle", True)
        note.setWordWrap(True)
        ApplyFont(note, PRESET_NOTE_FONT_SIZE)
        return note

    def _PresetNoteLabel(self) -> QLabel:
        self._presetNote = self._NoteLabel(self.T("stage_select.preset_note", "Spends all available energy."))
        if (not self._preset) or self._pickOnly:
            self._presetNote.hide()
        return self._presetNote

    def _AmountField(self) -> QLineEdit:
        amount = QLineEdit()
        amount.setAlignment(Qt.AlignmentFlag.AlignCenter)
        amount.setValidator(DigitsValidator(*AMOUNT_RANGE_ENERGY, amount))
        ApplyFont(amount, AMOUNT_FIELD_FONT_SIZE)
        amount.setMinimumHeight(AMOUNT_FIELD_MIN_HEIGHT)
        amount.setFixedWidth(AMOUNT_FIELD_WIDTH)
        DropLeadingZeros(amount)
        amount.returnPressed.connect(self.OnEnter)
        amount.textChanged.connect(lambda _t: self._RefreshInputs())
        return amount

    # What the picked amount/bonus/units actually turn into, so the run
    # count is visible BEFORE committing rather than in the confirm box.
    # One fact per row, name left and value right, so neither ever shares a
    # line with the other or wraps into it.
    def _BreakdownBlock(self) -> QWidget:
        self._breakdown = QWidget()
        facts = QVBoxLayout(self._breakdown)
        facts.setContentsMargins(0, 0, 0, 0)
        # as wide as the field: names start on its left edge, values end on its right edge
        self._breakdown.setFixedWidth(AMOUNT_FIELD_WIDTH)
        facts.setSpacing(FACT_SPACING)
        factNames = {
            FACT_SPENT: self.T("stage_select.energy_spent", "Energy spent"),
            FACT_UNITS: self.T("stage_select.units", "Units"),
            FACT_RUNS: self.T("stage_select.runs", "Runs"),
        }
        self._itemRow = QWidget()
        itemFacts = QVBoxLayout(self._itemRow)
        itemFacts.setContentsMargins(0, 0, 0, 0)
        self._itemName, self._itemCount = self._FactLine(itemFacts, "")
        facts.addWidget(self._itemRow)
        for fact in self._energy.facts:
            self._factValues[fact] = self._FactLine(facts, factNames[fact])[1]
        return self._breakdown

    def _OptimizeButton(self) -> QPushButton:
        self._optimize = QPushButton(self.T("stage_select.optimize_runs", "Optimize runs"))
        self._optimize.setProperty("primary", True)
        self._optimize.setMinimumHeight(OPTIMIZE_BUTTON_MIN_HEIGHT)
        self._optimize.setCursor(Qt.CursorShape.PointingHandCursor)
        ApplyFont(self._optimize, OPTIMIZE_BUTTON_FONT_SIZE, bold=True)
        self._optimize.clicked.connect(self._OptimizeRuns)
        # a type without Optimize keeps its slot empty, so the team above never moves
        policy = self._optimize.sizePolicy()
        policy.setRetainSizeWhenHidden(game_conf.OPTIMIZE_RUNS and not self._preset)
        self._optimize.setSizePolicy(policy)
        if not game_conf.OPTIMIZE_RUNS:
            self._optimize.hide()
        return self._optimize

    # Preset launch: the run spends whatever the account has, so there is no
    # amount to type, no bonus to weigh and nothing to optimise. The widgets
    # stay built (half this class reads them unconditionally) and just hide.
    def _HideAmountInputs(self) -> None:
        for widget in (self._amountTitle, self._amount, self._stepper, self._breakdown,
                       self._optimize, self._bonusCheck, self._bonusText,
                       self._bonusLabel, self._runItemField):
            if widget is not None:
                widget.setVisible(False)

    # The amount field, with the +/- stepper on its right when the game asks for one:
    # + over -, each half the field's height.
    def _AmountRow(self, buttonWidth: int) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(AMOUNT_COLUMN_SPACING)
        row.addWidget(self._amount)

        buttonHeight = AMOUNT_FIELD_MIN_HEIGHT // 2
        self._stepper = StepButtons(buttonWidth, buttonHeight, self._StepAmount)
        row.addWidget(self._stepper)
        if self._energy.stepper:
            self._amount.setFixedHeight(2 * buttonHeight)
        self._stepper.setVisible(False)
        return row

    # The energy and the item that pays for whole runs, side by side.
    def _CompactAmounts(self, item: RunItem) -> QHBoxLayout:
        self._amount.setFixedSize(COMPACT_FIELD_WIDTH, AMOUNT_FIELD_MIN_HEIGHT)
        energy = QVBoxLayout()
        energy.setSpacing(AMOUNT_COLUMN_SPACING)
        energy.addWidget(self._amountTitle)
        energyRow = self._AmountRow(COMPACT_BUTTON_WIDTH)
        energyRow.setSpacing(COMPACT_BUTTON_GAP)
        energy.addLayout(energyRow)
        self._runItemField = RunItemField(item, AMOUNT_FIELD_MIN_HEIGHT, AMOUNT_FIELD_FONT_SIZE, AMOUNT_COLUMN_SPACING)
        self._runItemField.changed.connect(self._RefreshInputs)
        self._runItemField.field.returnPressed.connect(self.OnEnter)
        row = QHBoxLayout()
        row.setSpacing(COMPACT_FIELDS_GAP)
        row.addLayout(energy)
        row.addWidget(self._runItemField)
        row.addStretch(1)
        return row

    # Runs the item pays for, 0 for a type it cannot pay
    def _RunItemCount(self) -> int:
        stageType = self._CurrentType()
        if self._preset or (stageType is None) or (stageType.runItem is None):
            return 0
        return self._runItemField.Value()

    # Neither the energy nor the item pays for a run; without an item the game rounds the amount up itself
    def _SpendsNothing(self) -> bool:
        stageType = self._CurrentType()
        if self._preset or (stageType is None) or (stageType.runItem is None):
            return False
        return (self._AmountValue() < stageType.step) and (self._RunItemCount() == 0)

    # + goes to the next multiple of the step above the value, - to the next one
    # below, both kept inside the type's range.
    def _StepAmount(self, direction: int) -> None:
        stageType = self._CurrentType()
        if stageType is None or not stageType.step:
            return
        step = stageType.step
        value = self._AmountValue()
        if direction > 0:
            value = (value // step + 1) * step
        else:
            value = ((value - 1) // step) * step
        value = max(stageType.minAmount, min(stageType.maxAmount, value))
        self._amount.setText(str(value))

    def _AmountValue(self) -> int:
        return int(self._amount.text()) if self._amount.text() else 0

    # The bonus slot under the amount field: an interactive on/off checkbox while the bonus is up for grabs, a "claimed" notice once it is gone, or nothing when the game has none.
    # The box sits at the column's left edge and its text is a separate right-aligned label (a bare checkbox glues text to the box); the label forwards clicks so the whole row still toggles.
    # The text carries the live preview; only the box's checked state rides back to AHK.
    def _BonusRow(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(ROW_SPACING)
        if self._bonus.state == BONUS_CHOOSE:
            self._bonusCheck = QCheckBox()
            self._bonusCheck.setChecked(self._bonus.checked)
            self._bonusCheck.toggled.connect(lambda _c: self._RefreshInputs())
            self._bonusText = QLabel()
            self._bonusText.setBuddy(self._bonusCheck)
            self._bonusText.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self._bonusText.mousePressEvent = self._ToggleBonusFromText
            ApplyFont(self._bonusText, INFO_FONT_SIZE)
            row.addWidget(self._bonusCheck)
            row.addWidget(self._bonusText)
            row.addStretch(1)
        elif self._bonus.state == BONUS_CLAIMED:
            self._bonusLabel = QLabel(self.T("stage_select.bonus_claimed", "Bonus already claimed"))
            self._bonusLabel.setProperty("subtle", True)
            self._bonusLabel.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            ApplyFont(self._bonusLabel, INFO_FONT_SIZE)
            row.addWidget(self._bonusLabel, 1)
        return row

    def _QuickFarmToggle(self) -> QCheckBox:
        self._quickFarm = QCheckBox(self.T("stage_select.quick_farm", "Quick Farm"))
        ApplyFont(self._quickFarm, INFO_FONT_SIZE)
        # a type without it keeps the slot empty, so the fields never move
        policy = self._quickFarm.sizePolicy()
        policy.setRetainSizeWhenHidden((not self._preset) and any(stageType.quickFarm for stageType in self._types))
        self._quickFarm.setSizePolicy(policy)
        self._quickFarm.setVisible(False)
        return self._quickFarm

    def _QuickFarmChoice(self) -> bool:
        stageType = self._CurrentType()
        return (not self._preset) and (stageType is not None) and stageType.quickFarm and self._quickFarm.isChecked()

    # Clicking the (separated) text label toggles the box, so the row behaves like
    # one checkbox; ignored while the box is disabled (a type locked to the off bonus).
    def _ToggleBonusFromText(self, event) -> None:
        if self._bonusCheck is not None and self._bonusCheck.isEnabled():
            self._bonusCheck.toggle()

    def _FactLine(self, parent: QVBoxLayout, name: str) -> tuple[QLabel, WrappingValue]:
        """One "name ....... value" line; returns both, the value to fill in. A long value wraps
        under itself rather than pushing the stage list aside."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(FACT_NAME_GAP)
        label = QLabel(name)
        label.setProperty("subtle", True)
        ApplyFont(label, INFO_FONT_SIZE)
        value = WrappingValue()
        value.label.setProperty("subtle", True)
        ApplyFont(value.label, INFO_FONT_SIZE)
        row.addWidget(label, 0, Qt.AlignmentFlag.AlignTop)
        row.addWidget(value, 1)
        parent.addLayout(row)
        return label, value

    def _MaxUnitsFor(self, stageType: StageType) -> int:
        if stageType.unitsAdjustable:
            return self._maxUnits
        stage = self._CurrentStage()
        if stage is not None and stage.maxUnits:
            return stage.maxUnits
        return stageType.maxUnits

    def _RefreshInputs(self) -> None:
        """Every input that can change the outcome funnels through here.

        _RefreshBonus returns early when the bonus slot is hidden or absent
        (a count type, or a bonus already claimed), so the breakdown cannot
        hang off its tail - it would simply never run for those."""
        if self._preset:
            return   # both would un-hide what _AmountColumn just hid
        stageType = self._CurrentType()
        self._quickFarm.setVisible((stageType is not None) and stageType.quickFarm)
        if stageType is not None:
            self._RefreshAmountLocks(stageType)
        self._RefreshBonus()
        self._RefreshBreakdown()
        if self._runItemField is not None:
            self._RefreshStart()

    def _RefreshAmountLocks(self, stageType: StageType) -> None:
        canRun = not stageType.unavailable
        self._amount.setReadOnly(stageType.fixedAmount)
        self._amount.setEnabled(canRun)
        self._stepper.setEnabled(canRun and (not stageType.fixedAmount))
        if self._runItemField is not None:
            self._runItemField.setVisible(stageType.runItem is not None)
            self._runItemField.setEnabled(canRun)

    def _RefreshBreakdown(self) -> None:
        stageType = self._CurrentType()
        blocked = stageType is not None and bool(stageType.unavailable)
        note = (stageType.unavailable or stageType.note) if (stageType is not None) else ""
        self._unavailableNote.setText(note)
        self._unavailableNote.setVisible(note != "")
        applies = (stageType is not None and not blocked
                   and stageType.unit == ENERGY and stageType.step > 0)
        self._optimize.setVisible(game_conf.OPTIMIZE_RUNS and applies and stageType.unitsAdjustable)
        self._breakdown.setVisible(applies)
        if not applies:
            return
        spent, runs = SpentAndRuns(
            self._AmountValue(), stageType, self._energy, self._BonusChoice(), self._MaxUnitsFor(stageType))
        item = stageType.unitItem
        self._itemRow.setVisible(item is not None)
        # what the item pays for makes the runs longer: they get the room under the - and + too
        steps = 0 if (item is None) else (AMOUNT_COLUMN_SPACING + self._stepper.sizeHint().width())
        self._breakdown.setFixedWidth(COMPACT_ROW_WIDTH if self._runItemField else (AMOUNT_FIELD_WIDTH + steps))
        if item is not None:
            self._itemName.setText(item.label)
            self._itemCount.setText(str(item.count))
        values = {
            FACT_SPENT: str(spent),
            FACT_UNITS: str(sum(runs) // stageType.step),
            FACT_RUNS: RunsSummary(runs) if (item is None) else ItemRunsSummary(
                runs, stageType.step, *self._InlineItem(item)),
        }
        if stageType.runItem is not None:
            values[FACT_RUNS] = RunItemSummary(self._RunItemCount(), stageType.runItem.runLabel, runs)
        for fact, label in self._factValues.items():
            label.setText(values[fact])

    # The item with an icon as tall as its text, and that height.
    def _InlineItem(self, item: UnitItem) -> tuple[UnitItem, int]:
        heightPx = self._itemCount.label.fontMetrics().ascent()
        return replace(item, icon=InlineIconUri(item.icon, heightPx, self.devicePixelRatioF())), heightPx

    def _OptimizeRuns(self) -> None:
        """Fill in the bonus and units per run needing the fewest runs; it does not confirm."""
        stageType = self._CurrentType()
        if stageType is None or stageType.unit != ENERGY or not stageType.step:
            return
        bonusOn, units = OptimalRuns(
            self._AmountValue(), stageType, self._energy, self._MaxUnitsFor(stageType))
        if self._bonusCheck is not None and stageType.bonusMode == BONUS_CHOOSE:
            self._bonusCheck.blockSignals(True)
            self._bonusCheck.setChecked(bonusOn)
            self._bonusCheck.blockSignals(False)
        if stageType.unitsAdjustable:
            self._maxUnits = units
        self._RefreshBonus()
        self._RefreshBreakdown()

    # ---- icon ----
    def _UpdateIcon(self) -> None:
        stage = self._CurrentStage()
        if stage is None or not stage.icon or not self._ShowIcon(stage.icon):
            self._ResetIcon()

    # Nothing picked yet (no stage, or the type just changed): show the logo
    # placeholder AHK resolved into the payload, not a bare "ZZZ" string. Falls
    # back to clearing the slot if the logo path is missing/unreadable.
    def _ResetIcon(self) -> None:
        if not (self._placeholder and self._ShowIcon(self._placeholder)):
            self._icon.setPixmap(QPixmap())
            self._icon.setText("")

    def _ShowIcon(self, path: str) -> bool:
        width, height = self._iconSize
        if IsSvg(path):
            art = ThemedSvgPixmap(path, width, height)
            if art is None:
                return False
            self._icon.setText("")
            self._icon.setPixmap(art)
            return True
        pixmap = QPixmap(path)
        if pixmap.isNull():
            return False
        self._icon.setText("")
        if height > width:
            self._icon.setPixmap(_StackedArt(pixmap))
            return True
        art = TrimTransparent(pixmap)
        self._icon.setPixmap(
            art.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
        return True

    # ---- bonus ----
    def _RefreshBonus(self) -> None:
        if self._bonusCheck is None:
            return
        stageType = self._CurrentType()
        if stageType is None:
            return
        hidden = stageType.bonusMode == BONUS_HIDDEN
        self._bonusCheck.setVisible(not hidden)
        self._bonusText.setVisible(not hidden)
        if hidden:
            return
        enabled = stageType.bonusMode != BONUS_OFF
        if not enabled and self._bonusCheck.isChecked():
            # A type locked to the off bonus is not togglable.
            self._bonusCheck.blockSignals(True)
            self._bonusCheck.setChecked(False)
            self._bonusCheck.blockSignals(False)
        self._bonusCheck.setEnabled(enabled)
        self._bonusText.setEnabled(enabled)
        bonusOn = self._bonusCheck.isChecked()
        bonus = self._bonus.on if bonusOn else self._bonus.off
        kind = (
            self.T("stage_select.bonus_on", "On")
            if bonusOn
            else self.T("stage_select.bonus_off", "Off")
        )
        self._bonusText.setText(
            self.T("stage_select.bonus_text", "{kind} (+{bonus})", kind=kind, bonus=bonus)
        )

    def _BonusChoice(self) -> bool:
        return bool(self._bonusCheck is not None and self._bonusCheck.isChecked())


def _Fit(piece: QPixmap, box: tuple[int, int]) -> QPixmap:
    return piece.scaled(*box, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


# One icon fills the single box; two or more each fit the smaller pair box and stack.
def _StackedArt(pixmap: QPixmap) -> QPixmap:
    pieces = SpritePieces(pixmap)
    if len(pieces) == 1:
        return _Fit(pieces[0], ICON_SINGLE_BOX)
    stacked = StackPieces([_Fit(piece, ICON_PAIR_PIECE_BOX) for piece in pieces], ICON_PAIR_GAP)
    padded = QPixmap(stacked.width(), stacked.height() + ICON_PAIR_TOP_PAD)
    padded.fill(Qt.GlobalColor.transparent)
    painter = QPainter(padded)
    painter.drawPixmap(0, ICON_PAIR_TOP_PAD, stacked)
    painter.end()
    return padded
