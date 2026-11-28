import pytest

from automaton_gui.App import BuildApp
from automaton_gui.theme import Palettes
from automaton_gui.theme.Palettes import Palette, Darken, HexOf, Mix
from automaton_gui.theme.Theme import ThemeEngine

_ROLES = [
    "bg", "surface", "surface2", "hover", "border",
    "sep", "text", "subtle", "accent", "accentHi", "primaryFg",
]


@pytest.mark.parametrize("pid", Palettes.AllIds())
def test_EveryPaletteResolvesAndIsComplete(pid):
    pal = Palettes.Get(pid)
    assert isinstance(pal, Palette)
    assert pal.name == pid
    for role in _ROLES:
        value = getattr(pal, role)
        assert 0 <= value <= 0xFFFFFF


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


@pytest.mark.parametrize("pid", Palettes.AllIds())
def test_StylesheetBuildsAndReferencesPalette(pid):
    engine = ThemeEngine(pid)
    qss = engine.Stylesheet()
    assert "QPushButton" in qss
    assert HexOf(Palettes.Get(pid).accent) in qss
    assert HexOf(Palettes.Get(pid).bg) in qss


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
