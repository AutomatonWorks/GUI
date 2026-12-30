from __future__ import annotations

from collections.abc import Callable

from automaton_gui.screens.settings.schema.SettingsSchema import Setting, SettingType


class FieldRules:
    """Applies the schema's required / disabledBy / enabledBy / shownBy / shownWhen / fixedWhen / choiceWhen /
    onChange flags, shared by IniEditor and AccountManagerGUI. Needs the screen's `settings`, `_controls`, `_rowWidgets`,
    `_rowVisibility`, `_saveBtn` and `_MissingRequired` (FieldValues)."""

    def _WireRules(self) -> None:
        for name, s in self.settings.items():
            section = name.partition(".")[0]
            if s.shownBy:
                self._WireShownBy(name, section, s)
            if s.shownWhen:
                self._WireShownWhen(name, section, s)
            if s.fixedWhen and (s.type == SettingType.CHOICE):
                self._WireFixedWhen(name, section, s)
            if s.choiceWhen:
                self._WireChoiceWhen(name, section, s)
            if s.disabledBy or s.enabledBy or (s.fixedWhen and (s.type == SettingType.BOOL)):
                self._WireGreying(name, section, s)
            if s.type == SettingType.CHOICE and (s.onChange is not None or s.required):
                self._controls[name].currentIndexChanged.connect(self._ChoiceHandler(name, section, s))
            elif s.type == SettingType.BOOL and s.onChange is not None:
                box = self._controls[name]
                box.toggled.connect(lambda checked, sec=section, st=s: st.onChange(self, sec, checked))
                # fire once to sync dependents to the loaded state
                s.onChange(self, section, box.isChecked())

    # Runs after the baseline: a loaded value the dependents no longer offer shows as an unsaved change.
    def _SyncDependentChoices(self) -> None:
        for name, s in self.settings.items():
            if (s.type == SettingType.CHOICE) and (s.onChange is not None):
                s.onChange(self, name.partition(".")[0], self.ValueOf(name))

    def _WireShownBy(self, name: str, section: str, s: Setting) -> None:
        source = self._controls[f"{section}.{s.shownBy}"]
        setVisible = self._rowVisibility[name]

        def Sync() -> None:
            setVisible(bool(source.text().strip()))

        source.textChanged.connect(Sync)
        Sync()

    def _WireShownWhen(self, name: str, section: str, s: Setting) -> None:
        key, value = s.shownWhen
        source = self._controls[f"{section}.{key}"]
        setVisible = self._rowVisibility[name]

        def Sync() -> None:
            setVisible(str(source.currentData()) == str(value))

        source.currentIndexChanged.connect(Sync)
        Sync()

    def _WireFixedWhen(self, name: str, section: str, s: Setting) -> None:
        key, value, text = s.fixedWhen
        source = self._controls[f"{section}.{key}"]
        label = self._rowWidgets[name][0]

        def Sync() -> None:
            isFixed = str(source.currentData()) == str(value)
            label.setEnabled(not isFixed)
            self._controls[name].ShowFixed(text if isFixed else "")

        source.currentIndexChanged.connect(Sync)
        Sync()

    def _WireChoiceWhen(self, name: str, section: str, s: Setting) -> None:
        option, key, value = s.choiceWhen
        source = self._controls[f"{section}.{key}"]

        def Sync() -> None:
            self._controls[name].Offer(option, str(source.currentData()) == str(value), s.default)

        source.currentIndexChanged.connect(Sync)
        Sync()

    def _WireGreying(self, name: str, section: str, s: Setting) -> None:
        # each switch with the state that greys the row out
        switches = [(self._controls[f"{section}.{key}"], greyingState)
                    for key, greyingState in ((s.disabledBy, True), (s.enabledBy, False)) if key]

        isSwitchFixed = bool(s.fixedWhen) and (s.type == SettingType.BOOL)

        def Sync(*_) -> None:
            greyed = any(switch.isChecked() == greyingState for switch, greyingState in switches)
            if isSwitchFixed:
                isFixed = str(self._controls[f"{section}.{s.fixedWhen[0]}"].currentData()) == str(s.fixedWhen[1])
                self._fixedTexts[name].setVisible(isFixed)
                greyed = greyed or isFixed
            for target in self._rowWidgets[name]:
                target.setEnabled(not greyed)

        for switch, _state in switches:
            switch.toggled.connect(Sync)
        if isSwitchFixed:
            self._controls[f"{section}.{s.fixedWhen[0]}"].currentIndexChanged.connect(Sync)
        Sync()

    def _ChoiceHandler(self, name: str, section: str, s: Setting) -> Callable[[int], None]:
        combo = self._controls[name]

        def Handler(index: int) -> None:
            if s.onChange is not None:
                s.onChange(self, section, combo.itemData(index) if index >= 0 else "")
            self._RefreshSaveEnabled()

        return Handler

    def _RefreshSaveEnabled(self) -> None:
        self._saveBtn.setEnabled(not self._MissingRequired())
