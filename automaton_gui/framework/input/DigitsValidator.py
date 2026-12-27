from __future__ import annotations

import re

from PySide6.QtGui import QIntValidator, QValidator

DIGITS = re.compile(r"[0-9]*")


class DigitsValidator(QIntValidator):
    """QIntValidator also lets a sign and the locale's thousands separator through, which int() cannot read."""

    def validate(self, text: str, position: int):
        if DIGITS.fullmatch(text) is None:
            return QValidator.State.Invalid, text, position
        return super().validate(text, position)
