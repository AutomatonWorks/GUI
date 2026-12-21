"""The system facts Help > About lists and the log prints after its screen report, grouped in sections.

The GUI knows Windows, Python and the monitors; the game side (commons) registers what only it knows:
the game window, the OCR engine, the installed client and the mods."""

from __future__ import annotations

import platform
from collections.abc import Callable
from dataclasses import dataclass

import PySide6
from PySide6.QtCore import qVersion

from automaton_gui.runtime.I18n import T
from automaton_gui.system.MonitorFacts import Monitor, Monitors
from automaton_gui.system.WindowsFacts import (
    DisplayLanguage,
    KeyboardLayout,
    NightLightOn,
    RunsAsAdmin,
    RunsFrozen,
    WindowsVersion,
)


@dataclass(frozen=True)
class Row:
    label: str
    value: str
    # What the log prints instead, because the screen report above it already has part of it; "" leaves the row out.
    log: str | None = None


@dataclass(frozen=True)
class Section:
    title: str
    rows: list[Row]


@dataclass(frozen=True)
class GameFacts:
    window: str
    ocrEngine: str
    ocrLanguages: str
    clientVersion: str
    mods: str


# @host: commons registers the game side's facts; the GUI alone (its tests, the fake game) has none.
_gameFacts: Callable[[dict | None], GameFacts] | None = None


def RegisterGameFacts(provider: Callable[[dict | None], GameFacts] | None) -> None:
    global _gameFacts
    _gameFacts = provider


def OnOff(strings: dict | None, state: bool | None) -> str:
    if state is None:
        return T(strings, "about.unknown", "unknown")
    return T(strings, "about.on", "on") if state else T(strings, "about.off", "off")


def _RunAs(strings: dict | None) -> str:
    admin = T(strings, "about.admin", "Admin") if RunsAsAdmin() else T(strings, "about.not_admin", "Not admin")
    build = T(strings, "about.exe_build", "exe build") if RunsFrozen() else T(strings, "about.from_source", "from source")
    return f"{admin}, {build}"


def _SystemSection(strings: dict | None) -> Section:
    return Section(T(strings, "about.system", "System"), [
        Row(T(strings, "about.windows", "Windows"), WindowsVersion()),
        Row("Python", platform.python_version()),
        Row("PySide6 / Qt", f"{PySide6.__version__} / {qVersion()}"),
        Row(T(strings, "about.run_as", "Run as"), _RunAs(strings)),
    ])


def _MonitorRow(strings: dict | None, monitor: Monitor) -> Row:
    scale = "?" if (monitor.scalePercent is None) else str(monitor.scalePercent)
    state = f"{scale}%, HDR {OnOff(strings, monitor.hdr)}"
    label = T(strings, "about.monitor", "Monitor {number}", number=monitor.number)
    return Row(label, f"{monitor.width}x{monitor.height} @ {state}", log=state)


def _DisplaySection(strings: dict | None, game: GameFacts | None) -> Section:
    rows = [_MonitorRow(strings, monitor) for monitor in Monitors()]
    rows.append(Row(T(strings, "about.night_light", "Night light"), OnOff(strings, NightLightOn())))
    if game is not None:
        rows.append(Row(T(strings, "about.game_window", "Game window"), game.window, log=""))
    return Section(T(strings, "about.display", "Display"), rows)


def _LanguageSection(strings: dict | None, game: GameFacts | None) -> Section:
    rows = [Row(T(strings, "about.display_language", "Display language"), DisplayLanguage())]
    if game is not None:
        rows.append(Row(T(strings, "about.ocr_engine", "OCR engine"), game.ocrEngine))
        rows.append(Row(T(strings, "about.ocr_languages", "OCR languages"), game.ocrLanguages))
    rows.append(Row(T(strings, "about.keyboard_layout", "Keyboard layout"), KeyboardLayout()))
    return Section(T(strings, "about.language_and_ocr", "Language and OCR"), rows)


def _GameSection(strings: dict | None, game: GameFacts) -> Section:
    return Section(T(strings, "about.game", "Game"), [
        Row(T(strings, "about.client_version", "Client version"), game.clientVersion),
        Row(T(strings, "about.xxmi_mods", "XXMI mods"), game.mods),
    ])


def Sections(strings: dict | None = None) -> list[Section]:
    """Every section, read now: a monitor plugged in or the game started since shows up on the next call."""
    game = None if (_gameFacts is None) else _gameFacts(strings)
    sections = [_SystemSection(strings), _DisplaySection(strings, game), _LanguageSection(strings, game)]
    if game is not None:
        sections.append(_GameSection(strings, game))
    return sections


def SectionsText(sections: list[Section]) -> str:
    """The sections as plain text: a title line, then "  label: value" rows."""
    lines = []
    for section in sections:
        lines.append(section.title)
        lines.extend(f"  {row.label}: {row.value}" for row in section.rows)
    return "\n".join(lines)
