"""Qt's Tab order is the order widgets were created in, so content built again later lands behind everything else."""

from __future__ import annotations

from itertools import pairwise

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget


def ChainTabOrder(widgets: list[QWidget]) -> None:
    for before, after in pairwise(widgets):
        QWidget.setTabOrder(before, after)


def TabBefore(content: QWidget, following: list[QWidget]) -> None:
    """Tab goes through `content`, just added to its window, and then through `following`."""
    ChainTabOrder([_LastStop(content), *following])


def _LastStop(content: QWidget) -> QWidget:
    last = widget = content
    while (widget is content) or content.isAncestorOf(widget):
        takesTab = bool(widget.focusPolicy().value & Qt.FocusPolicy.TabFocus.value)
        if takesTab and (widget.focusProxy() is None):
            last = widget
        widget = widget.nextInFocusChain()
        if widget is content:
            break
    return last
