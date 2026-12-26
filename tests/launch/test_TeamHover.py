import pytest
from PySide6.QtCore import QRect, QVariantAnimation
from PySide6.QtGui import QImage

from automaton_gui.config.SharedKeys import TEAM_HOVER_DEFAULT, TEAM_HOVER_KEY, TEAM_HOVER_STYLES
from automaton_gui.preview.Fakes import FakeConfig
from automaton_gui.screens.launch.Macro import MacroItem, MacroMenu, MacroSection
from automaton_gui.screens.launch.TeamHover import HOVER_STYLES
from automaton_gui.screens.settings.ConfigMenu import _GeneralSettingsSaved
from automaton_gui.screens.settings.schema.IniFile import IniApply


def _Sections(tmp_path, teams: int = 2) -> list[MacroSection]:
    image = QImage(99, 99, QImage.Format.Format_ARGB32)
    image.fill(0xFF808080)
    image.save(str(tmp_path / "agent.png"))
    paths = (str(tmp_path / "agent.png"),) * 3
    return [MacroSection("Teams", 4, [MacroItem(str(index), "A-B-C", paths, "A - B - C") for index in range(teams)])]


def _Menu(tmp_path, styleId: str, teams: int = 2) -> MacroMenu:
    conf = tmp_path / "z.conf"
    IniApply(conf, {("General", TEAM_HOVER_KEY): styleId})
    return MacroMenu(_Sections(tmp_path, teams), config=FakeConfig(confFile=str(conf)))


def _Hovered(button) -> QImage:
    button.setDown(True)
    return button.grab().toImage()


def test_EveryStyleOfferedCanBeDrawn():
    assert list(HOVER_STYLES) == list(TEAM_HOVER_STYLES)
    assert TEAM_HOVER_DEFAULT in HOVER_STYLES


@pytest.mark.parametrize("styleId", HOVER_STYLES)
def test_EachStyleDrawsAroundTheArt(qapp, tmp_path, styleId):
    button = _Menu(tmp_path, styleId)._buttons[0]
    style = HOVER_STYLES[styleId]
    assert button._style is style
    plain = button.grab().toImage()
    hovered = _Hovered(button)
    assert hovered != plain
    middle = QRect(button.width() // 3, style.above, button.width() // 3, button._art.height)
    assert hovered.copy(middle) == plain.copy(middle)


def test_OnlyTheSpreadStyleMovesThePortraits(qapp, tmp_path):
    moving = []
    for styleId in HOVER_STYLES:
        button = _Menu(tmp_path, styleId)._buttons[0]
        button.setDown(True)
        button._SlidePortraits()
        if button._spread.state() == QVariantAnimation.State.Running:
            moving.append(styleId)
    assert moving == ["spread"]


@pytest.mark.parametrize("styleId", HOVER_STYLES)
def test_FourTeamsFitTheWindowInEveryStyle(qapp, tmp_path, styleId):
    window = _Menu(tmp_path, styleId, teams=4)
    window.show()
    qapp.processEvents()
    assert window.width() == MacroMenu.winWidth


@pytest.mark.parametrize("styleId", HOVER_STYLES)
def test_OnlyTheTeamStripTakesTheMouse(qapp, tmp_path, styleId):
    button = _Menu(tmp_path, styleId)._buttons[0]
    assert button.mask().contains(button.rect().center())
    assert not button.mask().contains(button.rect().bottomLeft())
    assert not button.mask().contains(button.rect().topRight())


def test_AnUnknownStyleFallsBackToTheDefault(qapp, tmp_path):
    assert _Menu(tmp_path, "sparkles")._buttons[0]._style is HOVER_STYLES[TEAM_HOVER_DEFAULT]


def test_AnOpenMenuTakesTheNewStyleWhenSettingsAreSaved(qapp, tmp_path):
    window = _Menu(tmp_path, "underline")
    IniApply(tmp_path / "z.conf", {("General", TEAM_HOVER_KEY): "corners"})
    _GeneralSettingsSaved(window, window._config)
    assert [button._style for button in window._buttons] == [HOVER_STYLES["corners"]] * 2
