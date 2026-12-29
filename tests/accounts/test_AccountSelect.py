import pytest
from FakeReply import FakeReply
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from automaton_gui.screens.accounts.AccountSelect import AccountButton, OpenAccountSelectGui

DATA = {"accounts": [
    {"slot": 0, "name": "Nirvash", "mail": "nir****@example.com", "server": "EU", "current": True,
     "lastUsed": "last used: 5d ago", "lastUsedAt": "Last used on Tuesday",
     "details": {"lines": [["Dailies", "6th Street"]], "image": "", "caption": ["Area Patrol", "Some stage"]}},
    {"slot": 4, "name": "Saba", "mail": "sab*@example.com", "server": "NA", "current": False,
     "lastUsed": "last used: 3d ago", "lastUsedAt": "Last used on Thursday", "details": None},
]}


def _Buttons(window) -> list[AccountButton]:
    return window.findChildren(AccountButton)


def test_OneButtonPerAccount(qapp):
    window = OpenAccountSelectGui(FakeReply(), DATA)
    assert [button.accessibleName() for button in _Buttons(window)] == ["Nirvash", "Saba"]
    window.close()


def test_ClickingAnAccountRepliesItsSlotOnce(qapp):
    reply = FakeReply()
    window = OpenAccountSelectGui(reply, DATA)
    _Buttons(window)[1].click()
    window.close()
    assert reply.replies == [("account_chosen", {"slot": 4})]


def test_TheLastUseHasATooltipStillPicksAndIsLeftOutWhileLoggedIn(qapp):
    reply = FakeReply()
    window = OpenAccountSelectGui(reply, DATA)
    labels = [label for label in window.findChildren(QLabel) if label.text().startswith("last used")]
    assert [(label.text(), label.toolTip()) for label in labels] == [("last used: 3d ago", "Last used on Thursday")]
    QTest.mouseClick(window.windowHandle(), Qt.MouseButton.LeftButton,
                     pos=labels[0].mapTo(window, labels[0].rect().center()))
    window.close()
    assert reply.replies == [("account_chosen", {"slot": 4})]


def test_ALockedAccountCannotBePickedByMouseNorKey(qapp):
    reply = FakeReply()
    locked = {**DATA["accounts"][0], "locked": True}
    window = OpenAccountSelectGui(reply, {"accounts": [locked, DATA["accounts"][1]]})
    window.activateWindow()
    qapp.processEvents()
    button = _Buttons(window)[0]
    QTest.mouseClick(window.windowHandle(), Qt.MouseButton.LeftButton, pos=button.mapTo(window, button.rect().center()))
    QTest.keyPress(window, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)
    QTest.keyPress(window, Qt.Key.Key_0, Qt.KeyboardModifier.AltModifier)
    QTest.qWait(200)
    assert reply.replies == []
    QTest.keyPress(window, Qt.Key.Key_4, Qt.KeyboardModifier.AltModifier)
    QTest.qWait(200)
    window.close()
    assert reply.replies == [("account_chosen", {"slot": 4})]


def test_ClosingWithoutAPickRepliesClosed(qapp):
    reply = FakeReply()
    OpenAccountSelectGui(reply, DATA).close()
    assert reply.replies == [("gui_closed", {"which": "accounts"})]


LONG_NAME = 'Bud of Treasures ("Murmuring Woods" Grove of Epiphany)'
DETAILS = {
    "nothing": None,
    "a line": {"lines": [["Server", "Europe (UTC+1)"]], "image": "", "caption": []},
    "three lines": {"lines": [["Server", "Europe (UTC+1)"], ["Katheryne", "Liyue"], ["Crafting bench", "Disabled"]]},
    "a stage": {"lines": [["Dailies", "6th Street"]], "image": "", "caption": ["Area Patrol", "Some stage"]},
    "only a long stage": {"lines": [], "image": "", "caption": ["Calyx (Golden)", LONG_NAME]},
    "a long stage": {"lines": [["Server", "Europe"]], "image": "", "caption": ["Calyx (Golden)", LONG_NAME]},
}


def _CardSizes(qapp, details: list, name: str) -> tuple[set, set]:
    accounts = [{"slot": slot, "name": name, "mail": "sab*@example.com", "server": "Asia", "current": slot == 0,
                 "details": entry} for slot, entry in enumerate(details)]
    window = OpenAccountSelectGui(FakeReply(), {"accounts": accounts})
    qapp.processEvents()
    widths = {button.width() for button in _Buttons(window)}
    heights = {button.height() for button in _Buttons(window)}
    window.close()
    return widths, heights


@pytest.mark.parametrize("name", ["Saba", "An account name far too long for the card it has to sit in"])
def test_EveryCardIsTheSameSizeWhateverItShows(qapp, name):
    widths, heights = _CardSizes(qapp, list(DETAILS.values()), name)
    # three columns share a width that may not divide evenly
    assert (max(widths) - min(widths)) <= 1
    assert len(heights) == 1
    for details in DETAILS.values():
        aloneWidths, aloneHeights = _CardSizes(qapp, [details], name)
        assert aloneWidths <= widths
        assert aloneHeights == heights


def test_AnAccountPastTheTenthNumberGetsAFreeKeyAndRepliesItsOwnSlot(qapp):
    reply = FakeReply()
    later = {**DATA["accounts"][1], "slot": 12}
    window = OpenAccountSelectGui(reply, {"accounts": [DATA["accounts"][1], later]})
    window.activateWindow()
    qapp.processEvents()
    QTest.keyPress(window, Qt.Key.Key_Alt, Qt.KeyboardModifier.AltModifier)
    keys = [button.accessKey for button in _Buttons(window)]
    assert keys[0] == "4"
    assert (len(keys[1]) == 1) and (keys[1] != "4")
    _Buttons(window)[1].click()
    window.close()
    assert reply.replies == [("account_chosen", {"slot": 12})]
