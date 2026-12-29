"""The macro menu's row with the parts an account can leave out of its dailies."""

import pytest

from automaton_gui.preview.Fakes import FAKE_SECTIONS, FakeConfig
from automaton_gui.screens.launch.Macro import MacroMenu
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead


@pytest.fixture
def config(tmp_path):
    conf = tmp_path / "game.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accounts = tmp_path / "Accounts.ini"
    IniApply(accounts, {("Account0", "mail"): "a@b.c", ("Account1", "mail"): "b@b.c", ("Account1", "PartA"): 0})
    cfg = FakeConfig(confFile=str(conf), accountsFile=str(accounts))
    cfg.stageTeams = None
    cfg.dailiesParts = [{"key": "PartA", "label": "A", "default": 1}, {"key": "PartB", "label": "B", "default": 0}]
    return cfg


def _Checked(window):
    return {key: check.isChecked() for key, check in window._partChecks.items()}


def test_UnsavedPartsShowTheirDefaultAndEachAccountItsOwn(qapp, config):
    window = MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)
    assert _Checked(window) == {"PartA": True, "PartB": False}
    window._accountCombo.setCurrentIndex(1)
    assert _Checked(window) == {"PartA": False, "PartB": False}
    assert IniRead(config.accountsFile, "Account0", "PartA", "") == ""


def test_AClickIsSavedToTheActiveAccountOnly(qapp, config):
    window = MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)
    window._partChecks["PartA"].click()
    window._partChecks["PartB"].click()
    assert IniRead(config.accountsFile, "Account0", "PartA", "") == "0"
    assert IniRead(config.accountsFile, "Account0", "PartB", "") == "1"
    assert IniRead(config.accountsFile, "Account1", "PartB", "") == ""


def test_AGameWithoutOptionalPartsHasNoRow(qapp, config):
    config.dailiesParts = []
    assert MacroMenu(FAKE_SECTIONS, config=config, showPresetRow=True)._partChecks is None
