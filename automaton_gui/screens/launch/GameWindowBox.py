from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QKeyEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QApplication, QComboBox, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui.config.Displays import Display, ListDisplays
from automaton_gui.framework.ToggleSwitch import DISABLED_MIX, ToggleSwitch
from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.settings.GeneralTabs import ResolutionName, ResolutionsFitting
from automaton_gui.screens.settings.schema.ChoiceGroups import FillCombo, IndexOfValue
from automaton_gui.screens.settings.schema.SettingsSchema import ChoiceSetting
from automaton_gui.system.DisplayWatch import DisplayWatch
from automaton_gui.theme.Palettes import HexOf, Mix
from automaton_gui.theme.Theme import theme

# ---- layout constants (edit these to restyle this box) ----
BOX_MARGINS = (16, 14, 16, 14)
BOX_SPACING = 12
BOX_COLUMN_SPACING = 12
BOX_ROW_SPACING = 8
BOX_FIELD_WIDTH = 220
BOX_HEADING_FONT_SIZE = 13
BOX_BUTTON_GAP = 6
# the version footer needs the rest of the row
BUTTON_TEXT_MAX_WIDTH = 360
# the text as small as the version footer beside it
BUTTON_FONT_SIZE = 10
BUTTON_PADDING = "4px 10px"
# a mouse only passing over the button opens nothing
HOVER_OPEN_MS = 120
# long enough to cross the gap between the button and the box
HOVER_CLOSE_MS = 300


class GameWindowBox(QWidget):
    """The small box over the macro menu's Display button: monitor, resolution and borderless of the running game.
    It opens under a resting mouse or on a click, asks for the state with an empty change and shows with the answer.
    A pick applies at once through `onChange` and the fields wait for the state that answers it (Answer)."""

    def __init__(self, button: QPushButton, parent: QWidget, onChange: Callable[[dict], None], strings: dict | None) -> None:
        super().__init__(parent)
        self._button = button
        self._onChange = onChange
        self._strings = strings
        self._displays: list[Display] = []
        self._opening = False
        self._changing = False
        self._openTimer = self._Timer(HOVER_OPEN_MS, self._OpenByHover)
        self._closeTimer = self._Timer(HOVER_CLOSE_MS, self._CloseWhenLeft)
        ApplyFont(button, BUTTON_FONT_SIZE)
        button.setStyleSheet(f"QPushButton {{ padding: {BUTTON_PADDING}; }}")
        button.clicked.connect(self._OpenByClick)
        button.installEventFilter(self)
        self.hide()
        # the menu closes the box on a click beside it
        self.setAttribute(Qt.WidgetAttribute.WA_NoMousePropagation, True)
        self._Build()
        DisplayWatch(self, self._DisplaysChanged)

    def _Build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(*BOX_MARGINS)
        root.setSpacing(BOX_SPACING)
        self._heading = QLabel()
        ApplyFont(self._heading, BOX_HEADING_FONT_SIZE, bold=True)
        root.addWidget(self._heading)
        grid = QGridLayout()
        grid.setHorizontalSpacing(BOX_COLUMN_SPACING)
        grid.setVerticalSpacing(BOX_ROW_SPACING)
        self._monitor = QComboBox()
        self._resolution = QComboBox()
        self._borderless = ToggleSwitch(self._strings)
        rows = (
            (self._T("monitor", "Monitor"), self._monitor),
            (self._T("resolution", "Resolution"), self._resolution),
            (self._T("borderless", "Borderless"), self._borderless),
        )
        # greyed like the switch: an empty list looks usable otherwise
        greyed = f"QComboBox:disabled {{ background-color: {HexOf(Mix(theme.palette.surface2, theme.palette.bg, DISABLED_MIX))}; }}"
        self._monitor.setStyleSheet(greyed)
        self._resolution.setStyleSheet(greyed)
        for row, (text, field) in enumerate(rows):
            label = QLabel(text)
            label.setBuddy(field)
            field.setFixedWidth(BOX_FIELD_WIDTH)
            grid.addWidget(label, row, 0)
            grid.addWidget(field, row, 1)
        root.addLayout(grid)
        self._monitor.activated.connect(lambda _index: self._Pick({"monitor": self._monitor.currentData()}))
        self._resolution.activated.connect(lambda _index: self._Pick({"resolution": self._resolution.currentData()}))
        self._borderless.clicked.connect(lambda checked: self._Pick({"borderless": checked}))

    def _T(self, key: str, default: str) -> str:
        return T(self._strings, f"game_window.{key}", default)

    def _Timer(self, ms: int, fn: Callable[[], None]) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(ms)
        timer.timeout.connect(fn)
        return timer

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Enter:
            self._openTimer.start()
        elif event.type() == QEvent.Type.Leave:
            self._openTimer.stop()
            self._closeTimer.start()
        return False

    def leaveEvent(self, event: QEvent) -> None:
        self._closeTimer.start()
        super().leaveEvent(event)

    def _OpenByHover(self) -> None:
        if self.isHidden() and (not self._opening):
            self._opening = True
            self._onChange({})

    # The keyboard gets here too, so the first field takes the focus; hovering leaves it where it is
    def _OpenByClick(self) -> None:
        self._OpenByHover()
        self._monitor.setFocus()

    # An open list or a change under way keeps the box: both take the mouse off it for a moment
    def _CloseWhenLeft(self) -> None:
        if (self.isHidden() and (not self._opening)) or self._HasMouse():
            return
        if self._opening or self._changing or (QApplication.activePopupWidget() is not None):
            self._closeTimer.start()
            return
        self.hide()

    # the answer lists the monitors anew; the one to a change under way does too
    def _DisplaysChanged(self) -> None:
        if not self._changing:
            self._onChange({})

    def _HasMouse(self) -> bool:
        mouse = QCursor.pos()
        return any(widget.rect().contains(widget.mapFromGlobal(mouse)) for widget in (self, self._button))

    def ShowOnButton(self, state: dict) -> None:
        """"Display: MAG 346CQ (UW-QHD)", "Game minimized", or only "Display" without a game."""
        self._displays = ListDisplays()
        index = self._DisplayIndex(state.get("monitor", ""))
        text = self._T("button", "Display")
        minimized = state.get("minimized", False)
        # greyed out it still gets the hover, which asks again and finds a restored game
        self._button.setEnabled(not minimized)
        if minimized:
            text = self._T("minimized", "Game minimized")
        elif index >= 0:
            text = T(self._strings, "game_window.button_state", "Display: {monitor} ({resolution})",
                     monitor=self._displays[index].name, resolution=ResolutionName(state["resolution"]))
        self._SetButtonText(text)

    def _SetButtonText(self, text: str) -> None:
        metrics = self._button.fontMetrics()
        elided = metrics.elidedText(text, Qt.TextElideMode.ElideRight, BUTTON_TEXT_MAX_WIDTH)
        self._button.setText(elided.replace("&", "&&"))
        self._button.setToolTip(text if (elided != text) else "")

    def Answer(self, state: dict) -> None:
        self._changing = False
        self.ShowOnButton(state)
        if state.get("minimized", False):
            self._opening = False
            self.hide()
            return
        if self._opening:
            self._opening = False
            self._Open(state)
        else:
            self._ShowState(state)

    def _Pick(self, change: dict) -> None:
        self._changing = True
        self._EnableFields(False)
        self._onChange(change)

    def _EnableFields(self, enabled: bool, canFrame: bool = False) -> None:
        self._monitor.setEnabled(enabled)
        self._resolution.setEnabled(enabled)
        self._borderless.setEnabled(enabled and canFrame)

    def _Open(self, state: dict) -> None:
        self._ShowState(state)
        self._ShowOverButton()

    def _ShowOverButton(self) -> None:
        self._MoveOverButton()
        self.show()
        self.raise_()

    def _ShowState(self, state: dict) -> None:
        running = state["running"]
        busy = state["busy"]
        if not running:
            self._heading.setText(self._T("not_running", "Game not running"))
        elif busy:
            self._heading.setText(self._T("busy", "Not while a macro runs"))
        else:
            self._heading.setText(self._T("heading", "Game window"))
        self._ShowMonitor(state.get("monitor", ""))
        self._ShowResolution(state.get("resolution", ""))
        self._borderless.setChecked(state.get("borderless", False))
        fillsMonitor = state.get("fillsMonitor", False)
        self._borderless.setToolTip(
            self._T("borderless.fills", "A title bar only fits at a resolution lower than the monitor's.") if fillsMonitor else "")
        self._EnableFields(running and (not busy), not fillsMonitor)

    def _ShowMonitor(self, path: str) -> None:
        self._monitor.clear()
        for display in self._displays:
            self._monitor.addItem(display.label, display.path)
        self._monitor.setCurrentIndex(self._DisplayIndex(path))

    def _ShowResolution(self, resolution: str) -> None:
        index = self._DisplayIndex(self._monitor.currentData() or "")
        display = self._displays[index] if (index >= 0) else None
        self._resolution.clear()
        FillCombo(self._resolution, ChoiceSetting("resolution", "", ResolutionsFitting(display), default=resolution))
        # a size the automaton does not support is not in the list, but it is what the game runs at
        self._resolution.setPlaceholderText(resolution)
        self._resolution.setCurrentIndex(IndexOfValue(self._resolution, resolution))

    def _DisplayIndex(self, path: str) -> int:
        for index, display in enumerate(self._displays):
            if display.path.lower() == path.lower():
                return index
        return -1

    def _MoveOverButton(self) -> None:
        """Right above the button, their left edges in line."""
        self.adjustSize()
        spot = self._button.mapTo(self.parentWidget(), QPoint(0, 0))
        self.move(spot.x(), spot.y() - self.height() - BOX_BUTTON_GAP)

    # Escape closes the box first, the menu only on the next press
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            self._button.setFocus()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(HexOf(theme.palette.surface)))
        painter.setPen(QPen(QColor(HexOf(theme.palette.border)), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
