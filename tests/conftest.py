"""Pytest bootstrap for the GUI tests: Qt headless, the fake game registered before any screen is imported."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from automaton_gui import Game
from automaton_gui.FakeGame import GameConf

Game.Register(GameConf)

from automaton_gui.Testing import (  # noqa: F401
    destroyLeftoverWindows,
    fakeDpapiOffWindows,
    pytest_sessionfinish,
    qapp,
)
