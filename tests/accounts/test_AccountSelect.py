from automaton_gui.screens.accounts.AccountSelect import AccountButton, OpenAccountSelectGui

DATA = {"accounts": [
    {"slot": 0, "name": "Nirvash", "mail": "nir****@example.com", "key": "Num 0", "current": True,
     "details": {"lines": [["Dailies", "6th Street"]], "image": "", "caption": ["Area Patrol", "Some stage"]}},
    {"slot": 4, "name": "Saba", "mail": "sab*@example.com", "key": "Num 4", "current": False, "details": None},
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


def test_ClosingWithoutAPickRepliesClosed(qapp):
    reply = FakeReply()
    OpenAccountSelectGui(reply, DATA).close()
    assert reply.replies == [("gui_closed", {"which": "accounts"})]
