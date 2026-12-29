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


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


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
