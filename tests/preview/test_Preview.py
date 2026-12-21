import preview
from automaton_gui.framework.layout.Window import GuiApp
from automaton_gui.theme import Palettes


def test_BuildReturnsAGuiapp(qapp):
    assert "demo" in preview.Names()
    assert preview.Has("demo")
    window = preview.Build("demo")
    assert isinstance(window, GuiApp)


def test_BuildUnknownScreenRaises(qapp):
    try:
        preview.Build("nope")
    except KeyError as exc:
        assert "nope" in str(exc)
    else:
        raise AssertionError("expected KeyError for unknown screen")


def test_ShotWritesPngForEachMode(qapp, tmp_path):
    modes = Palettes.AllIds()
    saved = preview.Shot("demo", tmp_path, modes)
    assert len(saved) == len(modes)
    for path in saved:
        assert path.exists()
        assert path.stat().st_size > 0
