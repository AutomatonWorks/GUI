"""What the game and its libraries are at: the thin footer under the launch and macro menus, and Help > About,
which adds the system the automaton runs on."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from automaton_gui.framework.layout.Window import FIXED_SIZE_DIALOG_FLAGS
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.framework.Widgets import ApplyFont, Separator
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime.I18n import T
from automaton_gui.runtime.Version import APP_VERSION, Components, VersionedTitle
from automaton_gui.screens.ClipboardCopy import CopyFenced
from automaton_gui.screens.UpdateNotice import UpdateStrip
from automaton_gui.system.SystemReport import Section, Sections, SectionsText

FOOTER_FONT_SIZE = 10
FOOTER_SEPARATOR = "  |  "
FOOTER_CORNER_MARGINS = (0, 0, 8, 4)
FOOTER_CORNER_WIDGET_MARGINS = (8, 0, 0, 4)

ABOUT_DIALOG_WIDTH = 400
ABOUT_ROOT_MARGINS = (20, 15, 20, 15)
ABOUT_ROOT_SPACING = 6
ABOUT_SECTION_GAP = 8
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


def WithVersionFooter(content: QWidget, corner: QWidget | None = None) -> QWidget:
    """`content` above the update strip (hidden without an update) and the version footer, the footer in the
    window's bottom right corner outside its margins and `corner` across from it."""
    wrapper = QWidget()
    layout = QVBoxLayout(wrapper)
    layout.setContentsMargins(*FOOTER_CORNER_MARGINS)
    layout.setSpacing(0)
    layout.addWidget(content, 1)
    layout.addWidget(UpdateStrip(wrapper))
    if corner is None:
        layout.addWidget(VersionFooter(), 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        return wrapper
    row = QHBoxLayout()
    row.setContentsMargins(*FOOTER_CORNER_WIDGET_MARGINS)
    row.addWidget(corner)
    row.addStretch(1)
    row.addWidget(VersionFooter(), 0, Qt.AlignmentFlag.AlignBottom)
    layout.addLayout(row)
    return wrapper


class AboutDialog(QDialog):
    """The game's version and each library's, a separator, then the system sections; Copy puts the same
    lines on the clipboard and Open logs folder shows the folder `logFile` is in."""

    def __init__(self, parent: QWidget | None = None, strings: dict | None = None, logFile: str = "") -> None:
        super().__init__(parent)
        self.setWindowFlags(FIXED_SIZE_DIALOG_FLAGS)
        self._strings = strings
        self._logFile = logFile
        self._sections = Sections(strings)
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

        root.addWidget(self._Header(T(strings, "about.dependencies", "Dependencies")))
        root.addLayout(self._ValueGrid(Components()[1:]))
        root.addWidget(Separator())
        for index, section in enumerate(self._sections):
            if index > 0:
                root.addSpacing(ABOUT_SECTION_GAP)
            self._AddSection(root, section)

        root.addLayout(self._Buttons())

    def _AddSection(self, root: QVBoxLayout, section: Section) -> None:
        root.addWidget(self._Header(section.title))
        root.addLayout(self._ValueGrid([(row.label, row.value) for row in section.rows]))

    def _Header(self, text: str) -> QLabel:
        header = QLabel(text)
        ApplyFont(header, ABOUT_HEADER_FONT_SIZE, bold=True)
        return header

    def _ValueGrid(self, rows: list[tuple[str, str]]) -> QGridLayout:
        grid = QGridLayout()
        for row, (name, version) in enumerate(rows):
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
        if self._logFile:
            logs = FooterButton(T(self._strings, "about.open_logs_folder", "Open logs folder"))
            logs.clicked.connect(self._OpenLogsFolder)
            row.addWidget(logs)
        copy = FooterButton(T(self._strings, "about.copy", "Copy"))
        copy.clicked.connect(self._Copy)
        close = FooterButton(T(self._strings, "about.close", "Close"), primary=True)
        close.clicked.connect(self.accept)
        row.addWidget(copy)
        row.addWidget(close)
        return row

    def CopyText(self) -> str:
        versions = "\n".join(f"{name} {version}" for name, version in Components())
        return versions + "\n\n" + SectionsText(self._sections)

    def _Copy(self) -> None:
        CopyFenced(self, self.CopyText(), T(self._strings, "about.copied", "Copied"))

    def _OpenLogsFolder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self._logFile).parent)))
