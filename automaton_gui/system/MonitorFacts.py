"""Each monitor's size, Windows scaling and HDR state, numbered like the screen report and "Display N"."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass

from automaton_gui.config.Displays import EnumMonitors
from automaton_gui.system.DisplayConfig import (
    ADVANCED_COLOR_ENABLED,
    GET_ADVANCED_COLOR_INFO,
    GET_SOURCE_NAME,
    ActivePaths,
    AdvancedColorInfo,
    DeviceInfo,
    SourceName,
)

MDT_EFFECTIVE_DPI = 0
BASE_DPI = 96
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4


@dataclass(frozen=True)
class Monitor:
    number: int
    width: int
    height: int
    scalePercent: int | None
    hdr: bool | None  # None: the monitor did not say


def _HdrByGdiName() -> dict[str, bool]:
    """GDI device name ("\\\\.\\DISPLAY1") -> whether Windows HDR is on for the monitor behind it."""
    states = {}
    for path in ActivePaths():
        source = DeviceInfo(SourceName, GET_SOURCE_NAME, path.sourceInfo.adapterId, path.sourceInfo.id)
        color = DeviceInfo(AdvancedColorInfo, GET_ADVANCED_COLOR_INFO, path.targetInfo.adapterId, path.targetInfo.id)
        if (source is not None) and (color is not None):
            states[source.viewGdiDeviceName] = bool(color.value & ADVANCED_COLOR_ENABLED)
    return states


# A thread that is not per-monitor DPI aware is told 96 DPI for every monitor, so the query switches it for a moment.
def _ScalePercent(handle: int) -> int | None:
    user32 = ctypes.windll.user32
    user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    previous = user32.SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)
    dpiX = ctypes.c_uint()
    dpiY = ctypes.c_uint()
    try:
        result = ctypes.windll.shcore.GetDpiForMonitor(handle, MDT_EFFECTIVE_DPI, ctypes.byref(dpiX), ctypes.byref(dpiY))
    finally:
        user32.SetThreadDpiAwarenessContext(previous)
    if result != 0:
        return None
    return round((dpiX.value * 100) / BASE_DPI)


def Monitors() -> list[Monitor]:
    if sys.platform != "win32":
        return []
    hdr = _HdrByGdiName()
    monitors = []
    for number, (handle, info) in enumerate(EnumMonitors(), start=1):
        rect = info.rcMonitor
        monitors.append(Monitor(number, rect.right - rect.left, rect.bottom - rect.top, _ScalePercent(handle),
                                hdr.get(info.szDevice)))
    return monitors
