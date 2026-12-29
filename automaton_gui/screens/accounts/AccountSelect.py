from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPoint, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from automaton_gui.framework.FittedLabel import FittedLabel
from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.framework.NotchButton import KEY_BADGE_PX, FooterButton, NotchButton
from automaton_gui.framework.Widgets import ApplyFont, SectionDivider
from automaton_gui.ipc import Message, Notify, Reply
from automaton_gui.runtime import Game as game_conf
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.runtime.I18n import T
from automaton_gui.screens.About import WithVersionFooter
from automaton_gui.screens.accounts.AccountsFile import ACCOUNT_PREFIX
from automaton_gui.theme import HexOf, theme

# ---- layout constants (edit these to restyle this screen) ----
WINDOW_WIDTH = 900
ROOT_MARGINS = (gc.MARGIN_SCREEN_SIDE, 16, gc.MARGIN_SCREEN_SIDE, 16)
ROOT_SPACING = gc.SPACING_SCREEN
GRID_COLUMNS = 3
GRID_SPACING = 8
CARD_MARGINS = (12, 10, 12, 12)
CARD_SPACING = 2
DETAILS_SPACING = 10
NAME_FONT_SIZE = 12
SMALL_FONT_SIZE = 8
MAIL_FONT_SIZE = 9
STAGE_FONT_SIZE = 9
# keeps the server clear of the cut corner
SERVER_RIGHT_PAD = 10
IMAGE_WIDTH = 84
IMAGE_HEIGHT = 36
STAGE_NAME_LINES = 2
# room for one line and a stage with a two line name, so the cards of every game are the same size
CARD_HEIGHT = 132
LOCKED_OPACITY = 0.5

# AccountSelectGUI: the accounts the game has, as notch buttons in a grid. The game sends
# {accounts: [{slot, name, mail, server, lastUsed, lastUsedAt, current, locked, details}], strings}; locked is
# the account seen in game, which cannot be picked; details is None or
# {lines: [[label, value]], image, caption: [line, ...]}, which each game fills in its own way.
# A click replies `account_chosen {slot}`; closing without one replies `gui_closed {which: "accounts"}`.


def _Label(text: str, size: int, *, bold: bool = False, subtle: bool = False, accent: bool = False) -> QLabel:
    label = QLabel(text)
    ApplyFont(label, size, bold=bold)
    if accent:
        label.setProperty("role", "accent")
    return _Styled(label, subtle)


def _Fitted(text: str, size: int, *, bold: bool = False, subtle: bool = False, lines: int = 1) -> QLabel:
    return _Styled(FittedLabel(text, size, bold=bold, lines=lines), subtle)


def _Styled(label: QLabel, subtle: bool) -> QLabel:
    if subtle:
        label.setProperty("subtle", True)
    # clicks go through to the button underneath
    label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    return label


def _StageImage(path: str) -> QLabel | None:
    pixmap = QPixmap(path)
    if pixmap.isNull():
        return None
    scaled = pixmap.scaled(
        IMAGE_WIDTH, IMAGE_HEIGHT,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    left = (scaled.width() - IMAGE_WIDTH) // 2
    top = (scaled.height() - IMAGE_HEIGHT) // 2
    image = QLabel()
    image.setPixmap(scaled.copy(QRect(left, top, IMAGE_WIDTH, IMAGE_HEIGHT)))
    image.setFixedSize(IMAGE_WIDTH, IMAGE_HEIGHT)
    image.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    return image


class AccountButton(NotchButton):
    """One account: name, server and masked mail, then whatever details the game sent. The slot number sits
    in the corner and is its Alt key, up to 9. The logged in account keeps the accent edge."""

    def __init__(self, account: dict, loggedInText: str) -> None:
        super().__init__()
        self._current = bool(account.get("current"))
        self.slot = int(account["slot"])
        # Alt takes one digit: a higher slot gets whatever key is free
        self.fixedKey = str(self.slot) if (self.slot <= 9) else ""
        self.setAccessibleName(account.get("name", ""))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if account.get("locked"):
            self._Lock()
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*CARD_MARGINS)
        layout.setSpacing(CARD_SPACING)
        layout.addLayout(self._TopRow(account, loggedInText))
        layout.addWidget(_Fitted(account.get("mail", ""), MAIL_FONT_SIZE, subtle=True))
        details = account.get("details")
        if details:
            layout.addWidget(self._Rule())
            for label, value in details.get("lines", []):
                layout.addLayout(self._Line(label, value))
            if details.get("caption"):
                layout.addLayout(self._Stage(details))
        layout.addStretch(1)

    def _Lock(self) -> None:
        self.setEnabled(False)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        faded = QGraphicsOpacityEffect(self)
        faded.setOpacity(LOCKED_OPACITY)
        self.setGraphicsEffect(faded)

    # QPushButton sizes itself from its text, not from a child layout
    def sizeHint(self) -> QSize:
        return self.layout().sizeHint()

    def minimumSizeHint(self) -> QSize:
        return self.layout().minimumSize()

    # the name takes the top left corner
    def KeyBadgeCorner(self) -> QPointF:
        return QPointF(self.width() - KEY_BADGE_PX, self.height() - KEY_BADGE_PX)

    def _TopRow(self, account: dict, loggedInText: str) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, SERVER_RIGHT_PAD, 0)
        row.setSpacing(8)
        row.addWidget(_Fitted(account.get("name", ""), NAME_FONT_SIZE, bold=True))
        if self._current:
            row.addWidget(_Label(loggedInText, SMALL_FONT_SIZE, bold=True, accent=True))
        elif account.get("lastUsed"):
            row.addWidget(self._LastUsed(account["lastUsed"], account.get("lastUsedAt", "")))
        row.addStretch(1)
        row.addWidget(_Label(account.get("server", ""), SMALL_FONT_SIZE, subtle=True))
        return row

    @staticmethod
    def _LastUsed(text: str, tooltip: str) -> QLabel:
        label = _Label(text, SMALL_FONT_SIZE, subtle=True)
        label.setToolTip(tooltip)
        # a label out of the mouse's reach shows no tooltip; it still passes clicks on to the button
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        return label

    @staticmethod
    def _Rule() -> QFrame:
        rule = QFrame()
        rule.setProperty("role", "dividerRule")
        rule.setFixedHeight(1)
        rule.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        return rule

    @staticmethod
    def _Line(label: str, value: str) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(_Label(label, SMALL_FONT_SIZE, subtle=True))
        row.addWidget(_Fitted(value, STAGE_FONT_SIZE))
        row.addStretch(1)
        return row

    @staticmethod
    def _Stage(details: dict) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(DETAILS_SPACING)
        image = _StageImage(details.get("image", ""))
        if image is not None:
            row.addWidget(image)
        text = QVBoxLayout()
        text.setSpacing(0)
        text.addStretch(1)
        *above, name = details["caption"]
        for line in above:
            text.addWidget(_Fitted(line, SMALL_FONT_SIZE, subtle=True))
        nameLines = STAGE_NAME_LINES if details.get("lines") else (STAGE_NAME_LINES + 1)
        text.addWidget(_Fitted(name, STAGE_FONT_SIZE, lines=nameLines))
        text.addStretch(1)
        row.addLayout(text, 1)
        return row

    def _PaintPlain(self, painter: QPainter, outline: QPainterPath, lit: bool) -> int:
        textColor = super()._PaintPlain(painter, outline, lit)
        if self._current and not lit:
            painter.setPen(QPen(QColor(HexOf(theme.palette.accent)), 1))
            painter.drawPath(outline)
        return textColor


class AccountSelectGUI(GuiApp):
    accessKeys = True
    winWidth = WINDOW_WIDTH

    def __init__(
        self,
        data: dict,
        onChoose: Callable[[int], None],
        onCancel: Callable[[], None],
        parent: QWidget | None = None,
        config=None,
        onRefresh: Callable[[], None] | None = None,
    ) -> None:
        # ConfigMenuData; without it, or without an accounts file, the window has no way to Account settings
        self._config = config if (config and config.accountsFile) else None
        self._configEditors: list[GuiApp] = []
        self._onRefresh = onRefresh
        self._accounts: list[dict] = list(data.get("accounts", []))
        self._onChoose = onChoose
        self._onCancel = onCancel
        self._picked = False
        strings = data.get("strings", {})
        self.title = f"{game_conf.APP_NAME} | Account switcher"
        self._labels = strings
        super().__init__(parent, strings=strings)

    # a quick pick window: its menu bar is the one button
    def Menu(self) -> None:
        if self._config is not None:
            self.menuBar().addAction(f"&{self._SettingsLabel()}").triggered.connect(
                lambda checked=False: self._OpenSettings(self._ActiveSection()))

    def _SettingsLabel(self) -> str:
        return T(self._config.strings, "config_menu.account_settings", "Account settings")

    def _ActiveSection(self) -> str:
        from automaton_gui.screens.stages.StageTeam import ActiveAccountSection

        return ActiveAccountSection(self._config.confFile)

    def _OpenSettings(self, section: str) -> None:
        from automaton_gui.screens.settings.ConfigMenu import OpenAccountSettings

        OpenAccountSettings(self, self._config, section)

    def _ShowCardMenu(self, button: AccountButton, position: QPoint) -> None:
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        section = f"{ACCOUNT_PREFIX}{button.slot}"
        menu.addAction(self._SettingsLabel()).triggered.connect(lambda checked=False: self._OpenSettings(section))
        menu.popup(button.mapToGlobal(position))

    # Account settings saved: the game sends the accounts again, for Reload
    def RequestRefresh(self) -> None:
        if self._onRefresh is not None:
            self._onRefresh()

    def Reload(self, data: dict) -> None:
        self._accounts = list(data.get("accounts", []))
        self.Build()
        self.OnBuilt()

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)
        root.addWidget(SectionDivider(self._labels.get("heading", "Accounts")))
        grid = QGridLayout()
        grid.setSpacing(GRID_SPACING)
        loggedIn = self._labels.get("logged_in", "Logged in")
        buttons = [AccountButton(account, loggedIn) for account in self._accounts]
        cardHeight = max([CARD_HEIGHT, *(button.sizeHint().height() for button in buttons)])
        for index, button in enumerate(buttons):
            button.setFixedHeight(cardHeight)
            button.clicked.connect(lambda _=False, slot=button.slot: self._Pick(slot))
            if self._config is not None:
                button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                button.customContextMenuRequested.connect(
                    lambda position, card=button: self._ShowCardMenu(card, position))
            grid.addWidget(button, index // GRID_COLUMNS, index % GRID_COLUMNS)
        # an empty column loses its spacing, which would widen the cards
        for col in range(len(buttons), GRID_COLUMNS):
            grid.addWidget(QWidget(), 0, col)
        for col in range(GRID_COLUMNS):
            grid.setColumnStretch(col, 1)
        root.addLayout(grid)
        root.addStretch(1)
        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = FooterButton(self._labels.get("cancel", "Cancel"))
        cancel.clicked.connect(self.close)
        footer.addWidget(cancel)
        root.addLayout(footer)
        # the first card would take focus on open and look hovered
        central.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        central.setFocus()
        self.setCentralWidget(WithVersionFooter(central))

    def OnBuilt(self) -> None:
        self.resize(self.winWidth, self.sizeHint().height())

    def _Pick(self, slot: int) -> None:
        self._picked = True
        # closed first: the macro side brings the game to the front as soon as it hears the pick
        self.close()
        self._onChoose(slot)

    def OnClose(self) -> bool:
        if not self._picked:
            self._onCancel()
        return False


def OpenAccountSelectGui(reply: Reply, data: dict, notify: Notify | None = None, config=None) -> AccountSelectGUI:
    """`notify` sends `macro_accounts`, which the game answers with the accounts as they are now."""
    window = AccountSelectGUI(
        data,
        onChoose=lambda slot: reply("account_chosen", {"slot": slot}),
        onCancel=lambda: reply("gui_closed", {"which": "accounts"}),
        config=config,
        onRefresh=(lambda: notify(Message(type="macro_accounts", data={}))) if notify else None,
    )
    window.ShowCentered()
    return window
