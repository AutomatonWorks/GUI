from automaton_gui.screens.battery.Refill import OpenRefillGui, RefillGUI


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _Data(onHand=236, target=960, owned=(79, 323)):
    return {
        "title": "Battery refill",
        "energyLabel": "Battery",
        "onHand": onHand,
        "target": target,
        "items": [
            {"key": "bbc", "label": "Backup Battery Charge", "unit": 1, "owned": owned[0]},
            {"key": "eb", "label": "Ether Battery", "unit": 60, "owned": owned[1]},
        ],
    }


def _Counts(window: RefillGUI):
    return [spin.value() for spin in window._spins]


def test_OpensWithTheGamesOwnSplit(qapp):
    assert _Counts(RefillGUI(_Data(), lambda result: None)) == [79, 11]


def test_EditingOneFieldNeverMovesAnother(qapp):
    window = RefillGUI(_Data(), lambda result: None)
    window._spins[1].setValue(9)
    window._spins[0].setValue(50)
    window._onHand.setValue(300)
    window._targetSpin.setValue(400)
    assert _Counts(window) == [50, 9]
    assert window._onHand.value() == 300


def test_TheSummaryFollowsTheFields(qapp):
    window = RefillGUI(_Data(), lambda result: None)
    window._spins[1].setValue(9)
    assert "Short by 105" in window._verdict.text()
    assert window._leftAfter[1].text() == "Left after: 314"
    window._targetSpin.setValue(400)
    assert "455" in window._verdict.text()


def test_OkRepliesTheBudget(qapp):
    reply = FakeReply()
    window = OpenRefillGui(reply, _Data())
    window._spins[0].setValue(64)
    window.OnEnter()
    assert reply.replies == [("refill_result", {"ok": 1, "onHand": 236, "target": 960, "amounts": {"bbc": 64, "eb": 11}})]


def test_StartWaitsUntilTheTargetIsReached(qapp):
    reply = FakeReply()
    window = OpenRefillGui(reply, _Data())
    window._spins[1].setValue(5)
    assert not window._okButton.isEnabled()
    window.OnEnter()
    assert reply.replies == []


def test_CloseRepliesCancel(qapp):
    reply = FakeReply()
    OpenRefillGui(reply, _Data()).close()
    assert reply.replies == [("refill_result", {"ok": 0})]


def test_AnUnreadStockSaysSoAndStartsAtZero(qapp):
    window = RefillGUI(_Data(onHand=55, target=960, owned=(None, 321)), lambda result: None)
    assert _Counts(window) == [0, 16]
    assert "read" in window._leftAfter[0].text()


def test_AnUnreadBatteryWaitsForTheUser(qapp):
    reply = FakeReply()
    window = OpenRefillGui(reply, _Data(onHand=None, owned=(None, None)))
    window.OnEnter()
    assert reply.replies == []
    window._onHand.setValue(80)
    window._targetSpin.setValue(80)
    window.OnEnter()
    assert reply.replies == [("refill_result", {"ok": 1, "onHand": 80, "target": 80, "amounts": {"bbc": 0, "eb": 0}})]
