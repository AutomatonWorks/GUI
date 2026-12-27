"""Connected monitors for the launch display dropdown.

Each display is keyed by its device interface path, which survives Windows renumbering
the screens. The AHK side (utils/LaunchDisplay.ahk2) finds the same path through
EnumDisplayDevices, and "Display N" follows EnumDisplayMonitors order, the same order
AHK's MonitorGet uses."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass

from automaton_gui.system.DisplayConfig import GET_TARGET_NAME, ActivePaths, DeviceInfo, TargetName, user32

_EDD_GET_DEVICE_INTERFACE_NAME = 1
_ENUM_CURRENT_SETTINGS = -1
_MONITORINFOF_PRIMARY = 1


class _DevMode(ctypes.Structure):
    """DEVMODEW, display branch of its unions."""
    _fields_ = [
        ("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD), ("dmDriverVersion", wintypes.WORD),
        ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD), ("dmFields", wintypes.DWORD),
        ("dmPosition", wintypes.POINTL), ("dmDisplayOrientation", wintypes.DWORD), ("dmDisplayFixedOutput", wintypes.DWORD),
        ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short), ("dmYResolution", ctypes.c_short),
        ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short), ("dmFormName", wintypes.WCHAR * 32),
        ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD), ("dmPelsWidth", wintypes.DWORD),
        ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD), ("dmDisplayFrequency", wintypes.DWORD),
        ("dmICMMethod", wintypes.DWORD), ("dmICMIntent", wintypes.DWORD), ("dmMediaType", wintypes.DWORD),
        ("dmDitherType", wintypes.DWORD), ("dmReserved1", wintypes.DWORD), ("dmReserved2", wintypes.DWORD),
        ("dmPanningWidth", wintypes.DWORD), ("dmPanningHeight", wintypes.DWORD),
    ]


class MonitorInfoEx(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32),
    ]


class _DisplayDevice(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32), ("DeviceString", wintypes.WCHAR * 128),
        ("StateFlags", wintypes.DWORD), ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128),
    ]


def _FriendlyNames() -> dict[str, str]:
    """Monitor device path (lower case) -> the name Windows shows, like "LG ULTRAGEAR"."""
    names = {}
    for path in ActivePaths():
        target = DeviceInfo(TargetName, GET_TARGET_NAME, path.targetInfo.adapterId, path.targetInfo.id)
        if target is not None:
            names[target.monitorDevicePath.lower()] = target.monitorFriendlyDeviceName
    return names


def _MonitorPath(gdiName: str) -> str:
    device = _DisplayDevice()
    device.cb = ctypes.sizeof(_DisplayDevice)
    if not user32.EnumDisplayDevicesW(gdiName, 0, ctypes.byref(device), _EDD_GET_DEVICE_INTERFACE_NAME):
        return ""
    return device.DeviceID


def EnumMonitors() -> list[tuple[int, MonitorInfoEx]]:
    """(handle, info) of every monitor, in EnumDisplayMonitors order."""
    monitors: list[tuple[int, MonitorInfoEx]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    def Collect(monitor, _hdc, _rect, _data):
        info = MonitorInfoEx()
        info.cbSize = ctypes.sizeof(MonitorInfoEx)
        if user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            monitors.append((monitor, info))
        return True

    user32.EnumDisplayMonitors(None, None, Collect, 0)
    return monitors


def _DesktopSize(gdiName: str) -> tuple[int, int]:
    """The monitor's current mode in physical pixels, whatever the process's DPI awareness."""
    mode = _DevMode()
    mode.dmSize = ctypes.sizeof(_DevMode)
    if not user32.EnumDisplaySettingsW(gdiName, _ENUM_CURRENT_SETTINGS, ctypes.byref(mode)):
        return (0, 0)
    return (mode.dmPelsWidth, mode.dmPelsHeight)


@dataclass(frozen=True)
class Display:
    path: str
    label: str
    width: int
    height: int
    primary: bool

    @property
    def name(self) -> str:
        """The label without "Display N: "."""
        return self.label.partition(": ")[2]


def ListDisplays() -> list[Display]:
    """Every monitor as "Display N: Name" with its desktop size, in EnumDisplayMonitors order."""
    if sys.platform != "win32":
        return []
    friendly = _FriendlyNames()
    displays = []
    for number, (_handle, info) in enumerate(EnumMonitors(), start=1):
        gdiName = info.szDevice
        path = _MonitorPath(gdiName)
        if path == "":
            continue
        name = friendly.get(path.lower()) or gdiName
        width, height = _DesktopSize(gdiName)
        primary = bool(info.dwFlags & _MONITORINFOF_PRIMARY)
        displays.append(Display(path, f"Display {number}: {name}", width, height, primary))
    return displays
