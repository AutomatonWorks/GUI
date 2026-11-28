from automaton_gui.Inischema import (
    DeleteKey,
    IniFile,
    Key,
    MapValue,
    Parse,
    Section,
    Update,
)

SCHEMA = IniFile(
    version=2,
    header="### header ###",
    sections=[
        Section("General", [Key("path", "", "Where it is"), Key("mode", 0), Key("flag", True)]),
        Section("Account", [Key("mail", ""), Key("coffee", 80)], repeated=True),
        Section("Dev", free=True),
    ],
    migrations={2: [MapValue("General", "mode", {"6": "7"}), DeleteKey("General", "old")]},
)


def _Write(path, text):
    path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))


def test_MissingFileIsWrittenFromTheSchema(tmp_path):
    path = tmp_path / "App.conf"
    assert Update(SCHEMA, path, "App") == "Created App.conf"
    data = Parse(path.read_text(encoding="utf-8"))
    assert (data.Get("General", "path"), data.Get("General", "mode"), data.Get("General", "flag")) == ("", "0", "1")
    assert Update(SCHEMA, path, "App") == ""


def test_OldFileIsMigratedAndKeepsEveryValue(tmp_path):
    path = tmp_path / "App.conf"
    _Write(path, "[general]\nPATH=path\\to\\game.exe\nmode=6\nold=x\nmine=kept\n[Dev]\nconsole=8\n"
                 "[Account0]\nmail=a@b\n[Account8]\ncoffee=60\n[Leftover]\nk=v\n")
    message = Update(SCHEMA, path, "App")
    assert "version 0 to 2" in message and (tmp_path / "App.conf.bak").exists()
    text = path.read_bytes().decode("utf-8")
    assert not text.startswith("\ufeff") and "\n" not in text.replace("\r\n", "")
    data = Parse(text)
    assert data.Get("General", "path") == "path\\to\\game.exe"
    assert data.Get("General", "mode") == "7"
    assert data.Get("General", "old") is None
    assert data.Get("General", "mine") == "kept"
    assert data.Get("General", "flag") == "1"
    assert data.Get("Dev", "console") == "8"
    assert data.Get("Account0", "mail") == "a@b" and data.Get("Account0", "coffee") is None
    assert data.Get("Account8", "mail") is None
    assert data.Get("Leftover", "k") == "v"
    assert "# Where it is" in text
    assert Update(SCHEMA, path, "App") == ""


def test_NewerFileIsLeftAlone(tmp_path):
    path = tmp_path / "App.conf"
    _Write(path, "[General]\nmode=3\n[Meta]\nversion=9\n")
    assert "newer version" in Update(SCHEMA, path, "App")
    assert Parse(path.read_text(encoding="utf-8")).Get("General", "mode") == "3"


def _WithPathComment(comment):
    return IniFile(version=2, header="### header ###", sections=[
        Section("General", ["# Paths", Key("path", "", comment), Key("mode", 0)]),
        Section("Account", [Key("mail", ""), Key("coffee", 80)], repeated=True),
    ])


def test_EditedSchemaCommentReplacesTheOldOne(tmp_path):
    path = tmp_path / "App.conf"
    Update(_WithPathComment("Where it is"), path, "App")
    Update(_WithPathComment("Where the game is"), path, "App")
    Update(_WithPathComment("Full path to the game"), path, "App")
    text = path.read_bytes().decode("utf-8")
    assert "# Full path to the game" in text
    assert "Where it is" not in text and "Where the game is" not in text
    assert text.count("# Paths") == 1


def test_UserNotesAboveUncommentedKeysSurviveARewrite(tmp_path):
    path = tmp_path / "App.conf"
    _Write(path, "[General]\n# Paths\n# Where it is\npath=x\n# my note\nmode=1\n"
                 "[Account0]\n# uid 123\nmail=a@b\n[Meta]\nversion=2\n")
    Update(_WithPathComment("Where the game is"), path, "App")
    text = path.read_bytes().decode("utf-8")
    assert text.count("# my note") == 1 and text.count("# uid 123") == 1
    assert "Where it is" not in text
