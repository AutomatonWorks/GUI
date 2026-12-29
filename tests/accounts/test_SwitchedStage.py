"""An account switch with its own stage button, and the picker that offers one stage type."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

from automaton_gui.preview.Fakes import FAKE_STAGES, FAKE_TYPES
from automaton_gui.screens.accounts.AccountManager import AccountManagerGUI
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import BoolSetting, Group

TYPE_ID = 6
STAGES = FAKE_STAGES[TYPE_ID]


@pytest.fixture
def editor(qapp, tmp_path):
    file = tmp_path / "Accounts.ini"
    IniApply(file, {("Account0", "mail"): "a@b.c", ("Account1", "mail"): "b@b.c", ("Account1", "Weekly"): 1,
                    ("Account1", "WeeklyStage"): STAGES[0].id})
    groups = [Group("Preset stage", [BoolSetting("Weekly", "Weekly boss", default=0, stageKey="WeeklyStage", stageType=TYPE_ID)])]
    return AccountManagerGUI(file, groups, stageTypes=FAKE_TYPES, stageStages=FAKE_STAGES)


def _StageButton(editor):
    return editor._scroll.widget().findChild(QPushButton)


def _OpenPicker(editor):
    editor._controls["Account0.Weekly"].setChecked(True)
    _StageButton(editor).click()
    return editor._childEditors[-1]


def test_TheStageButtonFollowsTheSwitch(editor):
    assert not _StageButton(editor).isEnabled()
    editor._controls["Account0.Weekly"].setChecked(True)
    assert _StageButton(editor).isEnabled()
    editor._controls["Account0.Weekly"].setChecked(False)
    assert not _StageButton(editor).isEnabled()


def test_EachAccountShowsItsOwn(editor):
    assert _StageButton(editor).toolTip() == "not set"
    editor.ShowSection("Account1")
    assert _StageButton(editor).isEnabled()
    assert _StageButton(editor).toolTip() == STAGES[0].name


def test_ThePickerOffersOnlyTheOneType(editor):
    picker = _OpenPicker(editor)
    chips = [picker._typeChips.Chip(index) for index in range(picker._typeChips.count())]
    assert [chip.typeID for chip in chips] == [stageType.id for stageType in FAKE_TYPES]
    assert [chip.typeID for chip in chips if chip.isEnabled()] == [TYPE_ID]
    assert picker._CurrentTypeId() == TYPE_ID
    for key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
        QTest.keyClick(picker._typeChips, key)
        assert picker._CurrentTypeId() == TYPE_ID


def test_APickIsSavedAndShown(editor):
    picker = _OpenPicker(editor)
    picker._SelectStageById(STAGES[1].id)
    picker._Confirm()
    assert IniRead(editor.file, "Account0", "WeeklyStage") == str(STAGES[1].id)
    assert _StageButton(editor).toolTip() == STAGES[1].name
