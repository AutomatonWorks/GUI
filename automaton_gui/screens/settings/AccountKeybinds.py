"""The Keybinds window with the game's own keys kept per account: a dropdown on the tabs that hold them picks whose
keys are shown. An account stores only the keys changed for it; the rest come from the conf's [GameKeySettings]."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from automaton_gui.config.SharedKeys import GAME_KEYS_SECTION, MODS_TOGGLE_KEY
from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.screens.accounts.AccountsFile import DisplayAccountName
from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import Section

BAR_MARGINS = (28, 16, 28, 0)
BAR_SPACING = 10
BAR_FONT_SIZE = 12
ACCOUNT_COMBO_WIDTH = 220


def _IsAccountKey(section: str, key: str) -> bool:
    return (section == GAME_KEYS_SECTION) and (key != MODS_TOGGLE_KEY)


class AccountKeybindsEditor(IniEditor):
    def __init__(self, file: str | Path, sections: list, accountsFile: str | Path, accounts: list[str],
                 account: str, **options) -> None:
        self._accountsFile = str(accountsFile)
        self._accounts = accounts
        self._account = account if (account in accounts) else accounts[0]
        self._accountCombos: list[QComboBox] = []
        # unsaved keys of the accounts not on screen: section -> {setting name: key}
        self._drafts: dict[str, dict[str, str]] = {}
        super().__init__(file, sections, **options)

    # ---- the account bar ----
    def _Page(self, cols: list[list[Section]], below: list[Section]) -> QWidget:
        page = super()._Page(cols, below)
        if not any(_IsAccountKey(sec.section, s.key) for col in cols for sec in col for s in sec.settings):
            return page
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self._AccountBar())
        column.addWidget(page, 1)
        return holder

    def _AccountBar(self) -> QWidget:
        bar = QWidget()
        row = QHBoxLayout(bar)
        row.setContentsMargins(*BAR_MARGINS)
        row.setSpacing(BAR_SPACING)
        label = QLabel(self.T("keybinds.editing_for", "Editing keybinds for"))
        ApplyFont(label, BAR_FONT_SIZE, bold=True)
        combo = QComboBox()
        label.setBuddy(combo)
        combo.setMinimumWidth(ACCOUNT_COMBO_WIDTH)
        for section in self._accounts:
            combo.addItem(DisplayAccountName(self._accountsFile, section), section)
        combo.setCurrentIndex(self._accounts.index(self._account))
        combo.currentIndexChanged.connect(lambda index: self.ShowAccount(self._accounts[index]))
        self._accountCombos.append(combo)
        row.addStretch(1)
        row.addWidget(label, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addWidget(combo)
        row.addStretch(1)
        return bar

    def _FitToContent(self) -> None:
        super()._FitToContent()
        barHeight = max(combo.parentWidget().sizeHint().height() for combo in self._accountCombos)
        room = self.screen().availableGeometry().height() - self.height()
        self.resize(self.width(), self.height() + max(0, min(barHeight, room)))

    # ---- switching ----
    @BatchIniReads()
    def ShowAccount(self, account: str) -> None:
        """Shows that account's keys; what was changed for the previous one waits for Save."""
        if account == self._account:
            return
        self._drafts[self._account] = {
            name: self.ValueOf(name) for name in self._AccountKeyNames() if self.ValueOf(name) != self._baseline[name]
        }
        self._account = account
        draft = self._drafts.pop(account, {})
        self._ClearFieldErrors()
        for name in self._AccountKeyNames():
            section, key = name.split(".", 1)
            control = self._controls[name]
            control.warning.ShowMessage("")
            control.SetValue(str(self.ReadValue(section, key, self.settings[name].default)))
            self._baseline[name] = control.value()
            control.SetValue(draft.get(name, self._baseline[name]))
        for combo in self._accountCombos:
            combo.blockSignals(True)
            combo.setCurrentIndex(self._accounts.index(account))
            combo.blockSignals(False)

    def _AccountKeyNames(self) -> list[str]:
        return [name for name in self.settings if _IsAccountKey(*name.split(".", 1))]

    # A swap would hand the shared mods key to one account's game key, or change it from one account's page.
    def _SwapGameKey(self, name: str, value: str) -> str:
        other = self._ClashingKey(name, value)
        if (other is not None) and (_IsAccountKey(*name.split(".", 1)) != _IsAccountKey(*other.split(".", 1))):
            return ""
        return super()._SwapGameKey(name, value)

    # ---- storage ----
    def ReadValue(self, section: str, key: str, fallback: object) -> object:
        shared = super().ReadValue(section, key, fallback)
        if not _IsAccountKey(section, key):
            return shared
        return IniRead(self._accountsFile, self._account, key) or shared

    def IsDirty(self) -> bool:
        return super().IsDirty() or any(self._drafts.values())

    def CommitFile(self) -> None:
        accountKeys = {
            (account, name.split(".", 1)[1]): value
            for account, draft in self._drafts.items() for name, value in draft.items()
        }
        for section, key in [pending for pending in self._pending if _IsAccountKey(*pending)]:
            accountKeys[(self._account, key)] = self._pending.pop((section, key))
        if accountKeys:
            IniApply(self._accountsFile, accountKeys)
        if self._pending:
            super().CommitFile()
        self._drafts.clear()
