"""Shoot or open a registered screen: python -m uv run python tests/preview list|shot|demo ...

automaton_gui.preview.Fakes supplies the fake data and the fake game (automaton_gui.FakeGame) is registered here."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TESTS_DIR))

from automaton_gui.FakeGame import GameConf
from automaton_gui.runtime import Game

Game.Register(GameConf)

from automaton_gui.App import BuildApp  # noqa: E402
from automaton_gui.theme import Palettes  # noqa: E402
from automaton_gui.theme.Theme import theme  # noqa: E402
from preview import Registry  # noqa: E402

DEFAULT_OUT = TESTS_DIR / "_preview"


def _List(args: argparse.Namespace) -> int:
    for name in Registry.Names():
        print(name)
    return 0


def _Shot(args: argparse.Namespace) -> int:
    modes = Palettes.AllIds() if args.all_modes else ([args.mode] if args.mode else None)
    saved = Registry.Shot(args.name, args.out, modes)
    for path in saved:
        print(path)
    return 0


def _Demo(args: argparse.Namespace) -> int:
    app = BuildApp()
    theme.SetMode(args.mode)
    window = Registry.Build(args.name)
    theme.Apply(app)
    window.show()
    return app.exec()


def Main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="preview")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pList = sub.add_parser("list", help="list registered preview screens")
    pList.set_defaults(func=_List)

    pShot = sub.add_parser("shot", help="screenshot a screen to PNG (headless)")
    pShot.add_argument("--name", required=True, help="registered screen name")
    pShot.add_argument("--out", default=str(DEFAULT_OUT), help="output directory for PNGs")
    pShot.add_argument("--mode", default=Palettes.DEFAULT, help="palette id for the shot")
    pShot.add_argument(
        "--all-modes", action="store_true", help="shoot one PNG per palette",
    )
    pShot.set_defaults(func=_Shot)

    pDemo = sub.add_parser("demo", help="open a screen interactively")
    pDemo.add_argument("--name", required=True, help="registered screen name")
    pDemo.add_argument("--mode", default=Palettes.DEFAULT)
    pDemo.set_defaults(func=_Demo)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(Main())
