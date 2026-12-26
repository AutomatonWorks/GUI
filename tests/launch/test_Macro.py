import pytest
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from automaton_gui.App import GuiHost
from automaton_gui.framework.Portrait import PortraitsWidth
from automaton_gui.ipc import Message
from automaton_gui.preview.Fakes import FAKE_SECTIONS, FakeConfig
from automaton_gui.screens.accounts.AccountSelect import AccountButton
from automaton_gui.screens.launch.Macro import MACRO_PORTRAIT_MAX_PX, MacroItem, MacroMenu, MacroSection, OpenMacroGui
from automaton_gui.screens.launch.MacroButton import TeamButton
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.stages.StageTeam import StageTeamsConfig, TeamOption


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def _NoNotify(message):
    return None


def _AllItems():
    return [item for section in FAKE_SECTIONS for item in section.items]


def test_ButtonGridMatchesSections(qapp):
    window = MacroMenu(FAKE_SECTIONS)
    items = _AllItems()
    assert len(window._buttons) == len(items)
    assert [b.text() for b in window._buttons] == [i.label for i in items]


@pytest.mark.parametrize(("signal", "run"), [("singleClicked", False), ("doubleClicked", True)])
def test_ClickChoosesAndDoubleClickRunsNow(qapp, signal, run):
    chosen = []
    window = MacroMenu(FAKE_SECTIONS, onChoose=lambda i, r: chosen.append((i, r)))
    getattr(window._buttons[0], signal).emit()
    assert chosen == [(_AllItems()[0].id, run)]


@pytest.mark.parametrize(("signal", "run"), [("singleClicked", False), ("doubleClicked", True)])
def test_OpenMacroGuiRepliesChosen(qapp, signal, run):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    getattr(window._buttons[1], signal).emit()
    item = _AllItems()[1]
    assert reply.replies == [("macro_chosen", {"id": item.id, "run": run})]


def test_DismissRepliesGuiClosed(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window.close()
    assert reply.replies == [("gui_closed", {"which": "macro"})]


def test_ChooseThenCloseDoesNotDoubleReport(qapp):
    reply = FakeReply()
    window = OpenMacroGui(reply, _NoNotify, sections=FAKE_SECTIONS)
    window._buttons[0].singleClicked.emit()
    window.close()
    assert reply.replies == [
        ("macro_chosen", {"id": _AllItems()[0].id, "run": False})
    ]


def test_RowsSpanTheFullWidth(qapp):
    items = [MacroItem(str(n), str(n)) for n in range(7)]
    window = MacroMenu([MacroSection("Rows", 3, items, [4, 3])])
    assert len(window._buttons) == 7
    grid = window._grids[0]
    spans = [grid.getItemPosition(i) for i in range(grid.count())]
    assert spans[:4] == [(0, c, 1, 3) for c in (0, 3, 6, 9)]
    assert spans[4:] == [(1, c, 1, 4) for c in (0, 4, 8)]


def test_EmptySectionHidesWithItsTitle(qapp):
    filled = [MacroItem("a", "a")]
    window = MacroMenu([MacroSection("One", 4, filled), MacroSection("Empty", 4, []), MacroSection("Two", 4, filled)])
    assert [box.isHidden() for box in window._sectionBoxes] == [False, True, False]


def test_SectionReappearsWhenRefreshedWithButtons(qapp):
    filled = [MacroItem("a", "a")]
    window = MacroMenu([MacroSection("One", 4, filled), MacroSection("Teams", 4, [])])
    window.SetSections([MacroSection("One", 4, filled), MacroSection("Teams", 4, filled)])
    assert not window._sectionBoxes[1].isHidden()


def test_DisabledItemShowsAsDisabledButton(qapp):
    items = [MacroItem("here", "Here", enabled=False), MacroItem("there", "There")]
    window = MacroMenu([MacroSection("Lobbies", 2, items)])
    assert [b.isEnabled() for b in window._buttons] == [False, True]


def test_NoteShowsOnlyWhenSet(qapp):
    item = [MacroItem("a", "a")]
    window = MacroMenu([MacroSection("Lobbies", 1, item, note="Currently in: Teyvat"), MacroSection("Places", 1, item)])
    assert [n.text() for n in window._notes] == ["Currently in: Teyvat", ""]
    assert [n.isHidden() for n in window._notes] == [False, True]


def test_NoteAndEnabledComeFromThePayload():
    from automaton_gui.runtime.Payloads import ParseMacroSections

    sections = ParseMacroSections({"sections": [{"title": "Lobbies", "columns": 3, "note": "Currently in: Teapot",
                                                 "items": [{"id": "teapot", "label": "Teapot", "enabled": False}]}]})
    assert sections[0].note == "Currently in: Teapot"
    assert not sections[0].items[0].enabled


def test_PortraitButtonCarriesTooltipAndFitsItsPortraits(qapp, tmp_path):
    portrait = tmp_path / "agent.png"
    image = QImage(60, 60, QImage.Format.Format_ARGB32)
    image.fill(0xFF808080)
    image.save(str(portrait))
    paths = (str(portrait),) * 3
    window = MacroMenu([MacroSection("Teams", 4, [MacroItem("t", "A-B-C", paths, "A - B - C")])])
    button = window._buttons[0]
    assert button.toolTip() == "A - B - C"
    assert button.width() > PortraitsWidth(3, 44)
    assert not button.grab().isNull()


def test_FewerTeamsPerRowGetBiggerPortraits(qapp, tmp_path):
    image = QImage(99, 99, QImage.Format.Format_ARGB32)
    image.fill(0xFF808080)
    image.save(str(tmp_path / "agent.png"))
    paths = (str(tmp_path / "agent.png"),) * 3

    def ButtonSize(teams):
        items = [MacroItem(str(index), "A-B-C", paths) for index in range(teams)]
        return MacroMenu([MacroSection("Teams", 4, items, rows=[teams])])._buttons[0].size()

    assert ButtonSize(2).height() > ButtonSize(4).height()
    assert 4 * ButtonSize(4).width() < MacroMenu.winWidth
    menu = MacroMenu([MacroSection("Teams", 4, [MacroItem(str(index), "A long team name " * 3, paths) for index in range(4)])])
    assert menu._buttons[0].size() == ButtonSize(4)


def test_FullMenuGrowsInsteadOfClippingPortraits(qapp, tmp_path):
    image = QImage(99, 99, QImage.Format.Format_ARGB32)
    image.fill(0xFF808080)
    image.save(str(tmp_path / "agent.png"))
    team = MacroItem("team", "A-B-C", (str(tmp_path / "agent.png"),) * 3)
    filler = MacroSection("Macros", 1, [MacroItem(str(index), "Macro") for index in range(10)])
    window = MacroMenu([filler, MacroSection("Teams", 2, [team, team])])
    window.show()
    qapp.processEvents()
    button = window._buttons[-1]
    assert button.height() >= MACRO_PORTRAIT_MAX_PX
    assert window.centralWidget().rect().contains(button.mapTo(window.centralWidget(), button.rect().bottomRight()))


def test_TeamWithoutArtShowsItsName(qapp):
    window = MacroMenu([MacroSection("Teams", 1, [MacroItem("team", "A-B-C", ("missing.png",))])])
    assert not isinstance(window._buttons[0], TeamButton)


def _MacroConfig(tmp_path):
    conf = tmp_path / "z.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accountsFile = tmp_path / "Accounts.ini"
    IniApply(accountsFile, {("Account0", "mail"): "a@x.com"})
    return FakeConfig(confFile=str(conf), accountsFile=str(accountsFile))


def test_PresetRowHiddenByDefault(qapp, tmp_path):
    window = MacroMenu(FAKE_SECTIONS, config=_MacroConfig(tmp_path))
    assert window._accountCombo is None


def test_PresetRowShownWhenRequested(qapp, tmp_path):
    window = MacroMenu(FAKE_SECTIONS, config=_MacroConfig(tmp_path), showPresetRow=True)
    assert window._accountCombo.currentData() == "Account0"
    assert window._presetButton is not None


ACCOUNTS = {"accounts": [{"slot": 0, "name": "One", "current": True}, {"slot": 4, "name": "Two"}]}


def _MenuWithSwitcherOpen(tmp_path):
    from PySide6.QtWidgets import QPushButton

    host = GuiHost(QApplication.instance(), lambda message: host.Handle(Message(message.type, ACCOUNTS), _NoReply))
    reply = FakeReply()
    host._OpenMacro = lambda message, reply: OpenMacroGui(
        reply, host._notify, FAKE_SECTIONS, config=_MacroConfig(tmp_path), showPresetRow=True)
    host._handlerMap = host._Handlers()
    host.Handle(Message("show_macro", {}), reply)
    menu = host._ShownMacroMenu()
    switcher = [button for button in menu.findChildren(QPushButton) if button.text() == "Account switcher"]
    switcher[0].click()
    return host, menu, reply


def _NoReply(kind, data):
    return None


def test_AccountSwitcherOpensOverTheMenu(qapp, tmp_path):
    host, menu, reply = _MenuWithSwitcherOpen(tmp_path)
    assert menu.isVisible()
    assert menu._accountSelect.isVisible()
    assert host.ShownWindowHwnd() == int(menu._accountSelect.effectiveWinId())
    assert reply.replies == []


def test_CancellingTheSwitcherLeavesTheMenuWaiting(qapp, tmp_path):
    _host, menu, reply = _MenuWithSwitcherOpen(tmp_path)
    menu._accountSelect.close()
    assert menu.isVisible()
    assert reply.replies == []
    menu._buttons[0].singleClicked.emit()
    assert reply.replies == [("macro_chosen", {"id": _AllItems()[0].id, "run": False})]


def test_TheSwitcherReopensAfterTheHostDeletedTheCancelledOne(qapp, tmp_path):
    from PySide6.QtCore import QCoreApplication, QEvent
    from PySide6.QtWidgets import QPushButton

    host, menu, _reply = _MenuWithSwitcherOpen(tmp_path)
    menu._accountSelect.close()
    host._Track(menu)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    switcher = [button for button in menu.findChildren(QPushButton) if button.text() == "Account switcher"]
    switcher[0].click()
    assert menu._accountSelect.isVisible()


def test_PickingAnAccountClosesBothAndRepliesItsSlot(qapp, tmp_path):
    _host, menu, reply = _MenuWithSwitcherOpen(tmp_path)
    menu._accountSelect.findChildren(AccountButton)[1].click()
    assert not menu._accountSelect.isVisible()
    assert not menu.isVisible()
    assert reply.replies == [("account_chosen", {"slot": 4})]


def test_EmergencyStopClosesTheMenuAndItsSwitcher(qapp, tmp_path):
    host, menu, reply = _MenuWithSwitcherOpen(tmp_path)
    switcher = menu._accountSelect
    host.Handle(Message("close_windows", {}), _NoReply)
    assert not switcher.isVisible()
    assert not menu.isVisible()
    assert reply.replies == [("gui_closed", {"which": "macro"})]


def test_AccountSettingsSavedFromTheSwitcherRefreshItAndTheMenu(qapp, tmp_path, monkeypatch):
    host, menu, _reply = _MenuWithSwitcherOpen(tmp_path)
    switcher = menu._accountSelect
    asked = []
    monkeypatch.setattr(menu, "_onRefresh", lambda: asked.append("sections"))
    switcher._OpenSettings("Account0")
    [editor] = switcher._configEditors
    editor._controls["Account0.AccountName"].setText("Renamed")
    monkeypatch.setitem(ACCOUNTS, "accounts", [{"slot": 0, "name": "Renamed", "current": True}])
    editor.Save()
    cards = switcher.centralWidget().findChildren(AccountButton)
    assert [card.accessibleName() for card in cards] == ["Renamed"]
    assert menu._accountSelect is switcher
    assert asked == ["sections"]
    assert menu._accountCombo.currentText() == "Renamed"
    host.Handle(Message("close_windows", {}), _NoReply)


def test_AccountSwitcherButtonCanBeLeftOut(qapp, tmp_path):
    from PySide6.QtWidgets import QPushButton

    window = MacroMenu(FAKE_SECTIONS, config=_MacroConfig(tmp_path), showPresetRow=True, showAccountSwitcher=False)
    assert "Account switcher" not in [button.text() for button in window.findChildren(QPushButton)]
    assert window._presetButton is not None


TEAMS = (
    TeamOption(1, "Alpha", enabledKey="HasAlpha"),
    TeamOption(2, "Beta", enabledKey="HasBeta"),
    TeamOption(3, "Gamma", enabledKey="HasGamma"),
)


def _TeamConfig(tmp_path, **account):
    cfg = _MacroConfig(tmp_path)
    cfg.stageTeams = StageTeamsConfig(allTeams=TEAMS, defaultKey="DefaultTeam")
    IniApply(cfg.accountsFile, {("Account0", key): value for key, value in account.items()})
    return cfg


def _ComboLabels(window):
    combo = window._defaultTeamCombo
    return [combo.itemText(i) for i in range(combo.count())]


def test_DefaultTeamRowHiddenWithoutStageTeams(qapp, tmp_path):
    window = MacroMenu(FAKE_SECTIONS, config=_MacroConfig(tmp_path), showPresetRow=True)
    assert window._defaultTeamCombo is None


def test_DefaultTeamRowListsOnlyEnabledTeams(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, HasBeta=0, HasGamma=1, DefaultTeam=3)
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True)
    assert _ComboLabels(window) == ["Alpha", "Gamma"]
    assert window._defaultTeamCombo.currentData() == 3


def test_DefaultTeamBlankWhenSavedTeamNotEnabled(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, HasBeta=0, DefaultTeam=2)
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True)
    assert window._defaultTeamCombo.currentIndex() == -1


def test_DefaultTeamPickWritesTheAccountKey(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, HasBeta=1)
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True)
    window._defaultTeamCombo.setCurrentIndex(1)
    assert IniRead(cfg.accountsFile, "Account0", "DefaultTeam") == "2"


def test_DefaultTeamReloadsOnAccountChange(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, DefaultTeam=1)
    IniApply(cfg.accountsFile, {("Account1", "mail"): "[EMAIL]", ("Account1", "HasBeta"): 1, ("Account1", "DefaultTeam"): 2})
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True)
    window._accountCombo.setCurrentIndex(window._accountCombo.findData("Account1"))
    assert _ComboLabels(window) == ["Beta"]
    assert window._defaultTeamCombo.currentData() == 2


def _RefreshCountingMenu(cfg):
    refreshes = []
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True, onRefresh=lambda: refreshes.append(1))
    return window, refreshes


def test_AccountPickAsksForThatAccountsButtons(qapp, tmp_path):
    cfg = _MacroConfig(tmp_path)
    IniApply(cfg.accountsFile, {("Account1", "mail"): "b@x.com"})
    window, refreshes = _RefreshCountingMenu(cfg)
    window._accountCombo.setCurrentIndex(window._accountCombo.findData("Account1"))
    assert refreshes == [1]


def test_AccountAddedWhileOpenShowsUpOnSync(qapp, tmp_path):
    cfg = _MacroConfig(tmp_path)
    window, refreshes = _RefreshCountingMenu(cfg)
    IniApply(cfg.accountsFile, {("Account1", "mail"): "b@x.com"})
    window._SyncAccountCombo()
    assert window._accountCombo.findData("Account1") >= 0
    assert window._accountCombo.currentData() == "Account0"
    assert refreshes == []


def test_AccountSwitchedElsewhereReselectsAndRefreshes(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, DefaultTeam=1)
    IniApply(cfg.accountsFile, {("Account1", "mail"): "b@x.com", ("Account1", "HasBeta"): 1, ("Account1", "DefaultTeam"): 2})
    window, refreshes = _RefreshCountingMenu(cfg)
    IniApply(cfg.confFile, {("General", "activeAccount"): "1"})
    window._SyncAccountCombo()
    assert window._accountCombo.currentData() == "Account1"
    assert window._defaultTeamCombo.currentData() == 2
    assert refreshes == [1]


def _ChoosingMenu(cfg):
    chosen = []
    window = MacroMenu(FAKE_SECTIONS, onChoose=lambda macroId, run: chosen.append(macroId), config=cfg,
                       showPresetRow=True)
    return window, chosen


def test_MacroWaitsForADefaultTeamWhenItIsBlank(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=1, DefaultTeam=2)
    window, chosen = _ChoosingMenu(cfg)
    window._Pick("m", False)
    assert chosen == []
    window._defaultTeamCombo.hidePopup()
    window._defaultTeamCombo.setCurrentIndex(0)
    window._Pick("m", False)
    assert chosen == ["m"]


def test_MacroRunsWithoutADefaultWhenNoTeamIsEnabled(qapp, tmp_path):
    window, chosen = _ChoosingMenu(_TeamConfig(tmp_path, HasAlpha=0))
    window._Pick("m", False)
    assert chosen == ["m"]


def test_DefaultTeamDisabledWhenNoTeamEnabled(qapp, tmp_path):
    cfg = _TeamConfig(tmp_path, HasAlpha=0)
    window = MacroMenu(FAKE_SECTIONS, config=cfg, showPresetRow=True)
    assert not window._defaultTeamCombo.isEnabled()
    assert _ComboLabels(window) == ["No team enabled"]
