import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCheckBox, QHBoxLayout, QPushButton, QWidget

from automaton_gui.framework.input.KeyFocus import HasKeyFocus
from automaton_gui.framework.NotchButton import FooterButton
from automaton_gui.preview.Fakes import FAKE_DEFAULTS, FAKE_STAGES, FAKE_TYPES
from automaton_gui.screens.Confirm import ChoiceGUI, ConfirmGUI
from automaton_gui.screens.stages.StageSelect import StageSelectGUI
from automaton_gui.theme.Theme import theme

TAB = Qt.FocusReason.TabFocusReason


def _Shown(qapp, window):
    window.show()
    window.activateWindow()
    qapp.processEvents()
    return window


def _Button(window, text):
    return next(button for button in window.findChildren(QPushButton) if button.text() == text)


def _Plain(text=""):
    return QPushButton(text)


def _Primary(text=""):
    button = QPushButton(text)
    button.setProperty("primary", True)
    return button


def _Icon(text=""):
    button = QPushButton(text)
    button.setProperty("role", "iconButton")
    button.setFixedSize(24, 24)
    return button


def _FooterPrimary(text=""):
    return FooterButton(text, primary=True)


@pytest.mark.parametrize("make", [_Plain, _Primary, _Icon, QCheckBox, FooterButton, _FooterPrimary])
def test_TheKeyboardOutlinesTheControlAndTheMouseDoesNot(qapp, make):
    theme.Apply(qapp)
    window = QWidget()
    row = QHBoxLayout(window)
    control = make("Text")
    other = QPushButton("Other")
    row.addWidget(other)
    row.addWidget(control)
    _Shown(qapp, window)
    other.setFocus(Qt.FocusReason.MouseFocusReason)
    plain = control.grab().toImage()
    size = control.size()
    control.setFocus(Qt.FocusReason.MouseFocusReason)
    assert not HasKeyFocus(control)
    other.setFocus(Qt.FocusReason.MouseFocusReason)
    control.setFocus(TAB)
    assert HasKeyFocus(control)
    assert control.grab().toImage() != plain
    qapp.processEvents()
    assert control.size() == size
    other.setFocus(TAB)
    assert control.grab().toImage() == plain


def test_EnterPressesTheButtonTabReached(qapp):
    results = []
    window = _Shown(qapp, ConfirmGUI(onResult=results.append))
    _Button(window, "Cancel").setFocus(TAB)
    QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_Return)
    assert results == [False]


def test_EnterStillConfirmsAWindowJustOpened(qapp):
    choices = []
    buttons = [{"id": "other", "label": "Other"}, {"id": "main", "label": "Main", "primary": True}]
    window = _Shown(qapp, ChoiceGUI("t", "m", buttons, "closed", choices.append))
    QTest.keyClick(QApplication.focusWidget() or window, Qt.Key.Key_Return)
    assert choices == ["main"]


def test_AHeldEnterDoesNotPressTheButton(qapp):
    results = []
    window = _Shown(qapp, ConfirmGUI(onResult=results.append))
    cancel = _Button(window, "Cancel")
    cancel.setFocus(TAB)
    qapp.sendEvent(cancel, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier, "\r", True))
    assert results == []


@pytest.mark.parametrize(("reason", "confirms"), [(TAB, 0), (Qt.FocusReason.MouseFocusReason, 1)])
def test_EnterOnOptimizeStartsTheRunOnlyAfterAMouseClick(qapp, reason, confirms):
    confirmed = []
    window = _Shown(qapp, StageSelectGUI(FAKE_TYPES, FAKE_STAGES, FAKE_DEFAULTS, onConfirm=lambda *a: confirmed.append(a)))
    window._optimize.setVisible(True)
    window._optimize.setFocus(reason)
    QTest.keyClick(window._optimize, Qt.Key.Key_Return)
    assert len(confirmed) == confirms
