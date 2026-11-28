from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.theme import Palettes
from automaton_gui.theme.Palettes import Palette, HexOf
from automaton_gui.theme.Theme import theme

# Standalone palette preview: a grid of color swatches plus sample widgets, with
# a picker that switches the active palette live. Used to verify the theming
# engine visually (the Python analogue of the AHK .tools/preview_gui).

_ROLES = [
    "bg", "surface", "surface2", "hover", "border",
    "sep", "text", "subtle", "accent", "accentHi", "primaryFg",
]


def _ReadableFg(rgb: int) -> str:
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#000000" if luma > 140 else "#FFFFFF"


class Swatch(QFrame):
    def __init__(self, role: str) -> None:
        super().__init__()
        self.role = role
        self.setFixedSize(120, 56)
        self._label = QLabel(self)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self._label)

    def ShowColor(self, rgb: int) -> None:
        bg = HexOf(rgb)
        fg = _ReadableFg(rgb)
        self.setStyleSheet(f"QFrame {{ background-color: {bg}; border: 1px solid #80808080; }}")
        self._label.setStyleSheet(f"color: {fg}; background: transparent;")
        self._label.setText(f"{self.role}\n{bg}")


class SwatchWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Theme swatches")
        self.resize(560, 420)

        root = QVBoxLayout(self)

        pickerRow = QHBoxLayout()
        pickerRow.addWidget(QLabel("Palette:"))
        self.picker = QComboBox()
        for pid in Palettes.AllIds():
            self.picker.addItem(pid, pid)
        self.picker.setCurrentText(theme.mode)
        self.picker.currentIndexChanged.connect(self._OnPick)
        pickerRow.addWidget(self.picker, 1)
        root.addLayout(pickerRow)

        grid = QGridLayout()
        self._swatches: list[Swatch] = []
        cols = 4
        for index, role in enumerate(_ROLES):
            swatch = Swatch(role)
            self._swatches.append(swatch)
            grid.addWidget(swatch, index // cols, index % cols)
        root.addLayout(grid)

        sample = QHBoxLayout()
        normalBtn = QPushButton("Button")
        primaryBtn = QPushButton("Primary")
        primaryBtn.setProperty("primary", True)
        line = QLineEdit("text input")
        combo = QComboBox()
        combo.addItems(["One", "Two", "Three"])
        check = QCheckBox("Check")
        check.setChecked(True)
        spin = QSpinBox()
        spin.setValue(7)
        for widget in (normalBtn, primaryBtn, line, combo, check, spin):
            sample.addWidget(widget)
        root.addLayout(sample)
        root.addStretch(1)

        self.Refresh()

    def _OnPick(self) -> None:
        theme.SetMode(self.picker.currentData())
        self.Refresh()

    def Refresh(self) -> None:
        pal: Palette = theme.palette
        for swatch in self._swatches:
            swatch.ShowColor(getattr(pal, swatch.role))
