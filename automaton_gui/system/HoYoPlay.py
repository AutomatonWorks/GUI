"""Where HoYoPlay, HoYoverse's launcher, installed a game."""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator

HOYOPLAY_KEY = r"Software\Cognosphere\HYP"
LAUNCHER_KEY = "1_0"
# the copies of the launcher that come with one game, like Epic's: <version>\<game>\<random id>\<game>
STANDALONE_KEY = "standalone"
INSTALL_PATH_VALUE = "GameInstallPath"


def InstalledExe(gameId: str, names: tuple[str, ...]) -> str:
    """The exe of `gameId` (like "hkrpg_global"), "" when HoYoPlay has no such game or its exe is gone."""
    if (not gameId) or (sys.platform != "win32"):
        return ""
    for gameKey in _GameKeys(gameId):
        folder = _InstallFolder(gameKey)
        if not folder:
            continue
        for name in names:
            exe = os.path.normpath(os.path.join(folder, name))
            if os.path.isfile(exe):
                return exe
    return ""


def _GameKeys(gameId: str) -> Iterator[str]:
    yield f"{HOYOPLAY_KEY}\\{LAUNCHER_KEY}\\{gameId}"
    standalone = f"{HOYOPLAY_KEY}\\{STANDALONE_KEY}"
    for version in _SubKeys(standalone):
        copies = f"{standalone}\\{version}\\{gameId}"
        for copyId in _SubKeys(copies):
            yield f"{copies}\\{copyId}\\{gameId}"


def _SubKeys(path: str) -> list[str]:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return [winreg.EnumKey(key, index) for index in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        return []


def _InstallFolder(path: str) -> str:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return winreg.QueryValueEx(key, INSTALL_PATH_VALUE)[0]
    except OSError:
        return ""
