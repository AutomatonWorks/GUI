"""The system report's facts and sections: what About lists and the log prints."""

from __future__ import annotations

import re
import sys

import pytest

from automaton_gui.system import SystemReport
from automaton_gui.system.MonitorFacts import Monitor, Monitors
from automaton_gui.system.SystemReport import GameFacts, Sections, SectionsText
from automaton_gui.system.WindowsFacts import DisplayLanguage, KeyboardLayout, WindowsVersion

windowsOnly = pytest.mark.skipif(sys.platform != "win32", reason="reads Windows")

FAKE_FACTS = GameFacts(window="1920x1080 on Monitor 1", ocrEngine="rapidocr", ocrLanguages="built into the model",
                       clientVersion="7.2.0", mods="off")


@pytest.fixture
def gameFacts():
    SystemReport.RegisterGameFacts(lambda strings: FAKE_FACTS)
    yield FAKE_FACTS
    SystemReport.RegisterGameFacts(None)


def _Rows(sections) -> dict:
    return {row.label: row for section in sections for row in section.rows}


def test_sections_in_the_order_about_shows_them(gameFacts):
    assert [section.title for section in Sections()] == ["System", "Display", "Language and OCR", "Game"]


def test_game_side_rows_come_from_the_registered_facts(gameFacts):
    rows = _Rows(Sections())
    assert rows["Game window"].value == "1920x1080 on Monitor 1"
    assert rows["OCR engine"].value == "rapidocr"
    assert rows["Client version"].value == "7.2.0"
    assert rows["XXMI mods"].value == "off"


def test_the_log_leaves_out_what_the_screen_report_has(gameFacts, monkeypatch):
    monkeypatch.setattr(SystemReport, "Monitors", lambda: [Monitor(1, 2560, 1440, 125, False)])
    rows = _Rows(Sections())
    assert rows["Monitor 1"].value == "2560x1440 @ 125%, HDR off"
    assert rows["Monitor 1"].log == "125%, HDR off"
    assert rows["Game window"].log == ""


def test_strings_translate_labels_and_values(monkeypatch):
    monkeypatch.setattr(SystemReport, "NightLightOn", lambda: True)
    rows = _Rows(Sections({"about.night_light": "Luz nocturna", "about.on": "activada"}))
    assert rows["Luz nocturna"].value == "activada"


def test_sections_text_indents_rows_under_their_title(gameFacts):
    text = SectionsText(Sections())
    assert "\nGame\n  Client version: 7.2.0\n  XXMI mods: off" in text


@windowsOnly
def test_windows_version_names_the_release_and_build():
    assert re.fullmatch(r".+ \w+ \(\d+\.\d+\)", WindowsVersion())
    assert not WindowsVersion().startswith("Windows")


@windowsOnly
def test_display_language_and_keyboard_layout_are_named():
    assert re.fullmatch(r"[a-z]{2,3}(-\w+)*", DisplayLanguage())
    assert re.search(r"\([0-9A-F]{8}\)$", KeyboardLayout())


@windowsOnly
def test_monitors_are_numbered_from_one():
    monitors = Monitors()
    assert [monitor.number for monitor in monitors] == list(range(1, len(monitors) + 1))
