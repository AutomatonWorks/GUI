from __future__ import annotations

from automaton_gui.screens.settings.editor.ConfigEditor import IniEditor
from automaton_gui.screens.settings.GeneralTabs import RelistDisplays
from automaton_gui.system.DisplayWatch import DisplayWatch

SECTION = "General"
DISPLAY = f"{SECTION}.launch_display"
RESOLUTION = f"{SECTION}.launch_resolution"


def FollowDisplays(editor: IniEditor) -> None:
    """Keeps the launch monitors and resolutions of an open editor current; the unsaved edits stay."""
    # what no longer fitted, chosen again once it does: a fullscreen game can lower the resolution for a while
    dropped = editor.ReadValue(SECTION, "launch_resolution", "")
    if editor.ValueOf(RESOLUTION) != "":
        dropped = ""

    def Relist() -> None:
        nonlocal dropped
        display = editor.ValueOf(DISPLAY)
        wanted = editor.ValueOf(RESOLUTION) or dropped
        RelistDisplays(editor.settings[DISPLAY])
        editor.RefillChoices(DISPLAY, display)
        editor.settings[DISPLAY].onChange(editor, SECTION, display)
        fits = wanted in editor.settings[RESOLUTION].values
        if fits:
            editor.RefillChoices(RESOLUTION, wanted)
        dropped = "" if fits else wanted

    DisplayWatch(editor, Relist)
