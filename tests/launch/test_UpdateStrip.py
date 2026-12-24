import pytest
from PySide6.QtWidgets import QLabel

from automaton_gui.screens import UpdateNotice
from automaton_gui.screens.About import WithVersionFooter
from automaton_gui.screens.UpdateNotice import UpdateStrip

STATUS = {"text": "Version 9 is out", "notes": "What's new", "notes_url": "https://example.com", "button": "Update",
          "enabled": True}


@pytest.fixture
def withUpdate():
    UpdateNotice.SetStatus(STATUS, lambda message: None)
    yield
    UpdateNotice.SetStatus(None, lambda message: None)


# The shared stray window check of preview/Testing.py also covers this one: the strip shows itself while it is built
def test_AWindowBuiltWithAnUpdateWaitingShowsTheStrip(qapp, withUpdate):
    window = WithVersionFooter(QLabel("menu"))
    window.show()
    assert window.findChild(UpdateStrip).isVisible()


def test_TheStripStaysHiddenWithoutAnUpdate(qapp):
    window = WithVersionFooter(QLabel("menu"))
    window.show()
    assert not window.findChild(UpdateStrip).isVisible()
