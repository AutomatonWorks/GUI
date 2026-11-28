from automaton_gui.App import BuildApp


def test_AppBuildsHeadlessWithIcon():
    app = BuildApp()
    assert not app.windowIcon().isNull()

