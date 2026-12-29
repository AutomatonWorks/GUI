from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.framework.Widgets import ApplyFont, SectionDivider
from automaton_gui.ipc import Reply
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.I18n import T

# ---- layout constants (edit these to restyle this screen) ----
WINDOW_WIDTH = 560
ROOT_MARGINS = (gc.MARGIN_SCREEN_SIDE, 16, gc.MARGIN_SCREEN_SIDE, 20)
ROOT_SPACING = gc.SPACING_SCREEN
ROW_SPACING = 10
COLUMN_SPACING = 18
NAME_FONT_SIZE = 12
STAGE_FONT_SIZE = gc.APP_FONT_POINT_SIZE
COMBO_WIDTH = 180

# AllAccountsGUI: which accounts a run over several of them plays, and on which it ends. The game sends
# {accounts: [{slot, name, stage, problem, last, end_screen}], end_screens: [[value, label]], strings}; an account
# with a problem cannot be played and shows it. Start replies `all_accounts_chosen {slots, end_screen}`, the slots in
# the order they are played; closing without it replies `gui_closed {which: "all_accounts"}`.


class AllAccountsGUI(GuiApp):
    accessKeys = True
    winWidth = WINDOW_WIDTH

    def __init__(self, data: dict, onStart: Callable[[list[int], int], None], onCancel: Callable[[], None]) -> None:
        self._accounts: dict[int, dict] = {int(account["slot"]): account for account in data["accounts"]}
        self._endScreens: list = data["end_screens"]
        self._onStart = onStart
        self._onCancel = onCancel
        self._started = False
        self._checks: dict[int, QCheckBox] = {}
        self._radios: dict[int, QRadioButton] = {}
        self._lastGroup: QButtonGroup | None = None
        strings = data.get("strings", {})
        self.title = T(strings, "all_accounts.title", "Do everything for all")
        super().__init__(None, strings=strings)

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)
        root.addWidget(SectionDivider(self.T("all_accounts.heading", "Accounts to play")))
        root.addLayout(self._AccountGrid())
        self._order = QLabel()
        self._order.setTextFormat(Qt.TextFormat.PlainText)
        self._order.setWordWrap(True)
        ApplyFont(self._order, STAGE_FONT_SIZE)
        self._order.setProperty("subtle", True)
        root.addWidget(self._order)
        root.addLayout(self._EndScreenRow())
        root.addStretch(1)
        root.addLayout(self._Footer())
        self.setCentralWidget(central)
        self._PickFirstLast()
        self._Refresh()

    def OnBuilt(self) -> None:
        self.setFixedWidth(self.winWidth)
        self.resize(self.winWidth, self.sizeHint().height())

    def _AccountGrid(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setHorizontalSpacing(COLUMN_SPACING)
        grid.setVerticalSpacing(ROW_SPACING)
        grid.setColumnStretch(1, 1)
        self._lastGroup = QButtonGroup(self)
        for row, (slot, account) in enumerate(self._accounts.items()):
            playable = not account["problem"]
            check = QCheckBox(account["name"].replace("&", "&&"))
            ApplyFont(check, NAME_FONT_SIZE, bold=True)
            check.setChecked(playable)
            check.setEnabled(playable)
            check.toggled.connect(lambda _checked: self._Refresh())
            self._checks[slot] = check
            grid.addWidget(check, row, 0)

            note = QLabel(account["problem"] or account["stage"])
            note.setTextFormat(Qt.TextFormat.PlainText)
            note.setWordWrap(True)
            note.setProperty("subtle", True)
            ApplyFont(note, STAGE_FONT_SIZE)
            grid.addWidget(note, row, 1)

            last = QRadioButton(self.T("all_accounts.last", "Last"))
            self._radios[slot] = last
            self._lastGroup.addButton(last, slot)
            grid.addWidget(last, row, 2)
        self._lastGroup.idClicked.connect(lambda _slot: self._Refresh())
        return grid

    def _EndScreenRow(self) -> QHBoxLayout:
        row = QHBoxLayout()
        label = QLabel(self.T("all_accounts.end_screen", "End screen"))
        self._endScreen = QComboBox()
        self._endScreen.setFixedWidth(COMBO_WIDTH)
        for value, text in self._endScreens:
            self._endScreen.addItem(text, value)
        label.setBuddy(self._endScreen)
        # the account whose end screen the dropdown shows
        self._endScreenSlot: int | None = None
        row.addWidget(label)
        row.addWidget(self._endScreen)
        row.addStretch(1)
        return row

    def _Footer(self) -> QHBoxLayout:
        footer = QHBoxLayout()
        footer.setSpacing(gc.SPACING_ROW)
        footer.addStretch(1)
        self._start = FooterButton(self.T("all_accounts.start", "Start"), primary=True)
        self._start.clicked.connect(self._Start)
        footer.addWidget(self._start)
        cancel = FooterButton(self.T("common.cancel", "Cancel"))
        cancel.clicked.connect(self.close)
        footer.addWidget(cancel)
        return footer

    def _Ticked(self) -> list[int]:
        return [slot for slot, check in self._checks.items() if check.isChecked()]

    def _PickFirstLast(self) -> None:
        for slot, account in self._accounts.items():
            if account["last"] and self._checks[slot].isChecked():
                self._radios[slot].setChecked(True)

    # The accounts in the order they are played.
    def Order(self) -> list[int]:
        last = self._lastGroup.checkedId()
        return [slot for slot in self._Ticked() if slot != last] + ([last] if (last in self._accounts) else [])

    def _Refresh(self) -> None:
        ticked = self._Ticked()
        for slot, radio in self._radios.items():
            radio.setEnabled(slot in ticked)
        # an unticked account cannot stay the last one
        if ticked and (self._lastGroup.checkedId() not in ticked):
            self._radios[ticked[-1]].setChecked(True)
        self._start.setEnabled(bool(ticked))
        self._endScreen.setEnabled(bool(ticked))
        if not ticked:
            self._order.setText(self.T("all_accounts.none", "Pick at least one account"))
            return
        order = self.Order()
        names = ", ".join(self._accounts[slot]["name"] for slot in order)
        self._order.setText(self.T("all_accounts.order", "Order: {names}", names=names))
        if self._endScreenSlot != order[-1]:
            self._endScreenSlot = order[-1]
            self._endScreen.setCurrentIndex(max(0, self._endScreen.findData(self._accounts[order[-1]]["end_screen"])))

    def OnEnter(self) -> None:
        if self._start.isEnabled():
            self._Start()

    def _Start(self) -> None:
        self._started = True
        order, endScreen = self.Order(), self._endScreen.currentData()
        # closed first: the run brings the game to the front as soon as it hears the pick
        self.close()
        self._onStart(order, endScreen)

    def OnClose(self) -> bool:
        if not self._started:
            self._onCancel()
        return False


def OpenAllAccountsGui(reply: Reply, data: dict) -> AllAccountsGUI:
    window = AllAccountsGUI(
        data,
        onStart=lambda slots, endScreen: reply("all_accounts_chosen", {"slots": slots, "end_screen": endScreen}),
        onCancel=lambda: reply("gui_closed", {"which": "all_accounts"}),
    )
    window.ShowCentered()
    return window
