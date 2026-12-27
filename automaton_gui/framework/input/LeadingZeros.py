from __future__ import annotations

import re

from PySide6.QtWidgets import QLineEdit

# a lone 0 stays
LEADING_ZEROS = re.compile(r"^\s*0+(?=\d)")


def DropLeadingZeros(field: QLineEdit) -> None:
    """Typed or pasted zeros in front of a number vanish. For a spin box pass its lineEdit()."""
    def OnEdited(text: str) -> None:
        zeros = LEADING_ZEROS.match(text)
        if zeros is None:
            return
        cursor = max(0, field.cursorPosition() - zeros.end())
        field.setText(text[zeros.end():])
        field.setCursorPosition(cursor)

    field.textEdited.connect(OnEdited)
