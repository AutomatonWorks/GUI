import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QScrollArea

from automaton_gui.framework.input.HotkeyField import HotkeyEdit
from automaton_gui.preview import Fakes
from automaton_gui.screens.launch.Macro import MacroItem, MacroMenu, MacroSection
from automaton_gui.screens.settings.schema.IniFile import IniApply

ALT = Qt.KeyboardModifier.AltModifier
# controls of one row are centred on it, so their tops differ a little
ROW_PX = 20


@pytest.fixture
def accountWindow(qapp):
    return _Shown(qapp, Fakes.BuildAccountManagerPreview())


def _Shown(qapp, window):
    window.show()
    window.activateWindow()
    qapp.processEvents()
    return window


def _Stops(window) -> list:
    """The widgets Tab goes through, once round."""
    stops = []
    for _ in range(80):
        QTest.keyClick(QApplication.focusWidget() or window, Qt.Key.Key_Tab)
        now = QApplication.focusWidget()
        if now in stops:
            return stops[stops.index(now):]
        stops.append(now)
    raise AssertionError("Tab never came back round")


def _FromTheTop(window, stops) -> list:
    corners = {stop: stop.mapTo(window, QPoint(0, 0)) for stop in stops}
    top = min(corner.y() for corner in corners.values())
    firstRow = [stop for stop in stops if corners[stop].y() < (top + ROW_PX)]
    first = min(firstRow, key=lambda stop: corners[stop].x())
    start = stops.index(first)
    return stops[start:] + stops[:start]


def test_TheAccountFormComesBeforeSaveAndCancel(accountWindow):
    stops = _FromTheTop(accountWindow, _Stops(accountWindow))
    assert stops[-2:] == [accountWindow._saveBtn, accountWindow._cancelBtn]
    assert len(stops) > 8


def test_TheOrderSurvivesAnotherAccount(qapp, accountWindow):
    before = len(_Stops(accountWindow))
    accountWindow._ShowAccount(accountWindow._section)
    qapp.processEvents()
    stops = _FromTheTop(accountWindow, _Stops(accountWindow))
    assert stops[-2:] == [accountWindow._saveBtn, accountWindow._cancelBtn]
    assert len(stops) == before


@pytest.mark.parametrize("build", [Fakes.BuildAccountManagerPreview, Fakes.BuildGeneralPreview])
def test_TabNeverStopsOnTheScrollArea(qapp, build):
    window = _Shown(qapp, build())
    assert not [stop for stop in _Stops(window) if isinstance(stop, QScrollArea)]


def test_ARebuiltMacroSectionKeepsItsPlace(qapp):
    second = MacroSection("Two", 2, [MacroItem("c", "Forge")])
    window = _Shown(qapp, MacroMenu([MacroSection("One", 2, [MacroItem("a", "Mail")]), second]))
    window.SetSections([MacroSection("One", 2, [MacroItem("a", "Mail"), MacroItem("b", "Pass")]), second])
    qapp.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    qapp.processEvents()
    texts = [stop.text() for stop in _FromTheTop(window, _Stops(window))]
    assert texts == ["HELP", "Mail", "Pass", "Forge"]


def test_AltShowsKeysInAccountSettings(accountWindow):
    QTest.keyPress(accountWindow, Qt.Key.Key_Alt, ALT)
    buttons = [accountWindow._saveBtn, accountWindow._cancelBtn, accountWindow._addBtn, accountWindow._removeBtn]
    keys = [button.shortcut().toString() for button in buttons]
    fields = [label for label in accountWindow.findChildren(QLabel) if label.buddy() and label.isVisible()]
    assert all(keys)
    assert len(set(keys)) == len(keys)
    assert fields
    assert all("&" in label.text() for label in fields)


def test_AFieldCapturingAHotkeyKeepsAltForItself(qapp):
    window = _Shown(qapp, Fakes.BuildKeybindsPreview())
    save = next(button for button in window.findChildren(QPushButton) if button.text() == "Save")
    field = next(edit for edit in window.findChildren(HotkeyEdit) if edit.isVisible())
    field.setFocus(Qt.FocusReason.TabFocusReason)
    QTest.keyPress(field, Qt.Key.Key_Alt, ALT)
    assert save.shortcut().isEmpty()
    QTest.keyRelease(field, Qt.Key.Key_Alt)
    window.setFocus()
    QTest.keyPress(window, Qt.Key.Key_Alt, ALT)
    assert not save.shortcut().isEmpty()


def test_TheWizardStepComesBeforeItsButtons(qapp, tmp_path, monkeypatch):
    from automaton_gui.screens.wizard.SetupWizard import OpenSetupWizard

    accounts = tmp_path / "accounts.ini"
    conf = tmp_path / "z.conf"
    IniApply(conf, {("General", "theme"): "Win11Light"})
    IniApply(accounts, {("Account0", "mail"): "a"})
    config = Fakes.FakeConfig(confFile=str(conf), accountsFile=str(accounts))
    window = _Shown(qapp, OpenSetupWizard(lambda *_: None, {"accounts_file": str(accounts)}, config))
    monkeypatch.setattr(window, "_ConfirmQuit", lambda: True)
    window._Show(3)
    qapp.processEvents()
    footer = [button for button in (window._backBtn, window._nextBtn) if button.isEnabled()]
    stops = _FromTheTop(window, _Stops(window))
    assert len(stops) > 4
    assert stops[-len(footer):] == footer
    window.close()
