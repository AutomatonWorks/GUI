from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from automaton_gui.framework.feedback.ResultDialog import DIALOG_ROOT_MARGINS, ResultDialog
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.ipc import Reply
from automaton_gui.runtime import GUIConstants as gc
from automaton_gui.screens.settings.editor.ChoiceCombo import ChoiceCombo
from automaton_gui.screens.settings.schema.ChoiceGroups import FillCombo, IndexOfValue
from automaton_gui.screens.settings.schema.SettingsSchema import Setting

# ---- layout constants (edit these to restyle this screen) ----
ROOT_SPACING = 18
FORM_HORIZONTAL_SPACING = 16
FORM_VERTICAL_SPACING = 8


class OptionsGUI(ResultDialog):
    """A few dropdowns to answer before something starts; nothing is saved."""

    winWidth = 380

    def __init__(self, title: str, settings: list[Setting], values: dict, onResult: Callable[[dict | None], None],
                 strings: dict | None = None) -> None:
        self.title = title
        self._settings = settings
        self._values = values
        self._onResult = onResult
        self._combos: dict[str, ChoiceCombo] = {}
        super().__init__(strings=strings)

    def Build(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(*DIALOG_ROOT_MARGINS)
        root.setSpacing(ROOT_SPACING)

        form = QFormLayout()
        form.setHorizontalSpacing(FORM_HORIZONTAL_SPACING)
        form.setVerticalSpacing(FORM_VERTICAL_SPACING)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        for setting in self._settings:
            combo = ChoiceCombo()
            combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            FillCombo(combo, setting)
            combo.setCurrentIndex(IndexOfValue(combo, self._values.get(setting.key, setting.default)))
            combo.currentIndexChanged.connect(self._SyncRules)
            label = QLabel(setting.label)
            label.setBuddy(combo)
            form.addRow(label, combo)
            self._combos[setting.key] = combo
        self._SyncRules()
        root.addLayout(form)
        root.addStretch(1)

        buttons = QHBoxLayout()
        buttons.setSpacing(gc.SPACING_ROW)
        buttons.addStretch(1)
        ok = FooterButton(self.T("common.ok", "OK"), primary=True)
        ok.clicked.connect(self.OnEnter)
        cancel = FooterButton(self.T("common.cancel", "Cancel"))
        cancel.clicked.connect(self.close)
        buttons.addWidget(ok)
        buttons.addWidget(cancel)
        root.addLayout(buttons)
        self.setCentralWidget(central)

    def _SyncRules(self) -> None:
        for setting in self._settings:
            if setting.fixedWhen:
                key, value, text = setting.fixedWhen
                isFixed = str(self._combos[key].currentData()) == str(value)
                self._combos[setting.key].ShowFixed(text if isFixed else "")
            if setting.choiceWhen:
                option, key, value = setting.choiceWhen
                isOffered = str(self._combos[key].currentData()) == str(value)
                self._combos[setting.key].Offer(option, isOffered, setting.default)

    def OnEnter(self) -> None:
        values = {key: combo.currentData() for key, combo in self._combos.items()}
        self._ResolveWith(lambda: self._onResult(values))

    def _ReportDismissal(self) -> None:
        self._onResult(None)


def OpenOptionsGui(reply: Reply, data: dict) -> OptionsGUI:
    """Reply `options_result {ok, values}`; closing the window is a Cancel."""

    def OnResult(values: dict | None) -> None:
        reply("options_result", {"ok": 0 if values is None else 1, "values": values or {}})

    window = OptionsGUI(data.get("title", ""), data["settings"], data.get("values", {}), OnResult, data.get("strings", {}))
    window.ShowCentered()
    return window
