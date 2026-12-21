from __future__ import annotations

import importlib.util
from pathlib import Path

from automaton_gui.runtime import Game


def _FindVersionFile() -> Path:
    """VERSION beside the game's registered conf module, or at the game package root
    (the conf module being <package>/gui/game_conf.py)."""
    near = Path(Game.Module().__file__).resolve()
    for candidate in (near.parent / "VERSION", near.parent.parent / "VERSION"):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"VERSION not found near {near}")


APP_VERSION = _FindVersionFile().read_text(encoding="ascii").strip()

# short name -> import name of the libraries every game runs on, in the order they are listed
LIBRARIES = {
    "commons": "automaton_commons",
    "GUI": "automaton_gui",
    "Yorha": "yorha",
}


def VersionedTitle(title: str) -> str:
    """"ZZZ Automaton | Launch Options" -> "ZZZ Automaton v3.2.64 | Launch Options"."""
    name, separator, rest = title.partition(" | ")
    return f"{name} v{APP_VERSION}{separator}{rest}"


# Found without importing: the GUI must not pull commons in, and the test suites run without it
def LibraryVersion(package: str) -> str:
    """The VERSION file at the package's root, or "?" when the package or its file is missing."""
    spec = importlib.util.find_spec(package)
    if (spec is None) or (not spec.submodule_search_locations):
        return "?"
    path = Path(next(iter(spec.submodule_search_locations))) / "VERSION"
    if not path.is_file():
        return "?"
    return path.read_text(encoding="ascii").strip()


def Components() -> list[tuple[str, str]]:
    """(name, version) of the game, then of each library it runs on."""
    libraries = [(name, LibraryVersion(package)) for name, package in LIBRARIES.items()]
    return [(Game.APP_NAME, APP_VERSION), *libraries]
