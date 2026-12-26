"""Which key goes with which text for Alt + key access, and how the text shows it."""

from __future__ import annotations

import string

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QKeySequence, QPainter

DIGITS = "1234567890"


def AssignKeys(texts: list[str], taken: set[str]) -> list[str]:
    """One key per text, upper case: a letter of the text, else a digit. An empty text always gets a digit;
    "" once the digits run out."""
    owners: dict[str, int] = {}
    candidates = [[key for key in _Letters(text) if (key not in taken)] for text in texts]

    def Claim(index: int, tried: set[str]) -> bool:
        for key in candidates[index]:
            if key not in owners:
                owners[key] = index
                return True
        for key in candidates[index]:
            if key not in tried:
                tried.add(key)
                if Claim(owners[key], tried):
                    owners[key] = index
                    return True
        return False

    for index in range(len(texts)):
        Claim(index, set())
    keys = [""] * len(texts)
    for key, index in owners.items():
        keys[index] = key
    digits = iter(digit for digit in DIGITS if (digit not in taken))
    withoutText = [index for index, text in enumerate(texts) if not text]
    withoutLetter = [index for index, text in enumerate(texts) if (text and not keys[index])]
    for index in withoutText + withoutLetter:
        keys[index] = next(digits, "")
    return keys


def MarkKey(text: str, key: str) -> str:
    """`text` with Qt's & before `key`, at the start of a word when there is one."""
    index = KeyIndex(text, key)
    if index < 0:
        escaped = text.replace("&", "&&")
        return f"{escaped} (&{key})" if key else escaped
    return text[:index].replace("&", "&&") + "&" + text[index:].replace("&", "&&")


def KeyIndex(text: str, key: str) -> int:
    if not key:
        return -1
    upper = text.upper()
    for index in _WordStarts(text):
        if upper[index] == key:
            return index
    return upper.find(key)


class PaintsAccessKey:
    """For a QPushButton that paints its own text: Alt + key clicks it and text() stays the plain label."""

    accessKey = ""
    # a key this button always has, whatever its text; it is painted without Alt too
    fixedKey = ""

    def AccessText(self) -> str:
        """The text the key is picked from; "" gives the button a digit."""
        return self.text()

    def SetAccessKey(self, key: str) -> None:
        self.accessKey = key
        self.setShortcut(QKeySequence(f"Alt+{key}") if key else QKeySequence())
        self.update()

    # Qt drops the shortcut with every new text (the countdown of a confirm)
    def setText(self, text: str) -> None:
        super().setText(text)
        if self.accessKey:
            self.SetAccessKey(self.accessKey)

    def DrawLabel(self, painter: QPainter, rect: QRectF, flags: int) -> None:
        if KeyIndex(self.text(), self.accessKey) >= 0:
            painter.drawText(rect, int(flags | Qt.TextFlag.TextShowMnemonic), MarkKey(self.text(), self.accessKey))
            return
        painter.drawText(rect, int(flags), self.text())


def _WordStarts(text: str) -> list[int]:
    return [index for index, char in enumerate(text) if char.isalnum() and ((index == 0) or not text[index - 1].isalnum())]


def _Letters(text: str) -> list[str]:
    initials = [text[index].upper() for index in _WordStarts(text)]
    return [key for key in dict.fromkeys(initials + list(text.upper())) if (key in string.ascii_uppercase)]
