"""Account settings from the account switcher: its menu bar opens the active account, a right click the one clicked."""

import pytest
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QMenu

from automaton_gui.screens.accounts.AccountManager import AccountManagerGUI
from automaton_gui.screens.accounts.AccountSelect import AccountButton, OpenAccountSelectGui
from automaton_gui.screens.settings import ConfigMenu
from automaton_gui.screens.settings.ConfigMenu import ConfigMenuData
from automaton_gui.screens.settings.schema.IniFile import IniApply

ACCOUNTS = {"accounts": [{"slot": 0, "name": "Main", "current": False}, {"slot": 4, "name": "Alt", "current": True}]}


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr(ConfigMenu, "_openEditors", {})
    accounts, conf = tmp_path / "Accounts.ini", tmp_path / "game.conf"
    IniApply(accounts, {("Account0", "mail"): "a@example.com", ("Account4", "mail"): "b@example.com"})
    IniApply(conf, {("General", "activeAccount"): "4"})
    return ConfigMenuData(confFile=str(conf), savFile="", accountsFile=str(accounts))


@pytest.fixture
def switcher(qapp, config):
    messages = []
    window = OpenAccountSelectGui(lambda *_: None, ACCOUNTS, messages.append, config)
    window.messages = messages
    yield window
    for editor in _Editors(window):
        editor._ConfirmDiscard = lambda: True
        editor.close()
    window.close()


def _Editors(window) -> list[AccountManagerGUI]:
    return [editor for editor in window.findChildren(AccountManagerGUI) if editor.isVisible()]


def _RightClick(window, index: int) -> None:
    window.findChildren(AccountButton)[index].customContextMenuRequested.emit(QPoint(5, 5))
    menu = QApplication.activePopupWidget()
    assert isinstance(menu, QMenu)
    [action] = menu.actions()
    assert action.text() == "Account settings"
    menu.close()
    action.trigger()


def test_TheMenuBarOpensTheActiveAccountInOneClick(switcher):
    [action] = switcher.menuBar().actions()
    assert (action.text(), action.menu()) == ("&Account settings", None)
    action.trigger()
    assert [editor._section for editor in _Editors(switcher)] == ["Account4"]


def test_ARightClickOpensThatAccountAndMovesAnOpenWindowToIt(switcher):
    _RightClick(switcher, 0)
    assert [editor._section for editor in _Editors(switcher)] == ["Account0"]
    _RightClick(switcher, 1)
    assert [editor._section for editor in _Editors(switcher)] == ["Account4"]


def test_UnsavedEditsAreAskedAboutBeforeMovingToAnotherAccount(switcher, monkeypatch):
    asked = []
    monkeypatch.setattr(AccountManagerGUI, "_SettlePendingEdits", lambda self: asked.append(self._section) is not None)
    _RightClick(switcher, 0)
    _RightClick(switcher, 1)
    assert asked == ["Account0"]
    assert [editor._section for editor in _Editors(switcher)] == ["Account0"]


def test_OneOpenedFromAnotherWindowIsReplaced(qapp, switcher, config):
    other = OpenAccountSelectGui(lambda *_: None, ACCOUNTS, None, config)
    _RightClick(other, 0)
    _RightClick(switcher, 1)
    assert _Editors(other) == []
    assert [editor._section for editor in _Editors(switcher)] == ["Account4"]
    other.close()


def test_ASaveAsksForTheAccountsAgainAndTheyReplaceTheCards(switcher):
    _RightClick(switcher, 0)
    _Editors(switcher)[0].Save()
    assert [message.type for message in switcher.messages] == ["macro_accounts"]
    switcher.Reload({"accounts": [{"slot": 0, "name": "Renamed"}]})
    cards = switcher.centralWidget().findChildren(AccountButton)
    assert [card.accessibleName() for card in cards] == ["Renamed"]


def test_WithoutSettingsDataThereIsNoMenu(qapp):
    window = OpenAccountSelectGui(lambda *_: None, ACCOUNTS)
    assert window.menuWidget() is None
    window.close()
