from __future__ import annotations

import os
import sys

import pytest

from automaton_gui.system import HoYoPlay

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="reads the Windows registry")

TEST_KEY = r"Software\AutomatonTestsHoYoPlay"
GAME_ID = "fake_global"
NAMES = ("FakeGame.exe",)
LAUNCHER = f"1_0\\{GAME_ID}"
EPIC = f"standalone\\1_3\\{GAME_ID}\\0aBc\\{GAME_ID}"


def _DeleteTree(path: str) -> None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            children = [winreg.EnumKey(key, index) for index in range(winreg.QueryInfoKey(key)[0])]
    except FileNotFoundError:
        return
    for child in children:
        _DeleteTree(f"{path}\\{child}")
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)


@pytest.fixture
def register(monkeypatch):
    import winreg

    root = f"{TEST_KEY}{os.getpid()}"
    monkeypatch.setattr(HoYoPlay, "HOYOPLAY_KEY", root)

    def Register(folder: str, entry: str = LAUNCHER) -> None:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{root}\\{entry}") as key:
            winreg.SetValueEx(key, "GameInstallPath", 0, winreg.REG_SZ, folder)

    yield Register
    _DeleteTree(root)


def _Install(folder) -> str:
    folder.mkdir()
    exe = folder / NAMES[0]
    exe.write_bytes(b"")
    return str(exe)


@pytest.mark.parametrize("entry", [LAUNCHER, EPIC])
def test_FindsTheExeInTheRegisteredFolder(register, tmp_path, entry):
    exe = _Install(tmp_path / "game")
    register((tmp_path / "game").as_posix(), entry)
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == exe


def test_TheLaunchersOwnInstallComesBeforeTheEpicOne(register, tmp_path):
    exe = _Install(tmp_path / "launcher")
    _Install(tmp_path / "epic")
    register(str(tmp_path / "epic"), EPIC)
    register(str(tmp_path / "launcher"))
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == exe


def test_AnInstallThatIsGoneGivesWayToTheNext(register, tmp_path):
    exe = _Install(tmp_path / "epic")
    register(str(tmp_path / "gone"))
    register(str(tmp_path / "goneToo"), EPIC.replace("0aBc", "0aBb"))
    register(str(tmp_path / "epic"), EPIC)
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == exe


def test_TheEpicInstallOfAnotherGameIsIgnored(register, tmp_path):
    _Install(tmp_path / "epic")
    register(str(tmp_path / "epic"), EPIC.replace(GAME_ID, "other_global"))
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == ""


def test_AFolderWithoutTheExeGivesNothing(register, tmp_path):
    register(str(tmp_path))
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == ""


def test_AnEmptyFolderValueGivesNothing(register):
    register("")
    assert HoYoPlay.InstalledExe(GAME_ID, NAMES) == ""


@pytest.mark.parametrize("gameId", ["", GAME_ID])
def test_AGameHoYoPlayDoesNotHaveGivesNothing(register, gameId):
    assert HoYoPlay.InstalledExe(gameId, NAMES) == ""
