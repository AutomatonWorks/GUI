"""The GUI's ini writes never leave a half-written file behind."""

import configparser
import os
import threading
from pathlib import Path

import pytest

from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead


@pytest.mark.skipif(os.name != "nt", reason="only Windows refuses to swap an open file")
def test_AWriteWaitsForAReaderToFinish(tmp_path):
    path = tmp_path / "test.ini"
    IniApply(path, {("A", "x"): 1})
    reader = open(path, encoding="utf-8")
    threading.Timer(0.1, reader.close).start()
    IniApply(path, {("A", "x"): 2})
    assert reader.closed
    assert IniRead(path, "A", "x") == "2"


def test_AWriteCutShortLeavesTheOldFile(tmp_path, monkeypatch):
    path = tmp_path / "test.ini"
    IniApply(path, {("A", "x"): 1})
    before = path.read_bytes()

    def CutShort(self, handle, **_kwargs):
        handle.write("[A")
        raise KeyboardInterrupt

    monkeypatch.setattr(configparser.ConfigParser, "write", CutShort)
    with pytest.raises(KeyboardInterrupt):
        IniApply(path, {("A", "x"): 2})
    assert path.read_bytes() == before
    monkeypatch.undo()
    IniApply(path, {("A", "x"): 3})
    assert IniRead(path, "A", "x") == "3"
    assert [file.name for file in tmp_path.iterdir()] == ["test.ini"]


def test_ABusyFileIsNotTakenForAnEmptyOne(tmp_path, monkeypatch):
    path = tmp_path / "test.ini"
    IniApply(path, {("A", "kept"): 1})
    read = Path.read_text
    refusals = [PermissionError(), PermissionError()]

    def Busy(self, *args, **kwargs):
        if refusals:
            raise refusals.pop()
        return read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", Busy)
    IniApply(path, {("A", "x"): 2})
    assert (IniRead(path, "A", "kept"), IniRead(path, "A", "x")) == ("1", "2")


def test_NoPathReadsAsNoFile():
    assert IniRead("", "A", "x", "none") == "none"
