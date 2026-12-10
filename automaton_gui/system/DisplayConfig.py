"""The Windows display configuration API (QueryDisplayConfig, DisplayConfigGetDeviceInfo): the active
monitor paths and what each target reports about itself."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

# CI imports the GUI on Linux; only the queries themselves need Windows.
user32 = ctypes.WinDLL("user32") if (sys.platform == "win32") else None

QDC_ONLY_ACTIVE_PATHS = 2
GET_SOURCE_NAME = 1
GET_TARGET_NAME = 2
GET_ADVANCED_COLOR_INFO = 9
ADVANCED_COLOR_ENABLED = 0x2


class Luid(ctypes.Structure):
    _fields_ = [("LowPart", wintypes.DWORD), ("HighPart", wintypes.LONG)]


class PathSource(ctypes.Structure):
    _fields_ = [("adapterId", Luid), ("id", wintypes.UINT), ("modeInfoIdx", wintypes.UINT), ("statusFlags", wintypes.UINT)]


class Rational(ctypes.Structure):
    _fields_ = [("Numerator", wintypes.UINT), ("Denominator", wintypes.UINT)]


class PathTarget(ctypes.Structure):
    _fields_ = [
        ("adapterId", Luid), ("id", wintypes.UINT), ("modeInfoIdx", wintypes.UINT),
        ("outputTechnology", wintypes.UINT), ("rotation", wintypes.UINT), ("scaling", wintypes.UINT),
        ("refreshRate", Rational), ("scanLineOrdering", wintypes.UINT), ("targetAvailable", wintypes.BOOL),
        ("statusFlags", wintypes.UINT),
    ]


class PathInfo(ctypes.Structure):
    _fields_ = [("sourceInfo", PathSource), ("targetInfo", PathTarget), ("flags", wintypes.UINT)]


class ModeInfo(ctypes.Structure):
    _fields_ = [("infoType", wintypes.UINT), ("id", wintypes.UINT), ("adapterId", Luid), ("data", ctypes.c_byte * 48)]


class DeviceInfoHeader(ctypes.Structure):
    _fields_ = [("type", wintypes.UINT), ("size", wintypes.UINT), ("adapterId", Luid), ("id", wintypes.UINT)]


class SourceName(ctypes.Structure):
    _fields_ = [("header", DeviceInfoHeader), ("viewGdiDeviceName", wintypes.WCHAR * 32)]


class TargetName(ctypes.Structure):
    _fields_ = [
        ("header", DeviceInfoHeader), ("flags", wintypes.UINT), ("outputTechnology", wintypes.UINT),
        ("edidManufactureId", wintypes.USHORT), ("edidProductCodeId", wintypes.USHORT),
        ("connectorInstance", wintypes.UINT), ("monitorFriendlyDeviceName", wintypes.WCHAR * 64),
        ("monitorDevicePath", wintypes.WCHAR * 128),
    ]


class AdvancedColorInfo(ctypes.Structure):
    _fields_ = [
        ("header", DeviceInfoHeader), ("value", wintypes.UINT), ("colorEncoding", wintypes.UINT),
        ("bitsPerColorChannel", wintypes.UINT),
    ]


def ActivePaths() -> list[PathInfo]:
    """Every active source-to-monitor path, [] when Windows refuses the query."""
    pathCount = wintypes.UINT()
    modeCount = wintypes.UINT()
    if user32.GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(pathCount), ctypes.byref(modeCount)) != 0:
        return []
    paths = (PathInfo * pathCount.value)()
    modes = (ModeInfo * modeCount.value)()
    if user32.QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(pathCount), paths, ctypes.byref(modeCount), modes, None) != 0:
        return []
    return list(paths[: pathCount.value])


def DeviceInfo(structure: type[ctypes.Structure], requestType: int, adapterId: Luid, deviceId: int):
    """The `structure` DisplayConfigGetDeviceInfo fills for one source or target, None when it fails."""
    info = structure()
    info.header.type = requestType
    info.header.size = ctypes.sizeof(structure)
    info.header.adapterId = adapterId
    info.header.id = deviceId
    if user32.DisplayConfigGetDeviceInfo(ctypes.byref(info)) != 0:
        return None
    return info
