from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QPushButton, QWidget

KEY_FOCUS = "keyFocus"
KEYBOARD_REASONS = (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)
# the focus comes back to the same control afterwards
PASSING_REASONS = (Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.PopupFocusReason,
                   Qt.FocusReason.MenuBarFocusReason)


def HasKeyFocus(widget: QWidget) -> bool:
    return widget.hasFocus() and bool(widget.property(KEY_FOCUS))


class KeyFocusGuard(QObject):
    """Marks the button or checkbox the keyboard reached, for the theme to outline, and lets Enter press that button
    instead of the window's main action. A mouse click or a window opening marks nothing."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            if isinstance(watched, (QPushButton, QCheckBox)) and (event.reason() not in PASSING_REASONS):
                _Mark(watched, (kind == QEvent.Type.FocusIn) and (event.reason() in KEYBOARD_REASONS))
            return False
        if (kind != QEvent.Type.KeyPress) or (event.key() not in (Qt.Key.Key_Return, Qt.Key.Key_Enter)):
            return False
        if not (isinstance(watched, QPushButton) and HasKeyFocus(watched)):
            return False
        if not event.isAutoRepeat():
            watched.click()
        return True


def _Mark(widget: QWidget, focused: bool) -> None:
    if bool(widget.property(KEY_FOCUS)) == focused:
        return
    widget.setProperty(KEY_FOCUS, focused)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def InstallKeyFocusGuard(app: QApplication) -> None:
    app.installEventFilter(KeyFocusGuard(app))
