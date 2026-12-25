from __future__ import annotations

from Demo import DemoWindow

from automaton_gui.preview.Fakes import (
    BuildAccountManagerPreview,
    BuildAgentNoticePreview,
    BuildConfigEditorPreview,
    BuildConfirmPreview,
    BuildGeneralPreview,
    BuildKeybindsPreview,
    BuildLaunchPreview,
    BuildMacroPreview,
    BuildStageSelectPreview,
)

from .Registry import Register

# Built-in preview screens, each built with fake data (from fakes.py) so
# `python -m preview shot --name <screen>` can shoot any screen headlessly.

Register("demo", DemoWindow)
Register("launch", BuildLaunchPreview)
Register("macro", BuildMacroPreview)
Register("stage_select", BuildStageSelectPreview)
Register("confirm", BuildConfirmPreview)
Register("agent_notice", BuildAgentNoticePreview)
Register("config_editor", BuildConfigEditorPreview)
Register("general", BuildGeneralPreview)
Register("keybinds", BuildKeybindsPreview)
Register("account_manager", BuildAccountManagerPreview)
