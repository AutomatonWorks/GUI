import re

import pytest

from automaton_gui.App import BuildApp
from automaton_gui.theme import Palettes
from automaton_gui.theme.Palettes import Darken, HexOf, Mix
from automaton_gui.theme.Theme import ThemeEngine


def test_PalettesAreDistinct():
    palettes = [Palettes.Get(pid) for pid in Palettes.AllIds()]
    assert len({(pal.bg, pal.accent) for pal in palettes}) == len(palettes)
    for pal in palettes:
        assert pal.text != pal.bg
        assert pal.accent != pal.bg


def test_HasIsCaseInsensitive():
    assert Palettes.Has("win11dark")
    assert Palettes.Has("WIN11DARK")
    assert not Palettes.Has("nope")


def test_HexMixDarken():
    assert HexOf(0x005FB7) == "#005FB7"
    assert Mix(0x000000, 0xFFFFFF, 0.5) == 0x808080
    assert Mix(0x000000, 0xFFFFFF, 0.0) == 0x000000
    assert Mix(0x000000, 0xFFFFFF, 1.0) == 0xFFFFFF
    assert Darken(0xFFFFFF, 1.0) == 0xFFFFFF
    assert Darken(0xFFFFFF, 0.0) == 0x000000


def _RuleBody(qss, selector):
    match = re.search(r"(?m)^\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", qss)
    assert match is not None, selector
    return match.group(1)


@pytest.mark.parametrize("pid", ["ModernLight", "Win11Dark"])
def test_StylesheetBuildsAndReferencesPalette(pid):
    pal = Palettes.Get(pid)
    qss = ThemeEngine(pid).Stylesheet()
    widget = _RuleBody(qss, "QWidget")
    assert f"background-color: {HexOf(pal.bg)};" in widget
    assert f"color: {HexOf(pal.text)};" in widget
    button = _RuleBody(qss, "QPushButton")
    assert f"background-color: {HexOf(pal.surface2)};" in button
    assert f"border: 1px solid {HexOf(pal.border)};" in button
    primary = _RuleBody(qss, 'QPushButton[primary="true"]')
    assert f"background-color: {HexOf(pal.accent)};" in primary
    assert f"color: {HexOf(pal.primaryFg)};" in primary
    primaryHover = _RuleBody(qss, 'QPushButton[primary="true"]:hover')
    assert f"background-color: {HexOf(pal.accentHi)};" in primaryHover


def test_SetModeSwapsAppStylesheetLive():
    app = BuildApp()
    engine = ThemeEngine(Palettes.DEFAULT)
    engine.Apply(app)
    first = app.styleSheet()
    engine.SetMode("ModernDark")
    second = app.styleSheet()
    assert engine.mode == "ModernDark"
    assert engine.isDark is True
    assert first != second
    assert HexOf(Palettes.ModernDark.accent) in second


def test_SetModeKeepsTheCanonicalIdWhateverTheCase():
    BuildApp()
    engine = ThemeEngine(Palettes.DEFAULT)
    engine.SetMode("win11dark")
    assert engine.mode == "Win11Dark"


def test_SetModeRejectsUnknown():
    engine = ThemeEngine()
    with pytest.raises(KeyError):
        engine.SetMode("DoesNotExist")
