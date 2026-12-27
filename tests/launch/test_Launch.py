import pytest
from PySide6.QtCore import QEvent

from automaton_gui.preview.Fakes import FAKE_OPTIONS, FAKE_STAGES, FAKE_TEAMS, FAKE_TYPES, FakeConfig
from automaton_gui.runtime.Game import PRESET_SKIP_KEY, PRESET_STAGE_KEY, PRESET_TYPE_KEY
from automaton_gui.runtime.Payloads import ParseLaunchOptions
from automaton_gui.screens.launch import PresetRow
from automaton_gui.screens.launch.Launch import LaunchGUI, LaunchItem, OpenLaunchGui
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.theme.Stylesheet import NOT_WORKING_RED


class FakeReply:
    def __init__(self):
        self.replies = []

    def __call__(self, kind, data):
        self.replies.append((kind, data))


def test_ButtonGridMatchesOptions(qapp):
    window = LaunchGUI(FAKE_OPTIONS)
    assert len(window._buttons) == len(FAKE_OPTIONS)
    assert [b.text() for b in window._buttons] == [o.label for o in FAKE_OPTIONS]
    assert window._buttons[0].toolTip() == FAKE_OPTIONS[0].tip


def test_BadgeIsPaintedNotAddedToTheLabel(qapp):
    window = LaunchGUI([LaunchItem("farm", "Full farm", preset=True, badge="x3"), LaunchItem("open", "Open")])
    assert [b.text() for b in window._buttons] == ["Full farm", "Open"]
    assert window._buttons[0]._badge == "x3"
    assert window._buttons[1]._badge == ""


def test_OnlyTheModesSentAsNotWorkingAreRed(qapp):
    options, _ = ParseLaunchOptions({"options": [
        {"id": "open", "label": "Open"}, {"id": "farm", "label": "Farm", "notWorking": 1}]})
    window = LaunchGUI(options)
    assert [button._PlainEdge() == NOT_WORKING_RED for button in window._buttons] == [False, True]


def test_ClickingAModeButtonSelectsThatMode(qapp):
    picked = []
    window = LaunchGUI(FAKE_OPTIONS, onSelect=picked.append)
    window._buttons[3].click()
    assert picked == [FAKE_OPTIONS[3].id]


def test_TeamPreselectAndChange(qapp):
    changed = []
    window = LaunchGUI(
        FAKE_OPTIONS,
        FAKE_TEAMS,
        currentTeam=2,
        onTeamChange=changed.append,
    )
    assert window._teamCombo is not None
    assert window._teamCombo.currentData() == 2
    window._teamCombo.setCurrentIndex(2)
    assert changed == [FAKE_TEAMS[2].id]


def test_NoTeamDropdownWhenEmpty(qapp):
    window = LaunchGUI(FAKE_OPTIONS)
    assert window._teamCombo is None


def test_OpenLaunchGuiRepliesSelected(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window._buttons[5].click()
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[5].id})]


def test_DismissRepliesCancelled(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window.close()
    assert reply.replies == [("cancelled", {})]


def test_SelectThenCloseDoesNotCancel(qapp):
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS)
    window._buttons[0].click()
    window.close()
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[0].id})]


@pytest.mark.parametrize("changeTo", [None, 2])
def test_ReplyCarriesTheTeam(qapp, changeTo):
    reply = FakeReply()
    window = OpenLaunchGui(
        reply,
        options=FAKE_OPTIONS,
        teams=FAKE_TEAMS,
        currentTeam=FAKE_TEAMS[1 if changeTo is None else 0].id,
    )
    if changeTo is not None:
        window._teamCombo.setCurrentIndex(changeTo)
    window._buttons[0].click()
    expected = FAKE_TEAMS[1 if changeTo is None else changeTo].id
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[0].id, "team": expected})]


# ---- preset shortcuts row (account / auto-farm stage / skip toggle) -----------
# None of this goes over the bridge - it writes Accounts.ini / the conf
# directly, in-process, the same as every other config editor.
def _AccountSetup(tmp_path, accounts):
    conf = tmp_path / "z.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accountsFile = tmp_path / "Accounts.ini"
    updates = {}
    for section, keys in accounts.items():
        for key, val in keys.items():
            updates[(section, key)] = val
    IniApply(accountsFile, updates)
    return FakeConfig(confFile=str(conf), accountsFile=str(accountsFile))


def test_PresetRowAbsentWithoutAccountsFile(qapp):
    window = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(accountsFile=""))
    assert window._accountCombo is None


def test_PresetRowListsAccountsAndPreselectsActive(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {
        "Account0": {"mail": "a@x.com"},
        "Account1": {"mail": "b@x.com", "AccountName": "Belle"},
    })
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    combo = window._accountCombo
    assert [combo.itemText(i) for i in range(combo.count())] == ["a@x.com", "Belle"]
    assert combo.currentData() == "Account0"


def test_MissingActiveAccountAdoptsTheOneShown(qapp, tmp_path):
    # conf said 8, the combo showed Account0 with Skip picker on, AHK still asked as account 8
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a", PRESET_SKIP_KEY: "1"}})
    IniApply(cfg.confFile, {("General", "activeAccount"): "8"})

    window = LaunchGUI(FAKE_OPTIONS, config=cfg)

    assert window._accountCombo.currentData() == "Account0"
    assert IniRead(cfg.confFile, "General", "activeAccount") == "0"


def test_ExistingActiveAccountIsLeftAlone(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}})
    IniApply(cfg.confFile, {("General", "activeAccount"): "1"})

    window = LaunchGUI(FAKE_OPTIONS, config=cfg)

    assert window._accountCombo.currentData() == "Account1"
    assert IniRead(cfg.confFile, "General", "activeAccount") == "1"


def test_RenamingAnAccountUpdatesTheComboWithoutReopening(qapp, tmp_path):
    # the bug: item text was a build-time snapshot, so a rename in Account
    # settings only showed up after the launch window was reopened
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a@x.com"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    IniApply(cfg.accountsFile, {("Account0", "AccountName"): "Belle"})

    window._RefreshPresetRow()

    assert window._accountCombo.itemText(0) == "Belle"


def test_SwitchingAccountWritesActiveAccountAndRefreshesSkip(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {
        "Account0": {"mail": "a"},
        "Account1": {"mail": "b", PRESET_SKIP_KEY: "1"},
    })
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    window._accountCombo.setCurrentIndex(1)
    assert IniRead(cfg.confFile, "General", "activeAccount") == "1"
    assert window._skipCheck.isChecked()


def test_SkipToggleWritesTheSelectedAccountsKey(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    window._skipCheck.setChecked(True)
    assert IniRead(cfg.accountsFile, "Account0", PRESET_SKIP_KEY) == "1"


def test_PresetButtonShowsConfiguredStage(qapp, tmp_path):
    typeID = FAKE_TYPES[0].id
    stage = FAKE_STAGES[typeID][0]
    cfg = _AccountSetup(tmp_path, {
        "Account0": {"mail": "a", PRESET_TYPE_KEY: str(typeID), PRESET_STAGE_KEY: str(stage.id)},
    })
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    # the button text may be elided to fit; the tooltip always carries the
    # full, un-elided name
    assert window._presetButton.toolTip() == stage.name


def test_PresetButtonShowsNotSetWhenUnconfigured(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    assert "not set" in window._presetButton.text()


def test_ChangeButtonOpensPickerAndWritesThePick(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    window._OpenPresetPicker()
    picker = window._presetPicker
    pickedType = FAKE_TYPES[1].id
    pickedStage = FAKE_STAGES[pickedType][0]
    picker._SelectTypeById(pickedType)
    picker._SelectStageById(pickedStage.id)
    picker._Confirm()

    assert IniRead(cfg.accountsFile, "Account0", PRESET_TYPE_KEY) == str(pickedType)
    assert IniRead(cfg.accountsFile, "Account0", PRESET_STAGE_KEY) == str(pickedStage.id)
    assert window._presetButton.toolTip() == pickedStage.name


def test_PresetButtonPickerSaysSelectStageNotStartCombat(qapp, tmp_path):
    # The "Preset stage" button only SAVES a pick for later - it is not about
    # to run anything, so "Start Combat" / "Spends all available battery"
    # would both be false claims here (unlike the inline pick-then-launch
    # flow from clicking a preset launch mode, which keeps that wording).
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    window._OpenPresetPicker()
    picker = window._presetPicker
    assert picker._start.text() == "Select stage"
    assert picker._presetNote.isHidden()


def test_DismissingThePickerWritesNothing(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    window._OpenPresetPicker()
    window._presetPicker.close()
    assert IniRead(cfg.accountsFile, "Account0", PRESET_TYPE_KEY, "0") == "0"


def test_PresetRowNeverSendsABridgeMessage(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}, "Account1": {"mail": "b"}})
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)
    window._accountCombo.setCurrentIndex(1)
    window._skipCheck.setChecked(True)
    window._OpenPresetPicker()
    window._presetPicker._SelectTypeById(FAKE_TYPES[0].id)
    window._presetPicker._SelectStageById(FAKE_STAGES[FAKE_TYPES[0].id][0].id)
    window._presetPicker._Confirm()
    assert reply.replies == []


@pytest.mark.parametrize("active", [True, False])
def test_ActivationRefreshesPresetRowOnlyWhenActive(qapp, tmp_path, monkeypatch, active):
    # Belt-and-suspenders for staleness: regardless of which write path
    # touched Accounts.ini (Account settings' own Save, some other window),
    # the row re-syncs the moment this window becomes active again.
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    window = LaunchGUI(FAKE_OPTIONS, config=cfg)
    calls = []
    window._RefreshPresetRow = lambda: calls.append(True)
    monkeypatch.setattr(type(window), "isActiveWindow", lambda self: active)

    window.changeEvent(QEvent(QEvent.Type.ActivationChange))

    assert calls == ([True] if active else [])


# ---- preset-mode click: pick the stage in-process, THEN close and reply ------
# FAKE_OPTIONS[3] (id 4) and [6] (id 7) are the two preset=True items.
def test_PresetModeClickOpensPickerWithoutClosingOrReplying(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)

    window._buttons[3].click()

    assert window._presetPicker is not None
    assert reply.replies == []
    assert window._confirmed is False


def test_CancellingTheInlinePickerLeavesTheMenuUntouched(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)

    window._buttons[3].click()
    window._presetPicker.close()

    assert reply.replies == []
    assert window._confirmed is False
    assert IniRead(cfg.confFile, "General", "localStageChosen", "0") == "0"


def test_ConfirmingTheInlinePickerWritesStageClosesAndReplies(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)

    window._buttons[3].click()
    picker = window._presetPicker
    pickedType = FAKE_TYPES[0].id
    pickedStage = FAKE_STAGES[pickedType][0]
    picker._SelectTypeById(pickedType)
    picker._SelectStageById(pickedStage.id)
    picker._Confirm()

    assert IniRead(cfg.accountsFile, "Account0", PRESET_TYPE_KEY) == str(pickedType)
    assert IniRead(cfg.accountsFile, "Account0", PRESET_STAGE_KEY) == str(pickedStage.id)
    assert IniRead(cfg.confFile, "General", "localStageChosen") == "1"
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[3].id})]


def test_PresetModeClickSkipsThePickerWhenSkipAndConfigured(qapp, tmp_path):
    pickedType = FAKE_TYPES[0].id
    pickedStage = FAKE_STAGES[pickedType][0]
    cfg = _AccountSetup(tmp_path, {
        "Account0": {
            "mail": "a",
            PRESET_TYPE_KEY: str(pickedType),
            PRESET_STAGE_KEY: str(pickedStage.id),
            PRESET_SKIP_KEY: "1",
        }
    })
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)

    window._buttons[3].click()

    assert window._presetPicker is None
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[3].id})]


def test_NonPresetModeClickIsUnaffectedByARealConfig(qapp, tmp_path):
    cfg = _AccountSetup(tmp_path, {"Account0": {"mail": "a"}})
    reply = FakeReply()
    window = OpenLaunchGui(reply, options=FAKE_OPTIONS, config=cfg)

    window._buttons[0].click()

    assert window._presetPicker is None
    assert reply.replies == [("launch_selected", {"mode": FAKE_OPTIONS[0].id})]


def test_AccountRowHasNoStagePickerWithoutPresetKeys(qapp, tmp_path, monkeypatch):
    for key in ("PRESET_SKIP_KEY", "PRESET_TYPE_KEY", "PRESET_STAGE_KEY"):
        monkeypatch.setattr(PresetRow, key, "")
    conf = tmp_path / "g.conf"
    IniApply(conf, {("General", "activeAccount"): "0"})
    accounts = tmp_path / "Accounts.ini"
    IniApply(accounts, {("Account0", "mail"): "a@example.com", ("Account1", "mail"): "b@example.com"})
    window = LaunchGUI(FAKE_OPTIONS, config=FakeConfig(confFile=str(conf), accountsFile=str(accounts)))
    assert window._accountCombo.count() == 2
    assert window._presetButton is None
    assert window._skipCheck is None
    window._accountCombo.setCurrentIndex(1)
    assert window._accountCombo.currentData() == "Account1"
