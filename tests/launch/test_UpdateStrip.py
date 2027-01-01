import pytest
from PySide6.QtWidgets import QLabel, QPushButton

from automaton_gui.screens import UpdateNotice
from automaton_gui.screens.About import WithVersionFooter
from automaton_gui.screens.UpdateNotice import UpdateStrip

STATUS = {"text": "Version 9 is out", "notes": "What's new", "notes_url": "https://example.com", "button": "Update",
          "enabled": True}


@pytest.fixture
def withUpdate():
    UpdateNotice.SetStatus(STATUS, lambda message: None)
    yield
    UpdateNotice.SetStatus(None, lambda message: None)


# The shared stray window check of preview/Testing.py also covers this one: the strip shows itself while it is built
def test_AWindowBuiltWithAnUpdateWaitingShowsTheStrip(qapp, withUpdate):
    window = WithVersionFooter(QLabel("menu"))
    window.show()
    assert window.findChild(UpdateStrip).isVisible()


def _NoticeButtons(notice) -> dict[str, QPushButton]:
    return {button.text().replace("&", ""): button for button in notice.findChildren(QPushButton)}


@pytest.fixture
def sent():
    messages = []
    UpdateNotice.SetStatus(STATUS, messages.append)
    yield messages
    UpdateNotice.SetStatus(None, lambda message: None)


def test_TheCheckNoticeInstallsOnItsUpdateButton(qapp, sent):
    notice = UpdateNotice.ShowCheckResult("Version 9 is out", updateButton="Update")
    assert list(_NoticeButtons(notice)) == ["Update", "OK"]
    _NoticeButtons(notice)["Update"].click()
    assert [message.type for message in sent] == [UpdateNotice.INSTALL_NOTIFY]
    assert not notice.isVisible()


@pytest.mark.parametrize("dismiss", [lambda notice: _NoticeButtons(notice)["OK"].click(),
                                     lambda notice: notice.close()], ids=["ok", "close"])
def test_DismissingTheCheckNoticeInstallsNothing(qapp, sent, dismiss):
    notice = UpdateNotice.ShowCheckResult("Version 9 is out", updateButton="Update")
    dismiss(notice)
    assert sent == []
    assert not notice.isVisible()


def test_TheCheckNoticeHasOnlyOkWithNothingToInstall(qapp, sent):
    notice = UpdateNotice.ShowCheckResult("Version 9 is the latest version.")
    assert list(_NoticeButtons(notice)) == ["OK"]
    notice.OnEnter()
    assert sent == []
    assert not notice.isVisible()


def test_TheStripStaysHiddenWithoutAnUpdate(qapp):
    window = WithVersionFooter(QLabel("menu"))
    window.show()
    assert not window.findChild(UpdateStrip).isVisible()
