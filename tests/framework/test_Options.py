import pytest
from FakeReply import FakeReply

from automaton_gui.screens.Options import OpenOptionsGui
from automaton_gui.screens.settings.schema.SettingsSchema import ChoiceSetting

PLACE = ChoiceSetting("Place", "Place", [[0, "Here"], [3, "There"]], default=0)
SCREEN = ChoiceSetting("Screen", "Screen", [[0, "Bag"], [1, "Map"]], default=0, fixedWhen=("Place", 3, "Fixed"))


@pytest.fixture
def opened(qapp):
    reply = FakeReply()
    window = OpenOptionsGui(reply, {"title": "T", "settings": [PLACE, SCREEN], "values": {"Place": 0, "Screen": 1}})
    yield window, reply.replies
    window.close()


def test_EnterReportsWhatIsPicked(opened):
    window, replies = opened
    window._combos["Place"].setCurrentIndex(1)
    assert window._combos["Screen"].ShownText() == "Fixed"
    window.OnEnter()
    window.close()
    assert replies == [("options_result", {"ok": 1, "values": {"Place": 3, "Screen": 1}})]


def test_ClosingIsACancel(opened):
    window, replies = opened
    window.close()
    assert replies == [("options_result", {"ok": 0, "values": {}})]
