

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead
from automaton_gui.screens.settings.schema.SettingsSchema import (
    BoolSetting,
    ChoiceSetting,
    HotkeySetting,
    NumberSetting,
    PasswordSetting,
    SettingSection,
    Tab,
    TextSetting,
)


def _Schema():
    return [
        SettingSection(
            "General",
            ChoiceSetting("log_level", "Log level", ["DEBUG", "INFO", "WARN"], default="INFO"),
            ChoiceSetting("end_screen", "End screen", [(0, "Bag"), (1, "Events")], default=0),
            BoolSetting("ignore_locks", "Ignore locks", default=0),
            NumberSetting("retry", "Retry", default=3, min=0, max=99),
            TextSetting("title", "Title", default="ZZZ"),
        ),
        SettingSection(
            "Account",
            ChoiceSetting("region", "Region", [("eu", "EU"), ("na", "NA")], default="", required=True),
            PasswordSetting("password", "Password"),
        ),
    ]


def _Editor(tmp_path, **kwargs):
    return IniEditor(tmp_path / "test.conf", _Schema(), **kwargs)


# ---- rendering ----
def _TabbedEditor(tmp_path):
    general, account = _Schema()
    return IniEditor(tmp_path / "test.conf", [Tab("First", general), Tab("Second", account)])


def test_SaveWritesEveryTab(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    editor = _TabbedEditor(tmp_path)
    editor._controls["General.title"].setText("Edited")
    editor._controls["Account.region"].setCurrentIndex(1)
    editor.Save()
    assert IniRead(conf, "General", "title") == "Edited"
    assert IniRead(conf, "Account", "region") == "na"


# ---- loading ----
def test_DefaultsFillWhenFileMissing(qapp, tmp_path):
    editor = _Editor(tmp_path)
    assert editor._controls["General.title"].text() == "ZZZ"
    assert editor._controls["General.retry"].value() == 3
    assert editor._controls["General.log_level"].currentText() == "INFO"


def test_FileValueWinsOverDefault(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(b"[General]\r\ntitle=Custom\r\nretry=7\r\n")
    editor = IniEditor(conf, _Schema())
    assert editor._controls["General.title"].text() == "Custom"
    assert editor._controls["General.retry"].value() == 7


# ---- round-trip ----
def test_RoundTripWritesValues(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    editor = _Editor(tmp_path)
    editor._controls["General.title"].setText("Edited")
    editor._controls["General.retry"].setValue(11)
    editor._controls["General.ignore_locks"].setChecked(True)
    editor._controls["Account.region"].setCurrentIndex(1)  # na
    editor.Save()

    assert IniRead(conf, "General", "title") == "Edited"
    assert IniRead(conf, "General", "retry") == "11"
    assert IniRead(conf, "General", "ignore_locks") == "1"
    assert IniRead(conf, "Account", "region") == "na"


def test_ChoiceValueLabelPairsStoreValueNotLabel(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    editor = _Editor(tmp_path)
    editor._controls["Account.region"].setCurrentIndex(0)
    editor._controls["General.end_screen"].setCurrentIndex(1)  # value 1, label "Events"
    editor.Save()
    assert IniRead(conf, "General", "end_screen") == "1"


def test_SavePreservesUnrelatedContent(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(
        b"[General]\r\ntitle=Old\r\nkeep_me=yes\r\n\r\n[Other]\r\nfoo=bar\r\n"
    )
    editor = IniEditor(conf, _Schema())
    editor._controls["Account.region"].setCurrentIndex(0)
    editor._controls["General.title"].setText("New")
    editor.Save()

    text = conf.read_text(encoding="utf-8")
    assert "title=New" in text
    assert "keep_me=yes" in text
    assert "[Other]" in text
    assert "foo=bar" in text


def test_WrittenFileHasNoBom(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    editor = _Editor(tmp_path)
    editor._controls["Account.region"].setCurrentIndex(0)
    editor.Save()
    raw = conf.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "region=" in raw.decode("utf-8")


# ---- dirty tracking ----
def test_CleanThenDirty(qapp, tmp_path):
    editor = _Editor(tmp_path)
    assert not editor.IsDirty()
    editor._controls["General.title"].setText("changed")
    assert editor.IsDirty()
    editor._controls["General.title"].setText("ZZZ")
    assert not editor.IsDirty()


# ---- required gating ----
def test_RequiredChoiceBlocksSave(qapp, tmp_path):
    editor = _Editor(tmp_path)
    assert editor._MissingRequired() == ["Account.region"]
    assert not editor._saveBtn.isEnabled()
    assert not editor.Save()  # blocked
    assert editor._errors["Account.region"].text() == "Required field"
    assert not editor._errors["Account.region"].isHidden()
    editor._controls["Account.region"].setCurrentIndex(0)
    assert editor._errors["Account.region"].isHidden()
    assert editor._MissingRequired() == []
    assert editor._saveBtn.isEnabled()


def test_UnmatchedChoiceShowsPlaceholder(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(b"[General]\r\nlog_level=GARBAGE\r\n")
    editor = IniEditor(conf, _Schema())
    assert editor._controls["General.log_level"].currentIndex() == -1


def test_UntouchedUnmatchedChoiceSavesOriginal(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(b"[General]\r\nlog_level=GARBAGE\r\n")
    editor = IniEditor(conf, _Schema())
    editor._controls["Account.region"].setCurrentIndex(0)
    editor.Save()
    assert IniRead(conf, "General", "log_level") == "GARBAGE"


# ---- dependent dropdowns ----
def test_DependentDropdownUpdatesViaOnChange(qapp, tmp_path):
    def OnType(editor, section, value):
        if value == "fruit":
            editor.SetChoices(f"{section}.item", ["apple", "pear"])
        else:
            editor.SetChoices(f"{section}.item", ["carrot", "leek"])

    schema = [
        SettingSection(
            "Dep",
            ChoiceSetting("kind", "Kind", ["fruit", "veg"], default="fruit", onChange=OnType),
            ChoiceSetting("item", "Item", ["apple", "pear"], default="apple"),
        )
    ]
    editor = IniEditor(tmp_path / "d.conf", schema)
    editor._controls["Dep.kind"].setCurrentIndex(1)  # veg
    items = [editor._controls["Dep.item"].itemText(i) for i in range(editor._controls["Dep.item"].count())]
    assert items == ["carrot", "leek"]


# ---- save / cancel callbacks ----
def _SavingEditor(tmp_path, saves):
    schema = [
        SettingSection(
            "General",
            TextSetting("title", "Title", default="ZZZ"),
            HotkeySetting("MenuHK", "Menu", default="F1"),
        )
    ]
    return IniEditor(tmp_path / "r.conf", schema, onSave=lambda: saves.append(True))


def test_AHotkeyChangeIsAPlainSave(qapp, tmp_path):
    saves = []
    editor = _SavingEditor(tmp_path, saves)
    editor._controls["General.MenuHK"].SetValue("F2")
    assert editor._saveBtn.text() == "Save"
    editor.Save()
    assert saves == [True]
    assert IniRead(tmp_path / "r.conf", "General", "MenuHK", "") == "~F2"


def test_CancelReportsOnCancel(qapp, tmp_path):
    cancelled = []
    editor = _Editor(tmp_path, onCancel=lambda: cancelled.append(True))
    editor.close()  # clean, no prompt
    assert cancelled == [True]


def test_DirtyCancelDeclinedVetoesClose(qapp, tmp_path):
    editor = _Editor(tmp_path)
    editor._controls["General.title"].setText("changed")
    editor._ConfirmDiscard = lambda: False
    assert editor.OnClose() is True  # veto


def test_SaveDoesNotFireCancel(qapp, tmp_path):
    cancelled = []
    editor = _Editor(tmp_path, onCancel=lambda: cancelled.append(True))
    editor._controls["Account.region"].setCurrentIndex(0)
    editor.Save()
    assert cancelled == []


# ---- transient ----
def test_TransientLoadsDefaultAndIsNotWritten(qapp, tmp_path):
    conf = tmp_path / "t.conf"
    schema = [
        SettingSection(
            "S",
            TextSetting("persisted", "P", default="real"),
            TextSetting("ephemeral", "E", default="memory", transient=True),
        )
    ]
    editor = IniEditor(conf, schema)
    assert editor._controls["S.ephemeral"].text() == "memory"
    editor._controls["S.persisted"].setText("edited")
    editor._controls["S.ephemeral"].setText("changed too")
    editor.Save()
    assert IniRead(conf, "S", "persisted") == "edited"
    assert IniRead(conf, "S", "ephemeral", "ABSENT") == "ABSENT"


# ---- only the changed keys are written ----
def test_SaveLeavesKeysChangedElsewhereAlone(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(b"[General]\r\ntitle=Old\r\nretry=3\r\n")
    editor = IniEditor(conf, _Schema())
    # another writer (the launch window's account combo) changes a key while the editor is open
    IniApply(conf, {("General", "retry"): 9})
    editor._controls["Account.region"].setCurrentIndex(0)
    editor.Save()
    assert IniRead(conf, "General", "retry") == "9"
    assert IniRead(conf, "Account", "region") == "eu"


def test_UntouchedDefaultsAreNotWritten(qapp, tmp_path):
    conf = tmp_path / "test.conf"
    conf.write_bytes(b"[Other]\r\nfoo=bar\r\n")
    editor = IniEditor(conf, _Schema())
    editor._controls["Account.region"].setCurrentIndex(0)
    editor.Save()
    assert IniRead(conf, "General", "title", "ABSENT") == "ABSENT"


# ---- schema rules ----
def _RulesEditor(tmp_path):
    schema = [
        SettingSection(
            "R",
            BoolSetting("locked", "Locked", default=1),
            NumberSetting("runs", "Runs", default=1, disabledBy="locked"),
            TextSetting("path", "Path"),
            BoolSetting("use_path", "Use path", shownBy="path"),
        )
    ]
    return IniEditor(tmp_path / "rules.conf", schema)


def test_DisabledByGreysTheRowWhileChecked(qapp, tmp_path):
    editor = _RulesEditor(tmp_path)
    assert not editor._controls["R.runs"].isEnabled()
    editor._controls["R.locked"].setChecked(False)
    assert editor._controls["R.runs"].isEnabled()


def test_ShownByHidesTheRowWhileEmpty(qapp, tmp_path):
    editor = _RulesEditor(tmp_path)
    assert editor._controls["R.use_path"].isHidden()
    editor._controls["R.path"].setText("path/to/game.exe")
    assert not editor._controls["R.use_path"].isHidden()


def test_AnUnfinishedSettingHasItsLabelMarked(qapp, tmp_path):
    editor = IniEditor(tmp_path / "red.conf", [SettingSection(
        "R", HotkeySetting("DoneHK", "Done"), HotkeySetting("OpenHK", "Open", notWorking=True))])
    assert [editor._rowWidgets[f"R.{key}"][0].property("notWorking") for key in ("DoneHK", "OpenHK")] == [False, True]


# ---- ini IO directly ----
def test_IniReadIsCaseInsensitive(tmp_path):
    conf = tmp_path / "c.conf"
    conf.write_bytes(b"[Section]\r\nKey=Value\r\n")
    assert IniRead(conf, "section", "key") == "Value"
