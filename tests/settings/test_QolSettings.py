from automaton_gui.config.Inischema import IniFile, Section
from automaton_gui.config.SharedKeys import QoLKeys
from automaton_gui.screens.settings.QolSettings import QOL_SECTION, QolButtonsTab, QolKeySetting
from automaton_gui.screens.settings.schema.SettingsSchema import GridSection

CONF = IniFile(version=1, header="", sections=[Section(QOL_SECTION, [*QoLKeys()])])


def test_EveryQolKeyHasARow():
    tab = QolButtonsTab(CONF)
    settings = [s for sec in tab.sections for s in sec.settings]
    assert sorted(s.key for s in settings) == sorted(k.name for k in QoLKeys())
    assert all(s.default == CONF.Default(QOL_SECTION, s.key) for s in settings)


def test_TheMasterSwitchComesFirst():
    first = QolButtonsTab(CONF).sections[0]
    assert [s.key for s in first.settings] == ["qol_enabled"]


def test_GamesStackTheirOwnRowsBelowInOneColumn():
    extra = GridSection(QOL_SECTION, "Dialogue", [QolKeySetting(CONF, None, "qol_up", "Up again", group="dialogue")])
    tab = QolButtonsTab(CONF, None, extra)
    assert tab.columns == 1
    assert [sec.label for sec in tab.sections] == ["", "Menus", "Dialogue"]
