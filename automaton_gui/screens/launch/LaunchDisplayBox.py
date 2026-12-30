from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QPushButton, QWidget

from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.launch.GameWindowBox import GameWindowBox
from automaton_gui.screens.settings.GeneralTabs import NATIVE_RESOLUTION, RelistDisplays, ResolutionName
from automaton_gui.screens.settings.schema.ChoiceGroups import FillCombo, IndexOfValue
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import NormalizeChoices

SECTION = "General"
DISPLAY = "launch_display"
RESOLUTION = "launch_resolution"
BORDERLESS = "launch_borderless"
LAUNCH_DISPLAY_KEYS = (DISPLAY, RESOLUTION, BORDERLESS)
KEY_OF_FIELD = {"monitor": DISPLAY, "resolution": RESOLUTION, "borderless": BORDERLESS}


class LaunchDisplayBox(GameWindowBox):
    """The launch menu's Display box: the launch settings of General settings, with their choices and rules.
    A pick is saved at once and `onSaved` runs; Reload() shows what is saved."""

    def __init__(self, button: QPushButton, parent: QWidget, confFile: str, onSaved: Callable[[], None], strings: dict | None) -> None:
        self._confFile = confFile
        self._onSaved = onSaved
        self._settings = {s.key: s for s in game_conf.LaunchOptions(strings) if s.key in LAUNCH_DISPLAY_KEYS}
        super().__init__(button, parent, lambda _change: None, strings)
        self._heading.setText(self._T("launch_heading", "Game window at launch"))
        FillCombo(self._monitor, self._settings[DISPLAY])
        self._monitor.setPlaceholderText(self._settings[DISPLAY].placeholder)
        for field, key in ((self._monitor, DISPLAY), (self._resolution, RESOLUTION), (self._borderless, BORDERLESS)):
            field.setToolTip(self._settings[key].help)
        self.Reload()

    @BatchIniReads()
    def Reload(self) -> None:
        display = self._Saved(DISPLAY)
        self._monitor.setCurrentIndex(IndexOfValue(self._monitor, display))
        self._ListResolutions(display, self._Saved(RESOLUTION))
        self._borderless.setChecked(self._Saved(BORDERLESS).strip() == "1")
        self._ShowPicked()

    def _DisplaysChanged(self) -> None:
        RelistDisplays(self._settings[DISPLAY])
        self._monitor.clear()
        FillCombo(self._monitor, self._settings[DISPLAY])
        self.Reload()

    def _Saved(self, key: str) -> str:
        return IniRead(self._confFile, SECTION, key, str(self._settings[key].default))

    def _ListResolutions(self, display: str, chosen: str) -> None:
        self._settings[DISPLAY].onChange(self, SECTION, display)
        # a size the monitor does not fit becomes "Last used", like in General settings
        self._resolution.setCurrentIndex(max(IndexOfValue(self._resolution, chosen), 0))

    def SetChoices(self, _name: str, choices: list) -> None:
        """What the launch display's onChange calls, on General settings as well as here."""
        NormalizeChoices(self._settings[RESOLUTION], choices)
        self._resolution.clear()
        FillCombo(self._resolution, self._settings[RESOLUTION])

    def _ShowPicked(self) -> None:
        resolution = self._resolution.currentData()
        connected = self._monitor.currentIndex() >= 0
        monitor = self._monitor.currentText() if connected else self._monitor.placeholderText()
        if self._monitor.currentData():
            # without "Display N: "
            monitor = monitor.partition(": ")[2]
        if connected and (resolution or self._monitor.currentData()):
            isSize = resolution not in ("", NATIVE_RESOLUTION)
            size = ResolutionName(resolution) if isSize else self._resolution.currentText()
            text = T(self._strings, "game_window.button_state", "Display: {monitor} ({resolution})", monitor=monitor, resolution=size)
        else:
            text = T(self._strings, "game_window.button_monitor", "Display: {monitor}", monitor=monitor)
        self._SetButtonText(text)

    def _OpenByHover(self) -> None:
        if self.isHidden():
            self.Reload()
            self._ShowOverButton()

    def _Pick(self, change: dict) -> None:
        field, value = next(iter(change.items()))
        updates = {(SECTION, KEY_OF_FIELD[field]): int(value) if (field == "borderless") else value}
        if field == "monitor":
            self._ListResolutions(value, self._resolution.currentData())
            updates[(SECTION, RESOLUTION)] = self._resolution.currentData()
        IniApply(self._confFile, updates)
        self._ShowPicked()
        self._onSaved()
