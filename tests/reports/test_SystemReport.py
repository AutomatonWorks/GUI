"""The system report's facts and sections: what About lists and the log prints."""

from __future__ import annotations

import pytest

from automaton_gui.system import SystemReport
from automaton_gui.system.MonitorFacts import Monitor
from automaton_gui.system.SystemReport import GameFacts, Sections

FAKE_FACTS = GameFacts(window="1920x1080 on Monitor 1", ocrEngine="rapidocr", ocrLanguages="built into the model",
                       clientVersion="7.2.0", mods="off")


@pytest.fixture
def gameFacts():
    SystemReport.RegisterGameFacts(lambda strings: FAKE_FACTS)
    yield FAKE_FACTS
    SystemReport.RegisterGameFacts(None)


def _Rows(sections) -> dict:
    return {row.label: row for section in sections for row in section.rows}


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
