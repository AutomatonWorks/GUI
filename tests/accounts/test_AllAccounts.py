import pytest

from automaton_gui.screens.accounts.AllAccounts import OpenAllAccountsGui
from automaton_gui.screens.Report import ITEMS_MAX_HEIGHT, ReportGUI


def _Account(slot, name, *, problem="", last=False, endScreen=0):
    return {"slot": slot, "name": name, "stage": "" if problem else "Some stage", "problem": problem, "last": last,
            "end_screen": endScreen}


def _Data(*accounts):
    return {"accounts": list(accounts), "end_screens": [[1, "Events"], [0, "Bag"]], "strings": {}}


@pytest.fixture
def opened(qapp):
    replies = []

    def Open(*accounts):
        return OpenAllAccountsGui(lambda kind, data: replies.append((kind, data)), _Data(*accounts)), replies

    return Open


def test_EveryAccountIsTickedAndTheActiveOneIsLast(opened):
    window, replies = opened(_Account(0, "Main", last=True, endScreen=1), _Account(1, "Alt"), _Account(4, "Side"))
    window._start.click()
    assert replies == [("all_accounts_chosen", {"slots": [1, 4, 0], "end_screen": 1})]
    assert not window.isVisible()


def test_AnUntickedAccountIsLeftOutAndCannotBeLast(opened):
    window, replies = opened(_Account(0, "Main", last=True), _Account(1, "Alt"), _Account(4, "Side"))
    window._checks[0].setChecked(False)
    assert not window._radios[0].isEnabled()
    window._start.click()
    assert replies == [("all_accounts_chosen", {"slots": [1, 4], "end_screen": 0})]


def test_AnotherLastAccountBringsItsOwnEndScreen(opened):
    window, replies = opened(_Account(0, "Main", last=True, endScreen=0), _Account(1, "Alt", endScreen=1))
    window._radios[1].click()
    assert window._endScreen.currentData() == 1
    window._endScreen.setCurrentIndex(window._endScreen.findData(0))
    window._start.click()
    assert replies == [("all_accounts_chosen", {"slots": [0, 1], "end_screen": 0})]


def test_AnAccountWithAProblemCannotBePlayed(opened):
    window, replies = opened(_Account(0, "Main", problem="No stage", last=True), _Account(1, "Alt"))
    assert not window._checks[0].isEnabled()
    window._start.click()
    assert replies == [("all_accounts_chosen", {"slots": [1], "end_screen": 0})]


def test_NothingToPlayCannotStart(opened):
    window, replies = opened(_Account(0, "Main", last=True))
    window._checks[0].setChecked(False)
    assert not window._start.isEnabled()
    window.OnEnter()
    window.close()
    assert replies == [("gui_closed", {"which": "all_accounts"})]


def test_ALongReportOverSeveralAccountsScrolls(qapp):
    items = []
    for number in range(10):
        items.append({"status": "account", "name": f"Account {number}", "detail": ""})
        items.extend({"status": "done", "name": f"Task {task}", "detail": ""} for task in range(10))
    window = ReportGUI({"items": items})
    assert window.sizeHint().height() < (ITEMS_MAX_HEIGHT + 250)
