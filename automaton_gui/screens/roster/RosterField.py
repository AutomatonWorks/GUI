from __future__ import annotations

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QPushButton

from automaton_gui.config.Roster import ChangesFrom, EnabledIds
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.roster.RosterPicker import RosterPicker
from automaton_gui.screens.settings.schema.SettingsSchema import Setting


class RosterField(QPushButton):
    """The button of a roster setting: shows how many characters are enabled and opens the list.
    Its value is the saved text (config/Roster.py)."""

    def __init__(self, setting: Setting, strings: dict | None = None) -> None:
        super().__init__()
        self._setting = setting
        self._strings = strings
        self._defaults = {item.id for item in setting.roster if item.isDefault}
        self._picker: RosterPicker | None = None
        self.SetValue("")
        self.clicked.connect(self.OpenPicker)

    def value(self) -> str:
        return ChangesFrom(self._defaults, self._enabled)

    def SetValue(self, value: str) -> None:
        known = {item.id for item in self._setting.roster}
        self._SetEnabledIds(EnabledIds(self._defaults, value) & known)

    def _SetEnabledIds(self, enabled: set[int]) -> None:
        self._enabled = enabled
        self._ShowCount()

    # Greyed out nobody is enabled, but the picks stay for when it is switched on again
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self._ShowCount()

    def _ShowCount(self) -> None:
        self.setText(T(self._strings, "roster.count", "{count} of {total} enabled",
                       count=len(self._enabled) if self.isEnabled() else 0, total=len(self._setting.roster)))

    def OpenPicker(self) -> RosterPicker:
        self._picker = RosterPicker(
            self._setting.label, self._setting.help, self._setting.roster, self._enabled, self._SetEnabledIds,
            strings=self._strings, parent=self.window(),
        )
        self._picker.ShowCentered()
        return self._picker
