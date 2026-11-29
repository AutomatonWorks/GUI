"""What the game and its libraries are at: the thin footer under the launch and macro menus, and Help > About."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui import Game as game_conf
from automaton_gui.framework.Widgets import ApplyFont, Separator
from automaton_gui.I18n import T
from automaton_gui.screens.ClipboardCopy import CopyFenced
from automaton_gui.Version import APP_VERSION, Components, VersionedTitle

FOOTER_FONT_SIZE = 10
FOOTER_SEPARATOR = "  |  "
FOOTER_CORNER_MARGINS = (0, 0, 8, 4)

ABOUT_DIALOG_WIDTH = 340
ABOUT_ROOT_MARGINS = (20, 15, 20, 15)
ABOUT_ROOT_SPACING = 6
ABOUT_TITLE_FONT_SIZE = 16
ABOUT_HEADER_FONT_SIZE = 11


def VersionFooter() -> QLabel:
    """"ZZZ Automaton 3.3.76  |  commons 2.16.7  |  GUI 0.1.8  |  Yorha 0.2.0" in small grey light type."""
    footer = QLabel(FOOTER_SEPARATOR.join(f"{name} {version}" for name, version in Components()))
    footer.setProperty("subtle", True)
    ApplyFont(footer, FOOTER_FONT_SIZE)
    font = footer.font()
    font.setWeight(QFont.Weight.Light)
    footer.setFont(font)
    return footer


def WithVersionFooter(content: QWidget) -> QWidget:
    """`content` above the version footer, the footer in the window's bottom right corner outside its margins."""
    wrapper = QWidget()
    layout = QVBoxLayout(wrapper)
    layout.setContentsMargins(*FOOTER_CORNER_MARGINS)
    layout.setSpacing(0)
    layout.addWidget(content, 1)
    layout.addWidget(VersionFooter(), 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
    return wrapper


class AboutDialog(QDialog):
    """The game's version, then each library's, with Copy putting the same lines on the clipboard."""

    def __init__(self, parent: QWidget | None = None, strings: dict | None = None) -> None:
        super().__init__(parent)
        self._strings = strings
        self.setWindowTitle(VersionedTitle(T(strings, "about.window_title", f"{game_conf.APP_NAME} | About")))
        self.setMinimumWidth(ABOUT_DIALOG_WIDTH)

        root = QVBoxLayout(self)
        root.setContentsMargins(*ABOUT_ROOT_MARGINS)
        root.setSpacing(ABOUT_ROOT_SPACING)

        title = QLabel(game_conf.APP_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ApplyFont(title, ABOUT_TITLE_FONT_SIZE, bold=True)
        root.addWidget(title)

        version = QLabel(T(strings, "about.version", "Version {version}", version=APP_VERSION))
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version.setProperty("subtle", True)
        root.addWidget(version)

        root.addWidget(Separator())

        header = QLabel(T(strings, "about.dependencies", "Dependencies"))
        ApplyFont(header, ABOUT_HEADER_FONT_SIZE, bold=True)
        root.addWidget(header)
        root.addLayout(self._LibraryGrid())

        root.addLayout(self._Buttons())

    def _LibraryGrid(self) -> QGridLayout:
        grid = QGridLayout()
        libraries = Components()[1:]
        for row, (name, version) in enumerate(libraries):
            label = QLabel(name)
            label.setProperty("subtle", True)
            value = QLabel(version)
            value.setAlignment(Qt.AlignmentFlag.AlignRight)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(label, row, 0)
            grid.addWidget(value, row, 1)
        return grid

    def _Buttons(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addStretch(1)
        copy = QPushButton(T(self._strings, "about.copy", "Copy"))
        copy.clicked.connect(self._Copy)
        close = QPushButton(T(self._strings, "about.close", "Close"))
        close.setDefault(True)
        close.clicked.connect(self.accept)
        row.addWidget(copy)
        row.addWidget(close)
        return row

    def _Copy(self) -> None:
        text = "\n".join(f"{name} {version}" for name, version in Components())
        CopyFenced(self, text, T(self._strings, "about.copied", "Versions copied"))
