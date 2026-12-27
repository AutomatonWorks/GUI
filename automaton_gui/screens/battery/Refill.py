from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.framework.feedback.ResultDialog import DIALOG_ROOT_MARGINS, ResultDialog
from automaton_gui.framework.input.DigitsSpinBox import DigitsSpinBox
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.framework.Widgets import ApplyFont, Separator
from automaton_gui.ipc import Reply
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.Energy import PlanRefill
from automaton_gui.screens.battery.RefillGauge import RefillGauge

# ---- layout constants (edit these to restyle this screen) ----
ROOT_SPACING = 8
TITLE_FONT_SIZE = 13
SMALL_FONT_SIZE = 9
CELL_SPACING = 6
CELL_MARGINS = (12, 8, 12, 8)
ICON_HEIGHT = 48
STEP_BUTTON_WIDTH = 28
SPIN_WIDTH = 64
SPIN_HEIGHT = 30
LEGEND_SWATCH = 8
LEGEND_SPACING = 14
SPIN_MAX = 99999
# data colors: the energy on hand, then one per refill item in spending order
PART_COLORS = ["#4CAF6A", "#7A6CF0", "#2BB3A3", "#D9822B"]
SHORT_COLOR = "#C98A00"

# RefillGUI: asked before a run that needs more energy than the game has. The game sends the energy
# on hand (None when its read failed: the user types it), the amount picked, the cost of one run and
# its refill items in the order the game spends them [{key, label, unit, owned, icon}]. Each item
# defaults to Energy.PlanRefill and changing one re-plans the items after it; the user may also go
# over the plan. Optional: onHandMax and targetMax cap those two fields, wholeRuns counts the target in whole
# runCosts (only for a game whose runs all cost the same). The reply is `refill_result {ok, onHand, amounts{key: count}}`.


class RefillGUI(ResultDialog):
    def __init__(self, data: dict, onResult: Callable[[dict | None], None]) -> None:
        self._data = data
        self._items: list[dict] = list(data.get("items", []))
        self._units = [int(item.get("unit", 1)) for item in self._items]
        self._owned = [item.get("owned") for item in self._items]
        self._targetSpin: DigitsSpinBox | None = None
        self._runCost = int(data.get("runCost", 0))
        self._onResult = onResult
        self._onHand: DigitsSpinBox | None = None
        self._spins: list[DigitsSpinBox] = []
        self._legendValues: list[QLabel] = []
        self._leftAfter: list[QLabel] = []
        self._gauge: RefillGauge | None = None
        self._verdict: QLabel | None = None
        self._runs: QLabel | None = None
        self._okButton: QPushButton | None = None
        # building fires valueChanged before the footer exists
        self._built = False
        self.title = data.get("title") or "Refill"
        super().__init__(None, strings=data.get("strings", {}))

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*DIALOG_ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)
        # the window hugs its content: no empty space around the cells
        root.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        root.addLayout(self._Header())
        self._gauge = RefillGauge()
        root.addWidget(self._gauge)
        root.addLayout(self._Legend())
        root.addWidget(Separator())
        root.addLayout(self._Cells())
        root.addWidget(Separator())
        root.addLayout(self._Footer())
        self.setCentralWidget(central)
        self._FillPlan()
        self._built = True
        self._Refresh()

    def OnBuilt(self) -> None:
        super().OnBuilt()
        # the base window opens at a default size; this one fits its content
        self.adjustSize()
        self.setFixedSize(self.sizeHint())

    # ---- header: title, stage, amount picked ----

    def _Header(self) -> QHBoxLayout:
        row = QHBoxLayout()
        title = QLabel(self.title)
        ApplyFont(title, TITLE_FONT_SIZE, bold=True)
        row.addWidget(title)
        subtitle = QLabel(str(self._data.get("subtitle", "")))
        ApplyFont(subtitle, SMALL_FONT_SIZE)
        subtitle.setProperty("subtle", True)
        row.addWidget(subtitle, 0, Qt.AlignmentFlag.AlignBottom)
        row.addStretch(1)
        target = QLabel(self.T("refill.target", "Target"))
        row.addWidget(target)
        # the amount picked, editable here in whole runs
        self._targetSpin = self._Spin(int(self._data.get("target", 0)))
        target.setBuddy(self._targetSpin)
        self._targetSpin.setMinimum(max(1, self._runCost))
        self._targetSpin.setMaximum(int(self._data.get("targetMax", SPIN_MAX)))
        self._targetSpin.setSingleStep(max(1, self._runCost))
        self._targetSpin.changed.connect(self._Refresh)
        row.addWidget(self._Stepper(self._targetSpin))
        return row

    # ---- legend under the bar ----

    def _Legend(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(LEGEND_SPACING)
        labels = [self._data.get("energyLabel", "Energy")] + [str(item.get("label", "")) for item in self._items]
        for index, label in enumerate(labels):
            row.addLayout(self._LegendEntry(label, PART_COLORS[index % len(PART_COLORS)]))
        row.addStretch(1)
        return row

    def _LegendEntry(self, label: str, color: str) -> QHBoxLayout:
        entry = QHBoxLayout()
        entry.setSpacing(5)
        swatch = QFrame()
        swatch.setFixedSize(LEGEND_SWATCH, LEGEND_SWATCH)
        swatch.setStyleSheet(f"background: {color}; border: none;")
        entry.addWidget(swatch)
        name = QLabel(label)
        ApplyFont(name, SMALL_FONT_SIZE)
        entry.addWidget(name)
        value = QLabel()
        ApplyFont(value, SMALL_FONT_SIZE, bold=True)
        entry.addWidget(value)
        self._legendValues.append(value)
        return entry

    # ---- one cell for the energy on hand, then one per refill item ----

    def _Cells(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setHorizontalSpacing(0)
        onHand = self._data.get("onHand")
        self._onHand = self._Spin(0 if (onHand is None) else int(onHand))
        self._onHand.setMaximum(int(self._data.get("onHandMax", SPIN_MAX)))
        self._onHand.changed.connect(self._Refresh)
        onHandNote = QLabel()
        # an unread amount starts blank (the -1 below the range) until the user types it
        if onHand is None:
            self._onHand.setMinimum(-1)
            self._onHand.setSpecialValueText(" ")
            self._onHand.setValue(-1)
            self._ShowUnread(onHandNote)
        grid.addWidget(self._Cell(self._data.get("energyLabel", "Energy"), str(self._data.get("energyIcon", "")), None,
                                  self._onHand, onHandNote), 0, 0)
        column = 1
        for index, item in enumerate(self._items):
            spin = self._Spin(0)
            if self._owned[index] is not None:
                spin.setMaximum(int(self._owned[index]))
            spin.changed.connect(self._Refresh)
            self._spins.append(spin)
            note = QLabel()
            self._leftAfter.append(note)
            if self._owned[index] is None:
                self._ShowUnread(note)
            grid.addWidget(_VerticalLine(), 0, column)
            grid.addWidget(self._Cell(str(item.get("label", "")), str(item.get("icon", "")), item.get("owned"), spin, note),
                           0, column + 1)
            column += 2
        return grid

    def _ShowUnread(self, note: QLabel) -> None:
        note.setText(self.T("refill.unread", "<span style='color:{color}'>Couldn't read it</span>", color=SHORT_COLOR))

    def _Cell(self, label: str, icon: str, owned, spin: DigitsSpinBox, note: QLabel) -> QWidget:
        cell = QWidget()
        col = QVBoxLayout(cell)
        col.setContentsMargins(*CELL_MARGINS)
        col.setSpacing(CELL_SPACING)
        col.addLayout(self._CellTitle(label, icon, owned, spin), 0)
        col.addWidget(self._Stepper(spin), 0, Qt.AlignmentFlag.AlignHCenter)
        ApplyFont(note, SMALL_FONT_SIZE)
        note.setProperty("subtle", True)
        col.addWidget(note, 0, Qt.AlignmentFlag.AlignHCenter)
        return cell

    def _CellTitle(self, label: str, icon: str, owned, spin: DigitsSpinBox) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        pixmap = QPixmap(icon) if icon else QPixmap()
        if not pixmap.isNull():
            art = QLabel()
            art.setPixmap(pixmap.scaledToHeight(ICON_HEIGHT, Qt.TransformationMode.SmoothTransformation))
            row.addWidget(art)
        text = QVBoxLayout()
        text.setSpacing(0)
        name = QLabel(label)
        name.setBuddy(spin)
        ApplyFont(name, gc.APP_FONT_POINT_SIZE, bold=True)
        text.addWidget(name)
        if owned is not None:
            amount = QLabel(self.T("refill.current_amount", "Current amount: <b>{owned}</b>", owned=owned))
            ApplyFont(amount, SMALL_FONT_SIZE)
            text.addWidget(amount)
        row.addLayout(text)
        row.addStretch(1)
        return row

    @staticmethod
    def _Stepper(spin: DigitsSpinBox) -> QWidget:
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        minus = QPushButton("-")
        plus = QPushButton("+")
        for button in (minus, plus):
            button.setFixedSize(STEP_BUTTON_WIDTH, SPIN_HEIGHT)
            # the theme's button padding is wider than a one-character step button
            button.setStyleSheet(f"padding: 0px; min-width: {STEP_BUTTON_WIDTH}px; min-height: {SPIN_HEIGHT}px;")
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        minus.clicked.connect(spin.stepDown)
        plus.clicked.connect(spin.stepUp)
        row.addWidget(minus)
        row.addWidget(spin)
        row.addWidget(plus)
        return box

    @staticmethod
    def _Spin(value: int) -> DigitsSpinBox:
        spin = DigitsSpinBox()
        spin.setRange(0, SPIN_MAX)
        spin.setValue(value)
        spin.setFixedSize(SPIN_WIDTH, SPIN_HEIGHT)
        spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # the -/+ buttons beside it replace the arrows; NoButtons blanks the number under the theme, so the
        # arrows are hidden by width instead
        spin.setStyleSheet("QSpinBox { padding: 0px; } QSpinBox::up-button, QSpinBox::down-button { width: 0px; border: none; }"
                           " QSpinBox::up-arrow, QSpinBox::down-arrow { image: none; width: 0px; height: 0px; }")
        ApplyFont(spin, gc.APP_FONT_POINT_SIZE, bold=True)
        return spin

    # ---- footer: verdict, run count, buttons ----

    def _Footer(self) -> QHBoxLayout:
        row = QHBoxLayout()
        text = QVBoxLayout()
        text.setSpacing(0)
        self._verdict = QLabel()
        text.addWidget(self._verdict)
        self._runs = QLabel()
        ApplyFont(self._runs, SMALL_FONT_SIZE)
        self._runs.setProperty("subtle", True)
        text.addWidget(self._runs)
        row.addLayout(text)
        row.addStretch(1)
        row.setSpacing(gc.SPACING_ROW)
        self._okButton = FooterButton(self.T("refill.start", "Start"), primary=True)
        self._okButton.clicked.connect(self.OnEnter)
        row.addWidget(self._okButton)
        cancel = FooterButton(self.T("common.cancel", "Cancel"))
        cancel.clicked.connect(lambda: self._ResolveWith(lambda: self._onResult(None)))
        row.addWidget(cancel)
        return row

    # ---- live plan ----

    def _OnHandValue(self) -> int | None:
        value = self._onHand.value()
        return None if (value < 0) else value

    # What the run can spend of the target: 999 at 40 a run is 960
    def _TargetValue(self) -> int:
        target = self._targetSpin.value()
        if self._data.get("wholeRuns") and (self._runCost > 0):
            return target - (target % self._runCost)
        return target

    # A cleared or too low field still holds its previous value
    def _IsFilledIn(self) -> bool:
        return all(spin.hasAcceptableInput() for spin in (self._targetSpin, self._onHand, *self._spins))

    # The plan only fills the fields once, when the window opens; after that every field is the user's
    def _FillPlan(self) -> None:
        onHand = self._OnHandValue()
        if onHand is None:
            return
        counts = PlanRefill(onHand, self._TargetValue(), self._units, self._owned)
        for spin, count in zip(self._spins, counts):
            spin.setValue(count)

    def _Refresh(self) -> None:
        if not self._built:
            return
        onHand = self._OnHandValue()
        counts = [spin.value() for spin in self._spins]
        energy = [count * unit for count, unit in zip(counts, self._units)]
        self._legendValues[0].setText("-" if (onHand is None) else str(onHand))
        for index, (count, unit) in enumerate(zip(counts, self._units)):
            self._legendValues[index + 1].setText(str(count) if (unit == 1) else f"{count} x {unit} ({count * unit})")
            owned = self._owned[index]
            # an unread stock keeps its warning instead
            if owned is not None:
                self._leftAfter[index].setText(self.T("refill.left_after", "Left after: {left}", left=int(owned) - count))
        parts = [onHand or 0] + energy
        self._gauge.SetParts(list(zip(parts, PART_COLORS)), self._TargetValue())
        self._okButton.setEnabled(self._CanStart(onHand, sum(parts)))
        self._RefreshVerdict(onHand, sum(parts))

    def _RefreshVerdict(self, onHand: int | None, spendable: int) -> None:
        if not self._IsFilledIn():
            self._verdict.setText(self.T("refill.not_filled_in", "A field is empty or its number is too low."))
            self._runs.setText("")
            return
        if onHand is None:
            self._verdict.setText(self.T("refill.type_on_hand", "The amount on hand could not be read: type it in."))
            self._runs.setText("")
            return
        target = self._TargetValue()
        if spendable >= target:
            self._verdict.setText(self.T("refill.left_over", "<b>{spare}</b> battery will be left over", spare=spendable - target))
        else:
            self._verdict.setText(self.T("refill.short", "<span style='color:{color}'><b>Short by {short}</b></span>",
                                         color=SHORT_COLOR, short=target - spendable))
        runCost = self._runCost
        self._runs.setText("" if (runCost <= 0) else self.T("refill.runs", "{runs} runs of {cost}",
                                                             runs=min(spendable, target) // runCost, cost=runCost))

    # Start needs the energy on hand and enough to reach the target
    def _CanStart(self, onHand: int | None, spendable: int) -> bool:
        return self._IsFilledIn() and (onHand is not None) and (spendable >= self._TargetValue())

    def OnEnter(self) -> None:
        onHand = self._OnHandValue()
        if onHand is None:
            return
        spendable = onHand + sum(spin.value() * unit for spin, unit in zip(self._spins, self._units))
        if not self._CanStart(onHand, spendable):
            return
        amounts = {str(item.get("key", "")): spin.value() for item, spin in zip(self._items, self._spins)}
        target = self._TargetValue()
        self._ResolveWith(lambda: self._onResult({"onHand": onHand, "target": target, "amounts": amounts}))

    def _ReportDismissal(self) -> None:
        self._onResult(None)


def _VerticalLine() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.VLine)
    line.setProperty("separator", True)
    return line


def OpenRefillGui(reply: Reply, data: dict) -> RefillGUI:
    def OnResult(result: dict | None) -> None:
        if result is None:
            reply("refill_result", {"ok": 0})
        else:
            reply("refill_result", {"ok": 1, **result})

    window = RefillGUI(data, OnResult)
    window.ShowCentered()
    return window
