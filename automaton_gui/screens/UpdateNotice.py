"""The update strip under the launch and macro menus: what automaton_commons' AppUpdater reports (a newer release, its
download, a failed install), with What's new and Update. The macro side sends the ready texts (update_status); an
Update click goes back as the update_install notification. Strips already on screen follow every new status.
Help > Check for updates asks for a new lookup and shows the line that comes back in a notice, with Update
when there is a newer release."""

from __future__ import annotations

import weakref
from collections.abc import Callable

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui.framework.Widgets import Separator
from automaton_gui.ipc import Message, Notify
from automaton_gui.runtime import Game as game_conf

INSTALL_NOTIFY = "update_install"
STRIP_MARGINS = (8, 6, 8, 2)

_status: dict | None = None
_notify: Notify | None = None
_strips: weakref.WeakSet[UpdateStrip] = weakref.WeakSet()


def SetStatus(status: dict | None, notify: Notify) -> None:
    global _status, _notify
    _status, _notify = status, notify
    for strip in list(_strips):
        strip.Refresh()


def _RequestInstall() -> None:
    if _notify is not None:
        _notify(Message(type=INSTALL_NOTIFY))


class UpdateStrip(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(Separator())
        row = QHBoxLayout()
        row.setContentsMargins(*STRIP_MARGINS)
        self._label = QLabel()
        self._label.setWordWrap(True)
        row.addWidget(self._label, 1)
        self._notesButton = QPushButton()
        self._notesButton.clicked.connect(self._OpenNotes)
        row.addWidget(self._notesButton)
        self._updateButton = QPushButton()
        self._updateButton.setProperty("primary", True)
        self._updateButton.clicked.connect(self._Install)
        row.addWidget(self._updateButton)
        root.addLayout(row)
        _strips.add(self)
        self.Refresh()

    def Refresh(self) -> None:
        if _status is None:
            self.hide()
            return
        self._label.setText(_status["text"])
        self._notesButton.setText(_status["notes"])
        self._notesButton.setVisible(bool(_status["notes_url"]))
        self._updateButton.setText(_status["button"])
        self._updateButton.setEnabled(_status["enabled"])
        self.show()

    def _OpenNotes(self) -> None:
        if _status is not None:
            QDesktopServices.openUrl(QUrl(_status["notes_url"]))

    def _Install(self) -> None:
        if _notify is not None:
            self._updateButton.setEnabled(False)
            _RequestInstall()


# Help > Check for updates: True from the click until the answer, so the menu shows it is looking
_checking = False


def Checking() -> bool:
    return _checking


def StartCheck(onCheck: Callable[[], None]) -> None:
    global _checking
    _checking = True
    onCheck()


def ShowCheckResult(text: str, strings: dict | None = None, updateButton: str = "") -> QWidget:
    """The macro side's answer (update_check_result); `updateButton` is empty when there is nothing to install."""
    global _checking
    _checking = False
    from automaton_gui.screens.Confirm import ChoiceGUI

    buttons = [{"id": "ok", "label": (strings or {}).get("common.ok", "OK"), "primary": not updateButton}]
    if updateButton:
        buttons.insert(0, {"id": "update", "label": updateButton, "primary": True})

    def OnChoice(choice: str) -> None:
        if choice == "update":
            _RequestInstall()

    notice = ChoiceGUI(game_conf.APP_NAME, text, buttons, "ok", OnChoice, strings=strings)
    notice.ShowCentered()
    return notice
