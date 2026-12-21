"""Pytest bootstrap for the GUI tests: Qt headless, the fake game registered before any screen is imported."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from automaton_gui.FakeGame import GameConf
from automaton_gui.runtime import Game

Game.Register(GameConf)

from automaton_gui.preview.Testing import destroyLeftoverWindows, fakeDpapiOffWindows, pytest_sessionfinish, qapp
