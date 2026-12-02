from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import QWidget

from automaton_gui.App import BuildApp
from automaton_gui.theme.Theme import theme

# The Python analogue of the AHK .tools/preview_gui: a named registry of screen
# factories. Each later screen session (S6-S12) registers its window built with
# fake data; this runner builds it, optionally cycles palettes, and screenshots
# to PNG so visuals can be verified without a human in the loop.

ScreenFactory = Callable[[], QWidget]

_REGISTRY: dict[str, ScreenFactory] = {}


def Register(name: str, factory: ScreenFactory) -> None:
    _REGISTRY[name] = factory


def Names() -> list[str]:
    return sorted(_REGISTRY)


def Has(name: str) -> bool:
    return name in _REGISTRY


def _Factory(name: str) -> ScreenFactory:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(f"no preview screen named {name!r}; have {Names()}") from None


def Build(name: str) -> QWidget:
    factory = _Factory(name)
    BuildApp()
    return factory()


def Shot(name: str, outDir: str | Path, modes: list[str] | None = None) -> list[Path]:
    factory = _Factory(name)
    app = BuildApp()
    out = Path(outDir)
    out.mkdir(parents=True, exist_ok=True)
    if not modes:
        modes = [theme.mode]

    window = factory()
    saved: list[Path] = []
    for mode in modes:
        theme.SetMode(mode)
        window.update()
        app.processEvents()
        pixmap = window.grab()
        path = out / f"preview_{name}_{mode}.png"
        pixmap.save(str(path))
        saved.append(path)
    return saved
