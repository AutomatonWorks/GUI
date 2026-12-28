from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtWidgets import QApplication, QInputDialog, QMenu

from automaton_gui.runtime.I18n import T
from automaton_gui.runtime.Version import VersionedTitle
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead

# The numbers a lock's rule works with, edited in its submenu. The game sends them as `lock_limits`:
# {lockId: [{key, default, max, not_below?, not_above?}]}; they are account settings, and the last two name another
# one of the same lock.


@dataclass(frozen=True)
class LockLimits:
    """The limits of all locks for one account."""
    accountsFile: str
    section: str
    limits: dict[str, list[dict]]

    def Value(self, limit: dict) -> int:
        """The saved number, its default when that is none or out of range."""
        text = IniRead(self.accountsFile, self.section, limit["key"], "").strip()
        return int(text) if (text.isdecimal() and (int(text) <= limit["max"])) else limit["default"]

    def Range(self, lockId: str, limit: dict) -> tuple[int, int]:
        others = {other["key"]: other for other in self.limits[lockId]}
        low = self.Value(others[limit["not_below"]]) if ("not_below" in limit) else 0
        high = self.Value(others[limit["not_above"]]) if ("not_above" in limit) else limit["max"]
        return low, high

    def AddTo(self, menu: QMenu, strings: dict, lockId: str, name: str, onChanged: Callable[[], None]) -> None:
        for limit in self.limits.get(lockId, []):
            text = T(strings, f"config_menu.lock_limit.{limit['key']}", "{limit}: {value}...",
                     limit=limit["key"], value=self.Value(limit))
            action = menu.addAction(text)
            action.triggered.connect(
                lambda checked=False, limit=limit: self._Edit(strings, lockId, limit, name, onChanged))

    def _Edit(self, strings: dict, lockId: str, limit: dict, name: str, onChanged: Callable[[], None]) -> None:
        current = self.Value(limit)
        low, high = self.Range(lockId, limit)
        value = AskLimit(strings, name, limit["key"], current, low, high)
        if (value is None) or (value == current):
            return
        IniApply(self.accountsFile, {(self.section, limit["key"]): value})
        onChanged()


def AskLimit(strings: dict, name: str, key: str, current: int, low: int, high: int) -> int | None:
    """The number the user types in, None when they cancel."""
    value, accepted = QInputDialog.getInt(
        QApplication.activeWindow(),
        VersionedTitle(name),
        T(strings, f"config_menu.lock_limit_label.{key}", "{limit} ({min} to {max}):", limit=key, min=low, max=high),
        current, low, high,
    )
    return value if accepted else None
