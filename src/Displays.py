"""Connected monitors for the launch display dropdown.

Each display is keyed by its device interface path, which survives Windows renumbering
the screens. The AHK side (utils/LaunchDisplay.ahk2) finds the same path through
EnumDisplayDevices, and "Display N" follows EnumDisplayMonitors order, the same order
AHK's MonitorGet uses."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

from automaton_gui.system.DisplayConfig import GET_TARGET_NAME, ActivePaths, DeviceInfo, TargetName, user32

_EDD_GET_DEVICE_INTERFACE_NAME = 1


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


def ListDisplays() -> list[tuple[str, str]]:
    """(device path, "Display N: Name") for every monitor, in EnumDisplayMonitors order."""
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
        displays.append((path, f"Display {number}: {name}"))
    return displays
