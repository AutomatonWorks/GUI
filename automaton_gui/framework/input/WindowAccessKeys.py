from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QMainWindow, QMenuBar, QPushButton, QWidget

from automaton_gui.framework.input.AccessKeys import AssignKeys, MarkKey, PaintsAccessKey

PLAIN_TEXT = "accessPlainText"
MARKED_TEXT = "accessMarkedText"
# longer than the click a key gives a button, which can change the texts and what is shown
REFRESH_MS = 200


class WindowAccessKeys(QObject):
    """While Alt is held, every button, checkbox and labelled field of `window` shows a key that activates it."""

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self._window = window
        self._shown = False
        self._refresh = QTimer(self)
        self._refresh.setSingleShot(True)
        self._refresh.setInterval(REFRESH_MS)
        self._refresh.timeout.connect(self._Show)
        # on the app: the menu bar can take the Alt release before the window sees it
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.KeyPress:
            if (event.key() == Qt.Key.Key_Alt) and self._IsForWindow(watched):
                self._Show()
        elif kind == QEvent.Type.ShortcutOverride:
            if self._shown and (event.key() != Qt.Key.Key_Alt):
                self._refresh.start()
        elif kind == QEvent.Type.KeyRelease:
            if event.key() == Qt.Key.Key_Alt:
                self._Hide()
        elif (kind == QEvent.Type.WindowDeactivate) and (watched is self._window):
            self._Hide()
        return False

    # A field capturing a hotkey needs Alt for itself
    def _IsForWindow(self, watched: QObject) -> bool:
        return (isinstance(watched, QWidget) and (watched.window() is self._window)
                and not getattr(watched, "capturesKeys", False))

    def _Show(self) -> None:
        self._shown = True
        everyControl = _Controls(self._window.centralWidget())
        fixed = [control for control in everyControl if getattr(control, "fixedKey", "")]
        for control in fixed:
            _SetKey(control, control.fixedKey)
        controls = [control for control in everyControl if control not in fixed]
        taken = _MenuKeys(self._window) | {control.fixedKey for control in fixed}
        keys = AssignKeys([_Text(control) for control in controls], taken)
        for control, key in zip(controls, keys):
            _SetKey(control, key)

    def _Hide(self) -> None:
        if not self._shown:
            return
        self._shown = False
        self._refresh.stop()
        for control in _Controls(self._window.centralWidget()):
            _SetKey(control, "")


# window.menuBar() would create one
def _MenuKeys(window: QMainWindow) -> set[str]:
    menuBar = window.menuWidget()
    if not isinstance(menuBar, QMenuBar):
        return set()
    mnemonics = [QKeySequence.mnemonic(action.text()).toString() for action in menuBar.actions()]
    return {mnemonic[-1].upper() for mnemonic in mnemonics if mnemonic}


# A field with a label is reached through the label, which carries the key
def _Controls(root: QWidget) -> list[QWidget]:
    labels = [label for label in root.findChildren(QLabel) if (label.buddy() is not None)]
    labelled = [label.buddy() for label in labels]
    buttons = [button for kind in (QPushButton, QCheckBox) for button in root.findChildren(kind)
               if (button not in labelled) and _CanShowKey(button)]
    return [control for control in labels + buttons if control.isVisibleTo(root)]


# A +, a - or an icon has no room for one
def _CanShowKey(button: QWidget) -> bool:
    return isinstance(button, PaintsAccessKey) or any(char.isalnum() for char in button.text())


def _Text(control: QWidget) -> str:
    if isinstance(control, PaintsAccessKey):
        return control.AccessText()
    isMarked = (control.property(MARKED_TEXT) == control.text())
    return control.property(PLAIN_TEXT) if isMarked else control.text()


def _SetKey(control: QWidget, key: str) -> None:
    if isinstance(control, PaintsAccessKey):
        control.SetAccessKey(key)
        return
    plain = _Text(control)
    marked = MarkKey(plain, key) if key else plain
    control.setText(marked)
    control.setProperty(PLAIN_TEXT, plain)
    control.setProperty(MARKED_TEXT, marked)
