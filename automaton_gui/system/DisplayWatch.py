from __future__ import annotations

import sys
from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QWidget

WM_DISPLAYCHANGE = 0x007E
# plugging in a monitor sends several
SETTLE_MS = 200


class DisplayWatch(QWidget):
    """A hidden window that runs `onChange` when a monitor changes its resolution, is plugged in or is unplugged.
    Goes away with `parent`."""

    # Not QScreen.geometryChanged: 4K at 200% and FHD at 100% are the same size to Qt.
    def __init__(self, parent: QWidget, onChange: Callable[[], None]) -> None:
        # Windows only tells top-level windows
        super().__init__(parent, Qt.WindowType.Tool)
        self._settle = QTimer(self)
        self._settle.setSingleShot(True)
        self._settle.setInterval(SETTLE_MS)
        self._settle.timeout.connect(onChange)
        # creates the native window without showing it
        self.winId()

    def nativeEvent(self, eventType, message) -> tuple[bool, int]:
        if (sys.platform == "win32") and (wintypes.MSG.from_address(int(message)).message == WM_DISPLAYCHANGE):
            self._settle.start()
        return False, 0
