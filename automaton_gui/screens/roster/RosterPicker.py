from __future__ import annotations

from collections.abc import Callable, Iterable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.screens.roster.RosterTile import RosterTile
from automaton_gui.screens.settings.schema.SettingsSchema import RosterItem

# The window a roster setting opens over its settings window: every character with a checkbox,
# newest first or by name, all of them or one rank. Save hands the enabled ids to the setting;
# the settings window is the one that writes them.

COLUMNS = 9
BAR_MARGINS = (20, 12, 20, 8)
FOOTER_MARGINS = (20, 12, 20, 12)
GRID_MARGINS = (16, 4, 16, 8)
GRID_HORIZONTAL_SPACING = 4
GRID_VERTICAL_SPACING = 2
SCROLLBAR_ROOM = 18
SCREEN_MARGIN = 60


class RosterPicker(GuiApp):
    themed = False
    accessKeys = True

    def __init__(
        self,
        title: str,
        hint: str,
        items: Iterable[RosterItem],
        enabled: Iterable[int],
        onSave: Callable[[set[int]], None],
        strings: dict | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self.title = title
        self._hint = hint
        self._newestFirst = list(items)
        self._initial = set(enabled)
        self._onSave = onSave
        self._byName = False
        super().__init__(parent, strings=strings)
        self.setWindowModality(Qt.WindowModality.WindowModal)

    # ---- build ----
    def Build(self) -> None:
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self._hintBar = self._HintBar()
        self._toolBar = self._ToolBar()
        self._footer = self._Footer()
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(self._Tiles())
        outer.addWidget(self._hintBar)
        outer.addWidget(self._toolBar)
        outer.addWidget(self._scroll, 1)
        outer.addWidget(self._footer)
        self.setCentralWidget(central)

    def OnBuilt(self) -> None:
        self._Arrange()
        self._ShowCount()
        self._FitToTiles()

    def _HintBar(self) -> QWidget:
        bar, row = self._Bar(BAR_MARGINS)
        row.addWidget(QLabel(self._hint))
        row.addStretch(1)
        self._count = QLabel()
        row.addWidget(self._count)
        return bar

    def _ToolBar(self) -> QWidget:
        bar, row = self._Bar(BAR_MARGINS)
        self._orderBtn = QPushButton()
        self._orderBtn.clicked.connect(self._SwapOrder)
        row.addWidget(self._orderBtn)
        self._rankBtns: dict[str, QPushButton] = {}
        for rank in sorted({item.rank for item in self._newestFirst}, reverse=True):
            button = QPushButton(self.T("roster.rank", "{rank} rank", rank=rank))
            button.setCheckable(True)
            button.setProperty("filter", True)
            button.toggled.connect(self._Arrange)
            self._rankBtns[rank] = button
            row.addWidget(button)
        row.addStretch(1)
        defaults = QPushButton(self.T("roster.defaults", "Defaults"))
        defaults.clicked.connect(self._SetShownToDefaults)
        row.addWidget(defaults)
        for key, text, on in (("enable_all", "Enable all", True), ("disable_all", "Disable all", False)):
            button = QPushButton(self.T(f"roster.{key}", text))
            button.clicked.connect(lambda _=False, state=on: self._SetShown(state))
            row.addWidget(button)
        return bar

    def _Footer(self) -> QWidget:
        bar, row = self._Bar(FOOTER_MARGINS)
        cancel = FooterButton(self.T("common.cancel", "Cancel"))
        cancel.clicked.connect(self.close)
        save = FooterButton(self.T("common.save", "Save"), primary=True)
        save.clicked.connect(self.Save)
        row.addStretch(1)
        row.addWidget(save)
        row.addWidget(cancel)
        return bar

    @staticmethod
    def _Bar(margins: tuple[int, int, int, int]) -> tuple[QWidget, QHBoxLayout]:
        bar = QWidget()
        row = QHBoxLayout(bar)
        row.setContentsMargins(*margins)
        row.setSpacing(gc.SPACING_ROW)
        return bar, row

    def _Tiles(self) -> QWidget:
        content = QWidget()
        self._grid = QGridLayout(content)
        self._grid.setContentsMargins(*GRID_MARGINS)
        self._grid.setHorizontalSpacing(GRID_HORIZONTAL_SPACING)
        self._grid.setVerticalSpacing(GRID_VERTICAL_SPACING)
        self._grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._tiles = []
        for item in self._newestFirst:
            tile = RosterTile(item, content)
            tile.box.setChecked(item.id in self._initial)
            tile.box.toggled.connect(self._ShowCount)
            self._tiles.append(tile)
        return content

    # Big enough for every tile, unless the screen is smaller
    def _FitToTiles(self) -> None:
        content = self._scroll.widget().sizeHint()
        bars = sum(bar.sizeHint().height() for bar in (self._hintBar, self._toolBar, self._footer))
        height = content.height() + bars + (2 * self._scroll.frameWidth())
        room = self.screen().availableGeometry().height() - SCREEN_MARGIN
        self.resize(content.width() + SCROLLBAR_ROOM, min(height, room))

    # ---- order and filter ----
    def ShownTiles(self) -> list[RosterTile]:
        """The tiles in the order they are drawn: no rank button pressed shows every rank."""
        ranks = {rank for rank, button in self._rankBtns.items() if button.isChecked()}
        shown = [tile for tile in self._tiles if (not ranks) or (tile.item.rank in ranks)]
        return sorted(shown, key=lambda tile: tile.item.name.casefold()) if self._byName else shown

    def _Arrange(self, *_) -> None:
        while self._grid.count():
            self._grid.takeAt(0)
        shown = self.ShownTiles()
        for tile in self._tiles:
            tile.setVisible(tile in shown)
        for index, tile in enumerate(shown):
            self._grid.addWidget(tile, index // COLUMNS, index % COLUMNS, Qt.AlignmentFlag.AlignTop)
        self._orderBtn.setText(self.T("roster.by_name", "Order: A to Z") if self._byName
                               else self.T("roster.newest", "Order: newest first"))

    def _SwapOrder(self) -> None:
        self._byName = not self._byName
        self._Arrange()

    # ---- values ----
    def _SetShown(self, on: bool) -> None:
        for tile in self.ShownTiles():
            tile.box.setChecked(on)

    def _SetShownToDefaults(self, *_) -> None:
        for tile in self.ShownTiles():
            tile.box.setChecked(tile.item.isDefault)

    def Enabled(self) -> set[int]:
        return {tile.item.id for tile in self._tiles if tile.box.isChecked()}

    def _ShowCount(self, *_) -> None:
        self._count.setText(self.T("roster.count", "{count} of {total} enabled",
                                   count=len(self.Enabled()), total=len(self._tiles)))

    def Menu(self) -> None:
        pass

    def Save(self, *_) -> None:
        self._onSave(self.Enabled())
        self.close()

    def OnEnter(self) -> None:
        self.Save()
