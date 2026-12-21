import ctypes
import sys

import pytest
from Demo import DemoWindow
from PySide6.QtCore import QEvent, QRect, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QWidget

from automaton_gui.App import BuildApp
from automaton_gui.framework.layout import Anchor
from automaton_gui.framework.layout.Window import EnterRouter, GuiApp
from automaton_gui.runtime.Version import APP_VERSION
from automaton_gui.theme import Palettes
from automaton_gui.theme.Theme import theme


class _Probe(GuiApp):
    title = "probe"
    themed = False

    def Build(self) -> None:
        self.fires = 0
        self.box = QWidget()
        self.setCentralWidget(self.box)

    def OnEnter(self) -> None:
        self.fires += 1


def _Key(key: Qt.Key) -> QKeyEvent:
    return QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier)


def test_GuiappBuildsHeadless():
    BuildApp()
    window = _Probe()
    assert window.windowTitle() == f"probe v{APP_VERSION}"
    assert window.centralWidget() is window.box


def test_WindowsCannotBeResizedByTheUserButCodeStillSizesThem():
    BuildApp()
    window = _Probe()
    flags = window.windowFlags()
    assert flags & Qt.WindowType.MSWindowsFixedSizeDialogHint
    assert not (flags & Qt.WindowType.WindowMaximizeButtonHint)
    window.resize(321, 234)
    assert (window.width(), window.height()) == (321, 234)


def test_ThemedWindowBuildsWithThemeMenu():
    BuildApp()
    window = DemoWindow()
    titles = [action.text() for action in window.menuBar().actions()]
    assert "&Theme" in titles
    assert set(window._themeActions.keys()) == set(Palettes.AllIds())
    active = window._themeActions[theme.mode]
    assert active.isChecked()


def test_SetThemeSwitchesLiveAndUpdatesCheck():
    BuildApp()
    theme.SetMode(Palettes.DEFAULT)
    window = DemoWindow()
    try:
        window.SetTheme("ModernDark")
        assert theme.mode == "ModernDark"
        assert window._themeActions["ModernDark"].isChecked()
        assert not window._themeActions[Palettes.DEFAULT].isChecked()
    finally:
        theme.SetMode(Palettes.DEFAULT)


def test_EnterRouterFiresActiveWindowOnEnter():
    BuildApp()
    window = _Probe()
    QApplication.sendEvent(window.box, _Key(Qt.Key.Key_Return))
    assert window.fires == 1
    QApplication.sendEvent(window.box, _Key(Qt.Key.Key_Enter))
    assert window.fires == 2


@pytest.mark.parametrize("event", [
    _Key(Qt.Key.Key_A),
    QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier, "", True),
], ids=["other-key", "auto-repeat"])
def test_EnterRouterIgnoresNonEnterKeysAndAutoRepeat(event):
    BuildApp()
    window = _Probe()
    QApplication.sendEvent(window.box, event)
    assert window.fires == 0


def test_EnterRouterUnregisterStopsRouting():
    BuildApp()
    window = _Probe()
    EnterRouter.Instance().Unregister(window)
    QApplication.sendEvent(window.box, _Key(Qt.Key.Key_Return))
    assert window.fires == 0


def test_OnCloseCanVeto():
    BuildApp()
    window = _Probe()
    window._veto = True
    window.OnClose = lambda: window._veto
    window.show()
    assert window.close() is False
    window._veto = False
    assert window.close() is True


def test_CenterWindowCentersOverAnchorRect():
    BuildApp()
    Anchor.SetAnchorProvider(lambda: (100, 200, 1000, 800))
    try:
        window = _Probe()
        window.resize(400, 300)
        Anchor.CenterWindow(window)
        assert window.x() == 100 + (1000 - 400) // 2
        assert window.y() == 200 + (800 - 300) // 2
    finally:
        Anchor.SetAnchorProvider(None)


def test_CurrentAnchorDefaultsToPrimaryWorkArea():
    app = BuildApp()
    Anchor.SetAnchorProvider(None)
    geometry = app.primaryScreen().availableGeometry()
    expected = (geometry.x(), geometry.y(), geometry.width(), geometry.height())
    assert Anchor.CurrentAnchor() == expected


@pytest.mark.skipif(sys.platform != "win32", reason="GetWindowRect is Win32-only")
def test_WindowRectReadsARealWindow():
    user32 = ctypes.windll.user32
    user32.CreateWindowExW.restype = ctypes.c_void_p
    user32.CreateWindowExW.argtypes = [
        ctypes.c_ulong, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_ulong,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ]
    user32.DestroyWindow.argtypes = [ctypes.c_void_p]
    WS_POPUP = 0x80000000
    hwnd = user32.CreateWindowExW(0, "STATIC", "", WS_POPUP, 120, 90, 333, 222, None, None, None, None)
    assert hwnd
    try:
        assert Anchor.WindowRect(hwnd) == (120, 90, 333, 222)
    finally:
        user32.DestroyWindow(hwnd)


def test_WindowRectNoneForZeroHwnd():
    assert Anchor.WindowRect(0) is None


def test_EnterRouterLetsOnEnterErrorsThrough():
    BuildApp()
    window = _Probe()

    def Broken() -> None:
        raise RuntimeError("bug in on_enter")

    window.OnEnter = Broken
    with pytest.raises(RuntimeError):
        EnterRouter.Instance().eventFilter(window, _Key(Qt.Key.Key_Return))
    window.OnEnter = lambda: setattr(window, "fires", window.fires + 1)
    QApplication.sendEvent(window.box, _Key(Qt.Key.Key_Return))
    assert window.fires == 1


class _FakeScreen:
    def __init__(self, x, y, w, h, ratio):
        self._geometry = QRect(x, y, w, h)
        self._ratio = ratio

    def geometry(self):
        return self._geometry

    def devicePixelRatio(self):
        return self._ratio


def test_LogicalRectScalesByTheScreenHoldingTheWindow():
    primary = _FakeScreen(0, 0, 1920, 1080, 1.0)
    # 3840x2160 physical at 150%: 2560x1440 logical, origin kept in physical pixels
    secondary = _FakeScreen(1920, 0, 2560, 1440, 1.5)
    game = (1920 + 300, 150, 3000, 1500)
    assert Anchor.LogicalRect(game, [primary, secondary]) == (1920 + 200, 100, 2000, 1000)
    assert Anchor.LogicalRect((10, 20, 800, 600), [primary, secondary]) == (10, 20, 800, 600)
