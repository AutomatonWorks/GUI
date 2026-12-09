from automaton_gui.Inischema import IniFile, Section
from automaton_gui.screens.QolSettings import QOL_SECTION, QolButtonsTab, QolKeySetting
from automaton_gui.screens.SettingsSchema import GridSection
from automaton_gui.SharedKeys import QoLKeys

CONF = IniFile(version=1, header="", sections=[Section(QOL_SECTION, [*QoLKeys()])])


def test_EveryQolKeyHasARow():
    tab = QolButtonsTab(CONF)
    [menus] = tab.sections
    assert sorted(s.key for s in menus.settings) == sorted(k.name for k in QoLKeys())
    assert all(s.default == CONF.Default(QOL_SECTION, s.key) for s in menus.settings)


def test_GamesStackTheirOwnRowsBelowInOneColumn():
    extra = GridSection(QOL_SECTION, "Dialogue", [QolKeySetting(CONF, None, "qol_up", "Up again", group="dialogue")])
    tab = QolButtonsTab(CONF, None, extra)
    assert tab.columns == 1
    assert [sec.label for sec in tab.sections] == ["Menus", "Dialogue"]
