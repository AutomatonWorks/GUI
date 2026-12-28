"""A lock's numbers in its submenu: account settings, and a change makes a held lock check again."""

import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from PySide6.QtWidgets import QMenu

from automaton_gui.screens.data import LockLimits as LockLimitsModule
from automaton_gui.screens.data.LockMenu import PopulateLocksMenu
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead

LIMITS = {"Coupons": [{"key": "Start", "default": 900, "max": 1000, "not_below": "Keep"},
                      {"key": "Keep", "default": 700, "max": 1000, "not_above": "Start"}]}


@pytest.fixture
def menu(qapp, tmp_path, monkeypatch):
    """The Locks menu of account 1. Click(text, answer) returns the range that was offered."""
    conf, accounts, locks = tmp_path / "g.conf", tmp_path / "Accounts.ini", tmp_path / "Locks.json"
    IniApply(conf, {("General", "activeAccount"): "1"})
    IniApply(accounts, {("Account1", "mail"): "a@b.c"})
    state = SimpleNamespace(sent=[], accounts=accounts)
    data = SimpleNamespace(confFile=str(conf), accountsFile=str(accounts), locksFile=str(locks), lockLimits=LIMITS,
                           locks=[{"id": "Coupons", "reset": "weekly"}, {"id": "Dailies", "reset": "daily"}])

    def Hold():
        until = (datetime.now() + timedelta(days=2)).strftime("%Y%m%d%H%M%S")
        locks.write_text(json.dumps({"version": 2, "accounts": {"1": {"Coupons": {"unlocks_at": until}}}}), encoding="utf-8")

    def Items(lock):
        state.menu = QMenu()
        PopulateLocksMenu(state.menu, data, {}, lambda *args: state.sent.append(args))
        state.submenus = state.menu.findChildren(QMenu)
        return next(sub for sub in state.submenus if sub.title().startswith(lock)).actions()

    def Click(text, answer):
        offered = []
        monkeypatch.setattr(LockLimitsModule.QInputDialog, "getInt",
                            lambda parent, title, label, value, low, high: offered.append((value, low, high)) or answer)
        next(action for action in Items("Coupons") if action.text() == text).trigger()
        return offered[0]

    state.Hold, state.Items, state.Click = Hold, Items, Click
    return state


def _Texts(actions):
    return [action.text() for action in actions if action.text().endswith("...")]


def test_OnlyTheLockWithLimitsShowsThem(menu):
    assert _Texts(menu.Items("Coupons")) == ["Start: 900...", "Keep: 700..."]
    assert _Texts(menu.Items("Dailies")) == []


def test_AChangeIsSavedToTheActiveAccount(menu):
    assert menu.Click("Start: 900...", (800, True)) == (900, 700, 1000)
    assert IniRead(menu.accounts, "Account1", "Start", "") == "800"
    # neither can pass the other
    assert menu.Click("Keep: 700...", (0, True)) == (700, 0, 800)
    assert _Texts(menu.Items("Coupons")) == ["Start: 800...", "Keep: 0..."]
    assert menu.sent == []


def test_AChangeReleasesAHeldLock(menu):
    menu.Hold()
    menu.Click("Keep: 700...", (500, True))
    assert menu.sent == [("release", "Coupons")]


@pytest.mark.parametrize("answer", [(500, False), (700, True)])
def test_CancelAndTheSameNumberChangeNothing(menu, answer):
    menu.Hold()
    menu.Click("Keep: 700...", answer)
    assert IniRead(menu.accounts, "Account1", "Keep", "") == ""
    assert menu.sent == []


@pytest.mark.parametrize("saved", ["abc", "1001", "-5"])
def test_AnInvalidNumberShowsTheDefault(menu, saved):
    IniApply(menu.accounts, {("Account1", "Keep"): saved})
    assert _Texts(menu.Items("Coupons"))[1] == "Keep: 700..."
