from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.framework.layout.Window import GuiApp

# Standalone preview window for the S4 base class - the Python analogue of the
# AHK .tools/preview_gui. It exercises every base feature (theme + dark title
# bar, theme menu, anchored centering, Enter-as-primary-action) so the framework
# can be verified visually (screenshot) and headlessly (pytest).


class DemoWindow(GuiApp):
    title = "GuiApp demo (S4)"
    winWidth = 480
    winHeight = 320

    def Build(self) -> None:
        self._fires = 0
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)

        heading = QLabel("Base window: themed, anchored, Enter-aware")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.field = QLineEdit()
        self.field.setPlaceholderText("a text field (Enter still routes)")

        row = QHBoxLayout()
        secondary = QPushButton("Secondary")
        primary = QPushButton("Primary action")
        primary.setProperty("primary", True)
        primary.clicked.connect(self.OnEnter)
        row.addWidget(secondary)
        row.addWidget(primary)

        self.status = QLabel("Press Enter to fire the primary action")
        self.status.setProperty("subtle", True)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(heading)
        layout.addWidget(self.field)
        layout.addLayout(row)
        layout.addStretch(1)
        layout.addWidget(self.status)
        self.setCentralWidget(central)

    def OnEnter(self) -> None:
        self._fires += 1
        self.status.setText(f"Primary action fired x{self._fires}")
