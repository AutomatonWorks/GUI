"""Help > About and the version footer: the game's version and each library's, read from their VERSION files."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication, QLabel

import automaton_gui
from automaton_gui.Fakes import FAKE_OPTIONS, FAKE_SECTIONS, FakeConfig
from automaton_gui.screens.About import AboutDialog
from automaton_gui.screens.Launch import LaunchGUI
from automaton_gui.screens.Macro import MacroMenu
from automaton_gui.Version import APP_VERSION, Components

GUI_VERSION = (Path(automaton_gui.__file__).parent / "VERSION").read_text(encoding="ascii").strip()


def _Labels(widget) -> list[str]:
    return [label.text() for label in widget.findChildren(QLabel)]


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


def test_about_copy_puts_every_version_on_the_clipboard(qapp):
    dialog = AboutDialog()
    dialog._Copy()
    copied = QApplication.clipboard().text()
    for name, version in Components():
        assert f"{name} {version}" in copied
    dialog.close()
