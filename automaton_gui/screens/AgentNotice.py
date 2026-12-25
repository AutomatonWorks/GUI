from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from automaton_gui.framework.feedback.ResultDialog import DIALOG_ROOT_MARGINS, ResultDialog
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.framework.Portrait import Portraits
from automaton_gui.framework.Widgets import ApplyFont, SectionDivider
from automaton_gui.ipc import Reply
from automaton_gui.screens.teams.TeamCard import MutedPortrait

# ---- layout constants (edit these to restyle this screen) ----
ROOT_SPACING = 16
TOP_SPACING = 20
TEXT_SPACING = 8
HEADING_FONT_SIZE = 15
MAIN_PORTRAIT_PX = 132
SMALL_PORTRAIT_PX = 96
CHARACTER_SPACING = 28
NAME_SPACING = 6
CHARACTERS_PER_ROW = 3
MAX_SUGGESTIONS = 3


class AgentNoticeGUI(ResultDialog):
    """Says what is wrong with the chosen character and which ones to use instead; OK only acknowledges."""

    def __init__(
        self,
        title: str,
        heading: str,
        message: str,
        image: str = "",
        suggestionsTitle: str = "",
        suggestions: list[dict] | None = None,
        timeoutMs: int = 0,
        onResult: Callable[[bool], None] | None = None,
        strings: dict | None = None,
        parent: QWidget | None = None,
        imageMuted: bool = True,
        selected: list[dict] | None = None,
    ) -> None:
        self.title = title
        self._heading = heading
        self._message = message
        self._image = image
        self._imageMuted = imageMuted
        self._selected = selected or []
        self._suggestionsTitle = suggestionsTitle
        self._suggestions = (suggestions or [])[:MAX_SUGGESTIONS]
        self._timeoutMs = max(0, int(timeoutMs))
        self._onResult = onResult
        self._timer: QTimer | None = None
        super().__init__(parent, strings=strings)

    def Menu(self) -> None:
        """No Theme menu: `themed = False` would drop the themed title bar too."""

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*DIALOG_ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)
        root.addLayout(self._Explanation())
        for start in range(0, len(self._selected), CHARACTERS_PER_ROW):
            root.addLayout(self._CharacterRow(self._selected[start:(start + CHARACTERS_PER_ROW)]))
        if self._suggestions:
            root.addWidget(SectionDivider(self._suggestionsTitle))
            root.addLayout(self._CharacterRow(self._suggestions))
        root.addLayout(self._ButtonRow())
        self.setCentralWidget(central)

    def _Explanation(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(TOP_SPACING)
        portrait = self._Portrait(self._image, MAIN_PORTRAIT_PX, muted=self._imageMuted)
        if portrait is not None:
            art = QLabel()
            art.setPixmap(portrait)
            row.addWidget(art, 0, Qt.AlignmentFlag.AlignVCenter)

        texts = QVBoxLayout()
        texts.setSpacing(TEXT_SPACING)
        heading = QLabel(self._heading)
        heading.setWordWrap(True)
        ApplyFont(heading, HEADING_FONT_SIZE, bold=True)
        body = QLabel(self._message)
        body.setWordWrap(True)
        texts.addStretch(1)
        texts.addWidget(heading)
        texts.addWidget(body)
        texts.addStretch(1)
        row.addLayout(texts, 1)
        return row

    def _CharacterRow(self, characters: list[dict]) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(CHARACTER_SPACING)
        row.addStretch(1)
        for character in characters:
            column = QVBoxLayout()
            column.setSpacing(NAME_SPACING)
            portrait = self._Portrait(str(character.get("image", "")), SMALL_PORTRAIT_PX, bool(character.get("muted", False)))
            if portrait is not None:
                picture = QLabel()
                picture.setPixmap(portrait)
                column.addWidget(picture, 0, Qt.AlignmentFlag.AlignHCenter)
            name = QLabel(str(character.get("name", "")))
            name.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            column.addWidget(name)
            # a name whose art is missing stays level with the others
            column.setAlignment(Qt.AlignmentFlag.AlignBottom)
            row.addLayout(column)
        row.addStretch(1)
        return row

    def _Portrait(self, image: str, height: int, muted: bool = False) -> QPixmap | None:
        ratio = self.devicePixelRatioF()
        portrait = Portraits([image], round(height * ratio)) if image else None
        if portrait is None:
            return None
        if muted:
            portrait = MutedPortrait(portrait)
        # set last: MutedPortrait draws a new pixmap, which would lose it
        portrait.setDevicePixelRatio(ratio)
        return portrait

    def _ButtonRow(self) -> QHBoxLayout:
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        ok = FooterButton(self.T("common.ok", "OK"), primary=True)
        ok.clicked.connect(self._Acknowledge)
        buttons.addWidget(ok)
        return buttons

    def OnBuilt(self) -> None:
        super().OnBuilt()
        if self._timeoutMs > 0:
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(self._TimeOut)
            timer.start(self._timeoutMs)
            self._timer = timer

    def OnEnter(self) -> None:
        self._Acknowledge()

    def _Acknowledge(self) -> None:
        self._ResolveWith(lambda: self._Report(False))

    def _TimeOut(self) -> None:
        self._ResolveWith(lambda: self._Report(True))

    def _Report(self, timedOut: bool) -> None:
        if self._onResult is not None:
            self._onResult(timedOut)

    def _Settle(self) -> None:
        super()._Settle()
        if self._timer is not None:
            self._timer.stop()

    def _ReportDismissal(self) -> None:
        self._Report(False)


def OpenAgentNoticeGui(
    reply: Reply,
    title: str,
    heading: str,
    message: str,
    image: str = "",
    suggestionsTitle: str = "",
    suggestions: list[dict] | None = None,
    timeoutMs: int = 0,
    strings: dict | None = None,
    imageMuted: bool = True,
    selected: list[dict] | None = None,
) -> AgentNoticeGUI:
    """Show the notice and reply `agent_notice_result {timed_out}` once it closes."""

    def OnResult(timedOut: bool) -> None:
        reply("agent_notice_result", {"timed_out": 1 if timedOut else 0})

    window = AgentNoticeGUI(
        title,
        heading,
        message,
        image=image,
        suggestionsTitle=suggestionsTitle,
        suggestions=suggestions,
        timeoutMs=timeoutMs,
        onResult=OnResult,
        strings=strings,
        imageMuted=imageMuted,
        selected=selected,
    )
    window.ShowCentered()
    return window
