from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import QCheckBox, QVBoxLayout

from automaton_gui.framework.Widgets import ApplyFont
from automaton_gui.screens.stages.StageList import LIST_ROW_HEIGHT
from automaton_gui.screens.stages.StageModel import Stage, StageType

TOGGLE_FONT_SIZE = 14
TOGGLE_HEIGHT = 22
TOGGLE_GAP = 6


def HasUnavailable(stages: dict[int, list[Stage]]) -> bool:
    return any(stage.unavailable for typeStages in stages.values() for stage in typeStages)


class StageAvailability:
    """StageSelectGUI's stages that cannot run right now: hidden until the toggle under the list shows them, and
    never startable. Needs the window's `_stages`, `_stageList`, `_stageRows`, `_preset`, `T`, `_CurrentTypeId`,
    `_CurrentStageId`, `_CurrentStage`, `_PopulateStages`, `_SelectStageById` and `_OnStageChanged`."""

    _showUnavailable: QCheckBox | None = None

    # Only built when a stage needs it, so the other games' windows stay as they are
    def _AddUnavailableToggle(self, column: QVBoxLayout) -> None:
        if self._preset or (not HasUnavailable(self._stages)):
            return
        self._showUnavailable = QCheckBox(self.T("stage_select.show_unavailable", "Show unavailable stages"))
        ApplyFont(self._showUnavailable, TOGGLE_FONT_SIZE)
        self._showUnavailable.setFixedHeight(TOGGLE_HEIGHT)
        self._showUnavailable.toggled.connect(lambda _on: self._RefillStages())
        column.setSpacing(TOGGLE_GAP)
        column.addWidget(self._showUnavailable)

    # The picked stage stays picked while it is still listed
    def _RefillStages(self) -> None:
        picked = self._CurrentStageId()
        self._PopulateStages(self._CurrentTypeId())
        self._SelectStageById(picked)
        self._OnStageChanged()

    # Not remembered: every opening starts with them hidden
    def _HideUnavailable(self) -> None:
        if self._showUnavailable is not None:
            self._showUnavailable.blockSignals(True)
            self._showUnavailable.setChecked(False)
            self._showUnavailable.blockSignals(False)

    def _ShowsAll(self) -> bool:
        return self._preset or ((self._showUnavailable is not None) and self._showUnavailable.isChecked())

    def _ListedStages(self, typeID: int) -> list[Stage]:
        stages = self._stages.get(typeID, [])
        return stages if self._ShowsAll() else [stage for stage in stages if not stage.unavailable]

    # The toggle takes the place of one row, on the types that have something to show
    def _FitToggle(self, typeID: int) -> None:
        if self._showUnavailable is None:
            return
        isNeeded = any(stage.unavailable for stage in self._stages.get(typeID, []))
        self._showUnavailable.setVisible(isNeeded)
        rows = self._stageRows - (1 if isNeeded else 0)
        self._stageList.setMaximumHeight((LIST_ROW_HEIGHT * rows) + 2)

    # The status only tells the stages apart while all of them are listed
    def _BadgeFor(self, stage: Stage) -> str:
        return stage.badge or (stage.status if ((not self._preset) and self._ShowsAll()) else "")

    # A picked stage that cannot run blocks like a type that cannot
    def _WithStageBlock(self, stageType: StageType) -> StageType:
        stage = None if self._preset else self._CurrentStage()
        if (stage is None) or (not stage.unavailable) or stageType.unavailable:
            return stageType
        return replace(stageType, unavailable=stage.unavailable)
