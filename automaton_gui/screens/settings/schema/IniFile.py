"""The GUI's reads and writes of the ini files, on configparser.

Sections and keys are looked up ignoring case, like the Windows INI API, and keep their case when written.
"""

from __future__ import annotations

import configparser
import os
import threading
import time
from collections.abc import Callable
from contextlib import contextmanager
from functools import partial
from pathlib import Path

# the commons' writer has its own suffix: both can write one file from two threads
TEMPORARY = ".gui.tmp"
BUSY_TRIES = 100
BUSY_PAUSE_S = 0.01
# A write on another thread invalidates a batch without sharing its mutable parser.
_reads = threading.local()
_generation = object()


def InvalidateIniReads() -> None:
    global _generation
    _generation = object()


@contextmanager
def BatchIniReads():
    """Share one parse per file until the outermost read operation returns."""
    if hasattr(_reads, "files"):
        yield
        return
    _reads.files = {}
    _reads.generation = _generation
    try:
        yield
    finally:
        del _reads.files, _reads.generation


def ReadIniFile(path: str | Path) -> configparser.ConfigParser:
    """Read-only parser for this operation. Writers always load a fresh copy."""
    batch = getattr(_reads, "files", None)
    if batch is None:
        return LoadIni(path)
    if _reads.generation is not _generation:
        batch.clear()
        _reads.generation = _generation
    if str(path) not in batch:
        batch[str(path)] = LoadIni(path)
    return batch[str(path)]


def IniSections(path: str | Path) -> list[str]:
    return ReadIniFile(path).sections()


# Windows refuses to swap a file someone is reading, and to open one being swapped. Both last an instant.
def _WhenFree[T](action: Callable[[], T]) -> T:
    for _ in range(BUSY_TRIES):
        try:
            return action()
        except PermissionError:
            time.sleep(BUSY_PAUSE_S)
    return action()


def LoadIni(path: str | Path) -> configparser.ConfigParser:
    # Values may hold a literal %, and key case is kept as written.
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    # "" stands for no file, and Path("") is the current folder
    if Path(path).is_dir():
        return parser
    # not parser.read: it takes a busy file for an empty one, and the next write would save it so
    try:
        parser.read_string(_WhenFree(lambda: Path(path).read_text(encoding="utf-8-sig")), str(path))
    except FileNotFoundError:
        pass
    return parser


# Written beside the file and swapped in: the app can be killed at any point of a write.
def _Save(parser: configparser.ConfigParser, path: str | Path) -> None:
    temporary = f"{path}{TEMPORARY}"
    with open(temporary, "w", encoding="utf-8") as handle:
        parser.write(handle, space_around_delimiters=False)
    _WhenFree(partial(os.replace, temporary, path))
    InvalidateIniReads()
    for fn in _afterWrite:
        fn()


# Runs after every write: the app caches what it read from these files and drops it here.
_afterWrite: list[Callable[[], None]] = []


def OnWrite(fn: Callable[[], None]) -> None:
    _afterWrite.append(fn)


def _Find(names: list[str], wanted: str) -> str | None:
    folded = wanted.casefold()
    for name in names:
        if name.casefold() == folded:
            return name
    return None


def IniRead(path: str | Path, section: str, key: str, fallback: str = "") -> str:
    """The value of `key`; `fallback` when the file, section or key is missing."""
    parser = ReadIniFile(path)
    sectionName = _Find(parser.sections(), section)
    if sectionName is None:
        return fallback
    keyName = _Find(list(parser[sectionName]), key)
    if keyName is None:
        return fallback
    return parser[sectionName][keyName]


def IniApply(path: str | Path, updates: dict[tuple[str, str], object]) -> None:
    """Writes every {(section, key): value} of `updates` in one rewrite of the file."""
    parser = LoadIni(path)
    for (section, key), value in updates.items():
        sectionName = _Find(parser.sections(), section)
        if sectionName is None:
            parser.add_section(section)
            sectionName = section
        keyName = _Find(list(parser[sectionName]), key) or key
        parser[sectionName][keyName] = str(value)
    _Save(parser, path)


def DeleteSection(path: str | Path, section: str) -> None:
    if not Path(path).is_file():
        return
    parser = LoadIni(path)
    sectionName = _Find(parser.sections(), section)
    if sectionName is not None:
        parser.remove_section(sectionName)
        _Save(parser, path)
