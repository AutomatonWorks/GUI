"""The update strip under the launch and macro menus: what automaton_commons' AppUpdater reports (a newer release, its
download, a failed install), with What's new and Update. The macro side sends the ready texts (update_status); an
Update click goes back as the update_install notification. Strips already on screen follow every new status.
Help > About's Check for updates (UpdateCheck) asks for a new lookup and shows the line that comes back."""

from __future__ import annotations

import weakref
from collections.abc import Callable

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui.framework.Widgets import Separator
from automaton_gui.I18n import T
from automaton_gui.ipc import Message, Notify

INSTALL_NOTIFY = "update_install"
STRIP_MARGINS = (8, 6, 8, 2)

_status: dict | None = None
_notify: Notify | None = None
_strips: weakref.WeakSet[UpdateStrip] = weakref.WeakSet()
_checks: weakref.WeakSet[UpdateCheck] = weakref.WeakSet()


def SetStatus(status: dict | None, notify: Notify) -> None:
    global _status, _notify
    _status, _notify = status, notify
    for strip in list(_strips):
        strip.Refresh()


class UpdateStrip(QWidget):
    def __init__(self) -> None:
        super().__init__()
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
            _notify(Message(type=INSTALL_NOTIFY))


def SetCheckResult(text: str) -> None:
    for check in list(_checks):
        check.ShowResult(text)


class UpdateCheck(QWidget):
    """About's Check for updates: the button, then the line the macro side answers with (update_check_result)."""

    def __init__(self, onCheck: Callable[[], None], strings: dict | None = None) -> None:
        super().__init__()
        self._onCheck = onCheck
        self._strings = strings
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self._button = QPushButton(T(strings, "about.check_updates", "Check for updates"))
        self._button.clicked.connect(self._Check)
        root.addWidget(self._button, 0, Qt.AlignmentFlag.AlignHCenter)
        self._result = QLabel()
        self._result.setWordWrap(True)
        self._result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result.setProperty("subtle", True)
        self._result.hide()
        root.addWidget(self._result)
        _checks.add(self)

    def _Check(self) -> None:
        self._button.setEnabled(False)
        self._result.setText(T(self._strings, "about.checking_updates", "Checking for updates..."))
        self._result.show()
        self._onCheck()

    def ShowResult(self, text: str) -> None:
        self._button.setEnabled(True)
        self._result.setText(text)
        self._result.show()
