from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel

from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.screens.settings.schema.IniFile import BatchIniReads, IniApply, IniRead
from automaton_gui.screens.stages.StageTeam import ActiveAccountSection

PARTS_ROW_SPACING = gc.SPACING_ROW
PARTS_LABEL_FONT_SIZE = gc.APP_FONT_POINT_SIZE


class DailiesPartsRowMixin:
    """Macro menu row with the parts the active account can leave out of its dailies, in a game that sends
    `dailies_parts`. Writes Accounts.ini directly, like the preset row. Needs `self._config` on the host."""

    _partChecks: dict[str, QCheckBox] | None = None

    def _DailiesPartsRow(self) -> QHBoxLayout | None:
        cfg = self._config
        if (cfg is None) or (not cfg.accountsFile) or (not cfg.dailiesParts):
            return None
        row = QHBoxLayout()
        row.setSpacing(PARTS_ROW_SPACING)
        label = QLabel(self.T("macro.dailies_parts", "Include in dailies"))
        ApplyFont(label, PARTS_LABEL_FONT_SIZE)
        row.addWidget(label)
        self._partChecks = {}
        for part in cfg.dailiesParts:
            check = QCheckBox(part["label"])
            check.toggled.connect(lambda checked, key=part["key"]: self._DailiesPartToggled(key, checked))
            self._partChecks[part["key"]] = check
            row.addWidget(check)
        self._ReloadDailiesParts()
        return row

    @BatchIniReads()
    def _ReloadDailiesParts(self) -> None:
        if self._partChecks is None:
            return
        cfg = self._config
        section = ActiveAccountSection(cfg.confFile)
        for part in cfg.dailiesParts:
            check = self._partChecks[part["key"]]
            check.blockSignals(True)
            check.setChecked(IniRead(cfg.accountsFile, section, part["key"], str(part["default"])).strip() == "1")
            check.blockSignals(False)

    def _DailiesPartToggled(self, key: str, checked: bool) -> None:
        cfg = self._config
        IniApply(cfg.accountsFile, {(ActiveAccountSection(cfg.confFile), key): 1 if checked else 0})
