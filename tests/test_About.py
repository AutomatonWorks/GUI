"""Help > About and the version footer: the game's version and each library's, read from their VERSION files,
then the system sections."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

import automaton_gui
from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_SECTIONS, FakeConfig
from automaton_gui.runtime.Version import APP_VERSION, Components
from automaton_gui.screens import UpdateNotice
from automaton_gui.screens.About import AboutDialog
from automaton_gui.screens.launch.Launch import LaunchGUI
from automaton_gui.screens.launch.Macro import MacroMenu
from automaton_gui.system import SystemReport
from automaton_gui.system.SystemReport import GameFacts, Sections

GUI_VERSION = (Path(automaton_gui.__file__).parent / "VERSION").read_text(encoding="ascii").strip()
FAKE_FACTS = GameFacts(window="2560x1440 on Monitor 1", ocrEngine="Windows.Media.Ocr", ocrLanguages="en-US, es-ES",
                       clientVersion="2.4.0", mods="on")


def _Labels(widget) -> list[str]:
    return [label.text() for label in widget.findChildren(QLabel)]


def _Buttons(widget) -> list[str]:
    return [button.text() for button in widget.findChildren(QPushButton)]


@pytest.fixture
def gameFacts():
    SystemReport.RegisterGameFacts(lambda strings: FAKE_FACTS)
    yield FAKE_FACTS
    SystemReport.RegisterGameFacts(None)


def test_components_list_the_game_then_the_libraries():
    names = [name for name, _ in Components()]
    assert names[1:] == ["commons", "GUI", "Yorha"]
    assert Components()[0][1] == APP_VERSION
    assert ("GUI", GUI_VERSION) in Components()


def test_package_version_matches_its_file():
    assert automaton_gui.__version__ == GUI_VERSION


def test_launch_and_macro_menus_show_the_versions_footer(qapp):
    footer = f"GUI {GUI_VERSION}"
    for window in (LaunchGUI(FAKE_OPTIONS, config=FakeConfig()), MacroMenu(FAKE_SECTIONS, config=FakeConfig())):
        assert any(footer in text for text in _Labels(window))
        window.close()


def test_help_menu_has_about(qapp):
    window = LaunchGUI(FAKE_OPTIONS, config=FakeConfig())
    helpMenu = next(action.menu() for action in window.menuBar().actions() if "Help" in action.text())
    helpMenu.aboutToShow.emit()
    assert "About" in [action.text() for action in helpMenu.actions()]
    window.close()


def test_about_shows_every_system_row(qapp, gameFacts):
    dialog = AboutDialog()
    labels = _Labels(dialog)
    for section in Sections():
        assert section.title in labels
        for row in section.rows:
            assert row.label in labels
            assert row.value in labels
    dialog.close()


def test_about_without_a_game_side_has_no_game_section(qapp):
    dialog = AboutDialog()
    labels = _Labels(dialog)
    assert "Windows" in labels
    assert "Game" not in labels
    assert "Game window" not in labels
    dialog.close()


def test_about_copy_puts_versions_then_system_on_the_clipboard(qapp, gameFacts):
    dialog = AboutDialog()
    dialog._Copy()
    copied = QApplication.clipboard().text()
    for name, version in Components():
        assert f"{name} {version}" in copied
    assert "  Client version: 2.4.0" in copied
    assert copied.index("Yorha") < copied.index("System")
    dialog.close()


def test_open_logs_folder_only_with_a_log_file(qapp, tmp_path):
    withLog = AboutDialog(logFile=str(tmp_path / "Fake.log"))
    withoutLog = AboutDialog()
    assert "Open logs folder" in _Buttons(withLog)
    assert "Open logs folder" not in _Buttons(withoutLog)
    withLog.close()
    withoutLog.close()


def _HelpItems(window) -> dict:
    helpMenu = next(action.menu() for action in window.menuBar().actions() if "Help" in action.text())
    helpMenu.aboutToShow.emit()
    return {action.text(): action for action in helpMenu.actions()}


def test_help_menu_checks_for_updates_only_when_the_macro_side_can_answer(qapp):
    config = FakeConfig()
    withoutCheck = LaunchGUI(FAKE_OPTIONS, config=config)
    assert "Check for updates" not in _HelpItems(withoutCheck)
    config.onCheckForUpdates = lambda: None
    withCheck = LaunchGUI(FAKE_OPTIONS, config=config)
    assert "Check for updates" in _HelpItems(withCheck)
    withoutCheck.close()
    withCheck.close()


def test_check_for_updates_asks_then_shows_the_answer(qapp):
    asked = []
    config = FakeConfig()
    config.onCheckForUpdates = lambda: asked.append(True)
    window = LaunchGUI(FAKE_OPTIONS, config=config)
    _HelpItems(window)["Check for updates"].trigger()
    assert asked == [True]
    assert not _HelpItems(window)["Checking for updates..."].isEnabled()
    notice = UpdateNotice.ShowCheckResult("Test-Automaton 3.4.0 is the latest version.")
    assert "Test-Automaton 3.4.0 is the latest version." in _Labels(notice)
    assert "Check for updates" in _HelpItems(window)
    notice.close()
    window.close()
