from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QCursor, QIcon, QPalette
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QMenu, QPushButton, QScrollArea, QWidget

from automaton_gui.framework.feedback.ErrorBubble import ErrorBubble
from automaton_gui.framework.input import Hotkeys
from automaton_gui.framework.RightClickIcon import RightClickIcon
from automaton_gui.runtime.I18n import T

ICON_CLEAR = "\uE74D"
ICON_RESET = "\uE72C"
ICON_BUTTON_WIDTH = 24
ROW_SPACING = 2
# what the input draws around its text: border, padding and the cursor's room
EDIT_TEXT_MARGIN = 22
EXTENDED_SCAN_MASK = 0xE000
NO_TOKEN_VK = 0
MOUSE_BUTTON_NUMBERS = {
    Qt.MouseButton.RightButton: 2,
    Qt.MouseButton.MiddleButton: 3,
    Qt.MouseButton.BackButton: 4,
    Qt.MouseButton.ForwardButton: 5,
}
# Keys a field cannot take by pressing them: Tab and Shift+Tab move between fields, a bare right-click opens this menu
KEY_MENU_HOTKEYS = (Hotkeys.Hotkey("Tab"), Hotkeys.Hotkey("Tab", "+"), Hotkeys.Hotkey("RButton"))
# Qt also moves the focus by itself, to the first field of a page just shown: that must not hide the field's key
LISTENING_REASONS = (Qt.FocusReason.MouseFocusReason, Qt.FocusReason.TabFocusReason,
                     Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ShortcutFocusReason)

SWAP_NOTE_MS = 3000

ConflictChecker = Callable[[str], str]
# Hands the field's current key to the row holding the candidate; returns that row's label, "" if no swap.
SwapHandler = Callable[[str], str]


class HotkeyEdit(QLineEdit):
    capturedValue = Signal(str)

    def __init__(
        self,
        strings: dict | None = None,
        gameKey: bool = False,
        allowModifiers: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._strings = strings
        self._gameKey = gameKey
        self._allowModifiers = allowModifiers
        self._value = ""
        self._listening = False
        self._resumesListening = False
        self._keyMenuPending = False
        self._capture = Hotkeys.Capture()
        self.setReadOnly(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        menuHint = self._Text("hotkey.menu_hint", "Right-click for Tab, Shift + Tab and the right mouse button")
        self.setToolTip(menuHint)
        self._keyMenuAction = self.addAction(QIcon(), QLineEdit.ActionPosition.TrailingPosition)
        self._keyMenuAction.setToolTip(menuHint)
        self._keyMenuAction.triggered.connect(lambda: self._ShowKeyMenu(QCursor.pos()))
        self._keyMenuAction.setVisible(False)
        self.onCandidate: Callable[[str], bool] = lambda value: True
        self.onInvalid: Callable[[Hotkeys.Hotkey | None], None] = lambda hotkey: None
        self.prefixSource: Callable[[], str] = lambda: self._value
        self.advanceAfterCapture: Callable[[], bool] = lambda: True
        self.runKeyMenu: Callable[[QMenu, QPoint], QAction | None] = lambda menu, position: menu.exec(position)
        self._ShowIdle()

    @property
    def listening(self) -> bool:
        return self._listening

    def value(self) -> str:
        return self._value

    # Windows names some keys at length ("Tecla de Multiplicación"), past the width Qt gives any line edit
    def sizeHint(self) -> QSize:
        return self._FitText(super().sizeHint())

    # The editor's columns split the width evenly down to each field's minimum, whatever its size hint
    def minimumSizeHint(self) -> QSize:
        return self._FitText(super().minimumSizeHint())

    def _FitText(self, size: QSize) -> QSize:
        textWidth = self.fontMetrics().horizontalAdvance(self.text())
        return QSize(max(size.width(), textWidth + EDIT_TEXT_MARGIN), size.height())

    def Normalize(self, value: str) -> str:
        return value.strip() if self._gameKey else Hotkeys.EnsurePassthrough(value)

    def SetValue(self, value: str) -> None:
        self._value = self.Normalize(value)
        if not self._listening:
            self._ShowIdle()

    @property
    def capturesKeys(self) -> bool:
        return self._listening

    def StartListening(self) -> None:
        if self._listening:
            return
        self._listening = True
        self._capture.Reset()
        self.setText("")
        self.setPlaceholderText(self._Text("hotkey.press_keys", "Press a key or key combo"))
        self._keyMenuAction.setIcon(RightClickIcon(self.palette().color(QPalette.ColorRole.PlaceholderText)))
        self._keyMenuAction.setVisible(True)

    def StopListening(self) -> None:
        self._listening = False
        self._capture.Reset()
        self._keyMenuAction.setVisible(False)
        self._ShowIdle()

    def _Text(self, key: str, default: str) -> str:
        return T(self._strings, key, default)

    def _ShowIdle(self) -> None:
        parsed = Hotkeys.Parse(self._value)
        self.setText(parsed.Display() if parsed is not None else self._value)
        self.setPlaceholderText(self._Text("hotkey.not_set", "Click, then press a key"))
        self.updateGeometry()

    def _ShowPreview(self) -> None:
        labels = self._capture.Preview()
        self.setText(Hotkeys.LABEL_SEPARATOR.join(labels))

    def _Finish(self, hotkey: Hotkeys.Hotkey | None) -> None:
        value = self._ValueFrom(hotkey) if hotkey is not None else None
        if value is None:
            self.onInvalid(hotkey)
            self._capture.Reset()
            self.setText("")
            return
        if not self.onCandidate(value):
            self.setText("")
            return
        self._value = value
        self.StopListening()
        self.capturedValue.emit(value)
        if self.advanceAfterCapture():
            self._AdvanceToNextField()

    # Setting every key in a row: the next field on screen starts listening, Tab still skips it.
    def _AdvanceToNextField(self) -> None:
        fields = [field for field in self.window().findChildren(HotkeyEdit)
                  if field.isVisible() and field.isEnabled()]
        if self not in fields:
            return
        index = fields.index(self)
        if index + 1 < len(fields):
            nextField = fields[index + 1]
            nextField.setFocus(Qt.FocusReason.TabFocusReason)
            # Only Tab scrolls a QScrollArea to the focused widget; focus set from code does not.
            parent = nextField.parentWidget()
            while (parent is not None) and (not isinstance(parent, QScrollArea)):
                parent = parent.parentWidget()
            if parent is not None:
                parent.ensureWidgetVisible(nextField)

    def _ValueFrom(self, hotkey: Hotkeys.Hotkey) -> str | None:
        if self._gameKey:
            return Hotkeys.GameKeyValue(hotkey, self._allowModifiers)
        if Hotkeys.IsLoneModifier(hotkey):
            return None
        return Hotkeys.EnsurePassthrough(hotkey.WithPrefix(Hotkeys.PrefixOf(self.prefixSource())).ToAhk())

    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        reason = event.reason()
        returnsToWindow = (reason == Qt.FocusReason.ActiveWindowFocusReason) and self._resumesListening
        if (reason in LISTENING_REASONS) or returnsToWindow:
            self.StartListening()

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self._resumesListening = self._listening
        self.StopListening()

    # Qt only asks this for a bare Tab or Shift+Tab; Ctrl/Alt+Tab always reach keyPressEvent.
    # Those two always move between fields; the right-click menu binds them.
    def focusNextPrevChild(self, next_: bool) -> bool:
        if self._listening:
            if not self._capture.HoldsNothingButShift():
                return False
            self.StopListening()
        return super().focusNextPrevChild(next_)

    def KeyMenuChoices(self) -> list[Hotkeys.Hotkey]:
        return [hotkey for hotkey in KEY_MENU_HOTKEYS if self._ValueFrom(hotkey) is not None]

    def _ShowKeyMenu(self, position) -> None:
        menu = QMenu(self)
        actions = {menu.addAction(hotkey.Display()): hotkey for hotkey in self.KeyMenuChoices()}
        chosen = self.runKeyMenu(menu, position)
        if chosen in actions:
            self._Finish(actions[chosen])
        elif self.hasFocus():
            self.StartListening()

    def event(self, event: QEvent) -> bool:
        if self._listening and event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        return super().event(event)

    def mousePressEvent(self, event) -> None:
        button = event.button()
        # A bare right-click opens the key menu; with a key or modifier held it is part of the hotkey.
        if self._listening and (button == Qt.MouseButton.RightButton) and (not self._capture.active):
            self._keyMenuPending = True
            event.accept()
            return
        if self._listening and button in MOUSE_BUTTON_NUMBERS:
            number = MOUSE_BUTTON_NUMBERS[button]
            self._capture.PressMouse(f"mouse{number}", number)
            self._ShowPreview()
            event.accept()
            return
        if not self._listening:
            self.StartListening()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        button = event.button()
        if (button == Qt.MouseButton.RightButton) and self._keyMenuPending:
            self._keyMenuPending = False
            event.accept()
            self._ShowKeyMenu(event.globalPosition().toPoint())
            return
        if self._listening and button in MOUSE_BUTTON_NUMBERS:
            self._Release(f"mouse{MOUSE_BUTTON_NUMBERS[button]}")
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if not self._listening:
            super().keyPressEvent(event)
            return
        event.accept()
        vk = event.nativeVirtualKey()
        if event.isAutoRepeat() or vk == NO_TOKEN_VK:
            return
        if vk == Hotkeys.VK_ESCAPE:
            self.StopListening()
            return
        extended = (event.nativeScanCode() & EXTENDED_SCAN_MASK) == EXTENDED_SCAN_MASK
        self._capture.Press(self._Token(vk, extended), vk, extended)
        self._ShowPreview()

    def keyReleaseEvent(self, event) -> None:
        if not self._listening:
            super().keyReleaseEvent(event)
            return
        event.accept()
        vk = event.nativeVirtualKey()
        if event.isAutoRepeat() or vk == NO_TOKEN_VK:
            return
        extended = (event.nativeScanCode() & EXTENDED_SCAN_MASK) == EXTENDED_SCAN_MASK
        self._Release(self._Token(vk, extended))

    def _Release(self, token: str) -> None:
        wasActive = self._capture.active
        hotkey = self._capture.Release(token)
        if self._capture.active:
            self._ShowPreview()
        elif wasActive:
            self._Finish(hotkey)

    @staticmethod
    def _Token(vk: int, extended: bool) -> str:
        return f"{vk}:{int(extended)}"


class HotkeyField(QWidget):
    valueChanged = Signal(str)

    def __init__(
        self,
        strings: dict | None = None,
        default: str = "",
        gameKey: bool = False,
        allowModifiers: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._strings = strings
        self._gameKey = gameKey
        self._conflictChecker: ConflictChecker | None = None
        self._swapHandler: SwapHandler | None = None
        self._swappedOnCapture = False

        self.edit = HotkeyEdit(strings, gameKey, allowModifiers)
        self._default = self.edit.Normalize(default)
        self.edit.onCandidate = self._AcceptCandidate
        self.edit.onInvalid = self._ShowInvalid
        self.edit.prefixSource = self._PrefixSource
        # Listening clears the next field's text, which would hide the key the swap just gave it.
        self.edit.advanceAfterCapture = lambda: not self._swappedOnCapture
        self.edit.capturedValue.connect(self._Captured)

        self.clearButton = self._IconButton(ICON_CLEAR, self._Text("hotkey.clear", "Clear"))
        self.clearButton.clicked.connect(self._Clear)
        if gameKey:
            self.clearButton.hide()
        self.resetButton = self._IconButton(ICON_RESET, "")
        self.resetButton.clicked.connect(self._Reset)

        self.warning = ErrorBubble(self)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(ROW_SPACING)
        row.addWidget(self.edit, 1)
        row.addWidget(self.clearButton)
        row.addWidget(self.resetButton)

        self._RefreshButtons()

    def value(self) -> str:
        return self.edit.value()

    def SetValue(self, value: str) -> None:
        previous = self.edit.value()
        self.edit.SetValue(value)
        self._RefreshButtons()
        if self.edit.value() != previous:
            self.valueChanged.emit(self.edit.value())

    def SetDefault(self, default: str) -> None:
        self._default = self.edit.Normalize(default)
        self._RefreshButtons()

    def RestoreDefault(self) -> None:
        """Back to the default without the clash check, for resetting a whole group whose defaults never clash."""
        self._Warn("")
        self.SetValue(self._default)

    def SetConflictChecker(self, checker: ConflictChecker | None) -> None:
        self._conflictChecker = checker

    def SetSwapHandler(self, handler: SwapHandler | None) -> None:
        self._swapHandler = handler

    def Accepts(self, value: str) -> bool:
        parsed = Hotkeys.Parse(value)
        return (parsed is not None) and (self.edit._ValueFrom(parsed) is not None)

    def ShowNote(self, message: str) -> None:
        self.warning.ShowNote(message)
        QTimer.singleShot(SWAP_NOTE_MS, lambda: self._HideNote(message))

    def _HideNote(self, message: str) -> None:
        if self.warning.text() == message:
            self._Warn("")

    def _Text(self, key: str, default: str, **kwargs) -> str:
        return T(self._strings, key, default, **kwargs)

    def _IconButton(self, glyph: str, tooltip: str) -> QPushButton:
        button = QPushButton(glyph)
        button.setProperty("role", "iconButton")
        button.setFixedWidth(ICON_BUTTON_WIDTH)
        button.setToolTip(tooltip)
        # Mouse only: Tab walks the key fields, and Backspace/Delete are keys a field can capture
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        return button

    def _PrefixSource(self) -> str:
        return self.edit.value() or self._default

    def _RefreshButtons(self) -> None:
        value = self.edit.value()
        self.clearButton.setEnabled(bool(value))
        self.resetButton.setEnabled(value != self._default)
        parsed = Hotkeys.Parse(self._default)
        shownDefault = parsed.Display() if parsed is not None else self._default
        self.resetButton.setToolTip(
            self._Text("hotkey.reset", "Restore default ({value})", value=shownDefault or "-")
        )

    def _AcceptCandidate(self, value: str) -> bool:
        swappedWith = self._swapHandler(value) if self._swapHandler is not None else ""
        self._swappedOnCapture = bool(swappedWith)
        if swappedWith:
            self.ShowNote(self._Text("hotkey.swapped", "Swapped with {name}.", name=swappedWith))
            return True
        conflict = self._conflictChecker(value) if self._conflictChecker is not None else ""
        if conflict:
            self._Warn(self._Text("hotkey.conflict", "Already used by {name}. Pick another one.", name=conflict))
            return False
        self._Warn("")
        return True

    def _ShowInvalid(self, hotkey: Hotkeys.Hotkey | None) -> None:
        if self._gameKey:
            self._Warn(self._Text("hotkey.invalid_game_key", "That key cannot be used here. Try another one."))
            return
        if hotkey is not None and Hotkeys.IsLoneModifier(hotkey):
            self._Warn(self._Text("hotkey.lone_modifier", "Ctrl, Alt, Shift and Win only work together with another key."))
            return
        self._Warn(self._Text("hotkey.invalid", "That combination is not supported. Try another one."))

    def _Warn(self, message: str) -> None:
        self.warning.ShowMessage(message)

    def _Captured(self, value: str) -> None:
        self._RefreshButtons()
        self.valueChanged.emit(value)

    def _Clear(self) -> None:
        self._Warn("")
        self._Apply("")

    def _Reset(self) -> None:
        if self._AcceptCandidate(self._default):
            self._Apply(self._default)

    def _Apply(self, value: str) -> None:
        self.edit.SetValue(value)
        self._RefreshButtons()
        self.valueChanged.emit(value)
