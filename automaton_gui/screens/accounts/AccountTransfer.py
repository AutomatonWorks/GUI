from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from automaton_gui.config.SharedKeys import GAME_KEYS_SECTION, MODS_TOGGLE_KEY
from automaton_gui.runtime import Game
from automaton_gui.screens.accounts.AccountsFile import ACCOUNT_PREFIX, DisplayAccountName, ExistingAccounts
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead

VERSION = 1
PRIVATE = {"mail", "email", "passwd", "password", "uid", Game.ACCOUNT_NAME_KEY.casefold()}


def _PortableKeys() -> dict:
    sources = ((Game.ACCOUNTS, ACCOUNT_PREFIX), (Game.CONF, GAME_KEYS_SECTION))
    return {
        key.name: key
        for schema, section in sources for group in schema.sections if group.name == section
        for key in group.keys
        if not key.secret and (key.name.casefold() not in PRIVATE) and (key.name != MODS_TOGGLE_KEY)
    }


@BatchIniReads()
def _ImportName(file: str) -> str:
    names = {DisplayAccountName(file, section).casefold() for section in ExistingAccounts(file)}
    number = 1
    while f"import{number}" in names:
        number += 1
    return f"Import{number}"


def _ReadExport(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or (data.get("game") != Game.APP_NAME) or (data.get("version") != VERSION):
        raise ValueError("Incompatible account")
    settings = data.get("settings")
    if not isinstance(settings, dict) or not settings:
        raise ValueError("Missing settings")
    keys = _PortableKeys()
    for name, value in settings.items():
        if (name not in keys) or not isinstance(value, str) or not value.isprintable():
            raise ValueError("Invalid account setting")
        if isinstance(keys[name].default, int) and value and not (0 <= int(value) <= 2147483647):
            raise ValueError("Invalid account number")
    return settings


class AccountTransfer:
    def _TransferFilter(self) -> str:
        return self.T("account.file_filter", "Account (*.json)")

    @BatchIniReads()
    def _ExportSettings(self) -> dict[str, str]:
        settings = {}
        for key in _PortableKeys():
            name = f"{self._section}.{key}"
            value = IniRead(self.file, self._section, key, "\b")
            if (name in self._baseline) and not self.settings[name].transient:
                current = str(self.ValueOf(name))
                if (current != self._baseline[name]) or (value == "\b"):
                    value = current
            if value != "\b":
                settings[key] = value
        return settings

    def _ExportAccount(self) -> None:
        name = _ImportName(self.file)
        path, _ = QFileDialog.getSaveFileName(self, self._exportBtn.text(), f"{name}.json", self._TransferFilter())
        if not path:
            return
        try:
            data = {"version": VERSION, "game": Game.APP_NAME, "name": name, "settings": self._ExportSettings()}
            content = json.dumps(data, ensure_ascii=False, indent=2)
            if Path(path).suffix.lower() == ".json":
                Path(path).write_text(content, encoding="utf-8")
            else:
                # The save dialog only confirmed overwriting the exact path it returned.
                with open(path + ".json", "x", encoding="utf-8") as handle:
                    handle.write(content)
        except OSError:
            QMessageBox.warning(self, self.windowTitle(), self.T("account.export_error", "Could not export the account."))

    def _ImportAccount(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, self._importBtn.text(), "", self._TransferFilter())
        if not path:
            return
        try:
            settings = _ReadExport(Path(path))
            if not self._SettlePendingEdits():
                return
            accountId = self._NextAccountId()
            if accountId is None:
                self._Rebuild()
                return
            section = f"{ACCOUNT_PREFIX}{accountId}"
            settings[Game.ACCOUNT_NAME_KEY] = _ImportName(self.file)
            settings["mail"] = ""
            IniApply(self.file, {(section, key): value for key, value in settings.items()})
        except (OSError, ValueError, RecursionError):
            QMessageBox.warning(self, self.windowTitle(), self.T("account.import_error", "Could not import the account."))
            return
        self._wroteChanges = True
        self._ReloadAccounts(section)
