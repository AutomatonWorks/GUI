import base64

from automaton_gui.config import Secrets
from automaton_gui.config.Inischema import IniFile, Key, Section, Update
from automaton_gui.screens.accounts.AccountManager import AccountManagerEditor
from automaton_gui.screens.settings.schema.IniFile import IniApply, IniRead

SCHEMA = IniFile(sections=[
    Section("Account", [Key("mail", ""), Key("passwd", "", secret=True)], repeated=True),
])


def _Write(path, text):
    path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))


def test_ProtectedPasswordRevealsBack():
    stored = Secrets.Protect("hunter2 ñ")
    assert Secrets.IsProtected(stored)
    assert "hunter2" not in stored
    assert Secrets.Reveal(stored) == "hunter2 ñ"


def test_EmptyPasswordStaysEmpty():
    assert Secrets.Protect("") == ""
    assert Secrets.Reveal("") == ""


def test_PlainValueTypedByHandStillWorks():
    assert Secrets.Reveal("hunter2") == "hunter2"


def test_PasswordFromAnotherUserRevealsEmpty():
    foreign = Secrets.PREFIX + base64.b64encode(b"not a blob of this user").decode("ascii")
    assert Secrets.Reveal(foreign) == ""
    assert Secrets.Reveal(Secrets.PREFIX + "!!not base64") == ""


def test_StartupEncryptsPlainPasswordsAndTheBackupHasNone(tmp_path):
    f = tmp_path / "Accounts.ini"
    _Write(f, "[Account0]\nmail=a@b.c\npasswd=hunter2\n[Account1]\nmail=d@e.f\npasswd=\n")
    Update(SCHEMA, f, "App")
    stored = IniRead(f, "Account0", "passwd")
    assert Secrets.IsProtected(stored)
    assert Secrets.Reveal(stored) == "hunter2"
    assert IniRead(f, "Account0", "mail") == "a@b.c"
    assert IniRead(f, "Account1", "passwd") == ""
    assert "hunter2" not in f.read_text(encoding="utf-8")
    assert "hunter2" not in (tmp_path / "Accounts.ini.bak").read_text(encoding="utf-8")


def test_UpToDateFileWithProtectedPasswordIsLeftAlone(tmp_path):
    f = tmp_path / "Accounts.ini"
    _Write(f, "[Account0]\nmail=a@b.c\npasswd=hunter2\n")
    Update(SCHEMA, f, "App")
    before = f.read_bytes()
    assert Update(SCHEMA, f, "App") == ""
    assert f.read_bytes() == before


def test_PlainPasswordInAnUpToDateFileIsEncrypted(tmp_path):
    f = tmp_path / "Accounts.ini"
    _Write(f, "[Account0]\nmail=a@b.c\npasswd=\n")
    Update(SCHEMA, f, "App")
    text = f.read_text(encoding="utf-8").replace("passwd=", "passwd=typed-by-hand")
    f.write_bytes(text.encode("utf-8"))
    Update(SCHEMA, f, "App")
    assert Secrets.Reveal(IniRead(f, "Account0", "passwd")) == "typed-by-hand"
    assert "typed-by-hand" not in f.read_text(encoding="utf-8")


def test_LoginEditorShowsThePlainPasswordAndStoresItEncrypted(qapp, tmp_path):
    f = tmp_path / "Accounts.ini"
    IniApply(f, {("Account1", "mail"): "a@b.c", ("Account1", "passwd"): Secrets.Protect("hunter2")})
    editor = AccountManagerEditor(f, selected="Account1")
    assert editor._controls["Account1.passwd"].text() == "hunter2"
    assert not editor.IsDirty()
    editor._controls["Account1.passwd"].setText("new-one")
    editor.Save()
    stored = IniRead(f, "Account1", "passwd")
    assert Secrets.IsProtected(stored)
    assert Secrets.Reveal(stored) == "new-one"
