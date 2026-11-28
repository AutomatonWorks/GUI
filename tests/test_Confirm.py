import pytest

from automaton_gui.screens.Confirm import ConfirmGUI, OpenChoiceGui, OpenConfirmGui


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _Window(onResult=None):
    return ConfirmGUI("Confirmation", "Proceed?\n\nType\tArea Patrol", onResult=onResult)


@pytest.mark.parametrize("confirm", [lambda window: window._Accept(), lambda window: window.OnEnter()], ids=["ok", "enter"])
def test_OkAndEnterReportTrue(qapp, confirm):
    results = []
    confirm(_Window(onResult=results.append))
    assert results == [True]


def test_CancelReportsFalse(qapp):
    results = []
    _Window(onResult=results.append)._Reject()
    assert results == [False]


def test_DismissReportsFalse(qapp):
    results = []
    window = _Window(onResult=results.append)
    window.close()
    assert results == [False]


def test_AcceptThenCloseDoesNotDoubleReport(qapp):
    results = []
    window = _Window(onResult=results.append)
    window._Accept()
    window.close()
    assert results == [True]


_BUTTONS = [
    {"id": "retry", "label": "Retry", "primary": 1},
    {"id": "menu", "label": "Back to menu", "primary": 0},
    {"id": "exit", "label": "Exit", "primary": 0},
]


def test_ChoiceReportsTheClickedButton(qapp):
    reply = FakeReply()
    window = OpenChoiceGui(reply, "T", "M", _BUTTONS, "exit")
    window.Choose("menu")
    window.close()
    assert reply.replies == [("choice_result", {"choice": "menu"})]


def test_ChoiceDismissReportsTheDismissId(qapp):
    reply = FakeReply()
    window = OpenChoiceGui(reply, "T", "M", _BUTTONS, "exit")
    window.close()
    assert reply.replies == [("choice_result", {"choice": "exit"})]


def test_ChoiceEnterPicksThePrimaryButton(qapp):
    reply = FakeReply()
    window = OpenChoiceGui(reply, "T", "M", _BUTTONS, "exit")
    window.OnEnter()
    assert reply.replies == [("choice_result", {"choice": "retry"})]


def test_OpenConfirmGuiReplies(qapp):
    reply = FakeReply()
    window = OpenConfirmGui(reply, title="T", message="M")
    window._Accept()
    assert reply.replies == [("confirm_result", {"ok": 1})]


def test_ClosingACountdownConfirmStopsTheCountdown(qapp):
    answers = []
    window = ConfirmGUI("Shutdown", "Shutting down", onResult=answers.append, countdownSeconds=60)
    window.close()
    assert answers == [False]
    assert not window._countdownTimer.isActive()
