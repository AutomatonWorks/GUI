"""Facts about Windows itself: version, languages, keyboard layout, elevation and night light."""

from __future__ import annotations

import ctypes
import platform
import sys

CURRENT_VERSION_KEY = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
KEYBOARD_LAYOUTS_KEY = r"SYSTEM\CurrentControlSet\Control\Keyboard Layouts"
# ProductName still says "Windows 10" on 11, so the major version comes from the build number
FIRST_WINDOWS_11_BUILD = 22000
LOCALE_NAME_LENGTH = 85
KEYBOARD_LAYOUT_NAME_LENGTH = 9

# Night light keeps its state in an undocumented CloudStore blob; byte 18 is 0x15 while it is on, 0x13 while off.
NIGHT_LIGHT_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\CloudStore\Store\DefaultAccount\Current"
    r"\default$windows.data.bluelightreduction.bluelightreductionstate"
    r"\windows.data.bluelightreduction.bluelightreductionstate"
)
NIGHT_LIGHT_STATE_BYTE = 18
NIGHT_LIGHT_ON = 0x15
NIGHT_LIGHT_OFF = 0x13


def WindowsVersion() -> str:
    """"11 26H2 (26300.9974)" (the row is labelled Windows), or the plain platform name off Windows."""
    if sys.platform != "win32":
        return platform.platform(terse=True)
    import winreg

    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CURRENT_VERSION_KEY) as key:
        build = int(winreg.QueryValueEx(key, "CurrentBuildNumber")[0])
        patch = winreg.QueryValueEx(key, "UBR")[0]
        release = winreg.QueryValueEx(key, "DisplayVersion")[0]
        installation = winreg.QueryValueEx(key, "InstallationType")[0]
        productName = winreg.QueryValueEx(key, "ProductName")[0]
    if installation == "Client":
        name = "11" if (build >= FIRST_WINDOWS_11_BUILD) else "10"
    else:
        name = productName.removeprefix("Windows ")
    return f"{name} {release} ({build}.{patch})"


def _LocaleName(languageId: int) -> str:
    buffer = ctypes.create_unicode_buffer(LOCALE_NAME_LENGTH)
    if ctypes.windll.kernel32.LCIDToLocaleName(languageId, buffer, LOCALE_NAME_LENGTH, 0) == 0:
        return f"0x{languageId:04X}"
    return buffer.value


def DisplayLanguage() -> str:
    """The language Windows shows its own text in, like "en-US"."""
    if sys.platform != "win32":
        return "n/a"
    return _LocaleName(ctypes.windll.kernel32.GetUserDefaultUILanguage())


def KeyboardLayout() -> str:
    """The calling thread's keyboard layout, like "Spanish (0000040A)"."""
    if sys.platform != "win32":
        return "n/a"
    import winreg

    buffer = ctypes.create_unicode_buffer(KEYBOARD_LAYOUT_NAME_LENGTH)
    if not ctypes.windll.user32.GetKeyboardLayoutNameW(buffer):
        return "unknown"
    layoutId = buffer.value
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, KEYBOARD_LAYOUTS_KEY + "\\" + layoutId) as key:
            name = winreg.QueryValueEx(key, "Layout Text")[0]
    except OSError:
        return layoutId
    return f"{name} ({layoutId})"


def RunsAsAdmin() -> bool:
    return (sys.platform == "win32") and bool(ctypes.windll.shell32.IsUserAnAdmin())


def RunsFrozen() -> bool:
    """True inside the exe the commons Compiler builds with PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def NightLightOn() -> bool | None:
    """None when Windows has no night light state stored or stores it in a shape this does not know."""
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, NIGHT_LIGHT_KEY) as key:
            data = winreg.QueryValueEx(key, "Data")[0]
    except OSError:
        return None
    if len(data) <= NIGHT_LIGHT_STATE_BYTE:
        return None
    state = data[NIGHT_LIGHT_STATE_BYTE]
    if state == NIGHT_LIGHT_ON:
        return True
    if state == NIGHT_LIGHT_OFF:
        return False
    return None
