import pytest
from FakeReply import FakeReply
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from automaton_gui.screens.Options import OpenOptionsGui
from automaton_gui.screens.settings.schema.SettingsSchema import ChoiceSetting

PLACE = ChoiceSetting("Place", "Place", [[0, "Here"], [3, "There"]], default=0)
SCREEN = ChoiceSetting("Screen", "Screen", [[0, "Bag"], [1, "Map"]], default=0, fixedWhen=("Place", 3, "Fixed"))
ONLY_THERE = ChoiceSetting("Only", "Only", [[0, "Bag"], [2, "Arena"], [1, "Map"]], default=1, choiceWhen=(2, "Place", 3))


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


def test_AnOptionIsOfferedOnlyWhereItExists(qapp):
    reply = FakeReply()
    window = OpenOptionsGui(reply, {"title": "T", "settings": [PLACE, ONLY_THERE], "values": {"Place": 3, "Only": 2}})
    place, only = window._combos["Place"], window._combos["Only"]
    assert (only.currentData() == 2) and (not only.view().isRowHidden(1))
    place.setCurrentIndex(0)
    assert (only.currentData() == 1) and only.view().isRowHidden(1)
    QTest.keyClick(only, Qt.Key.Key_Up)
    assert only.currentData() == 0
    place.setCurrentIndex(1)
    assert not only.view().isRowHidden(1)
    window.close()


def test_ClosingIsACancel(opened):
    window, replies = opened
    window.close()
    assert replies == [("options_result", {"ok": 0, "values": {}})]
