from __future__ import annotations

from automaton_gui.screens.teams.NewTeam import NewTeamGUI, ParseNewTeams

PAYLOAD = [
    {
        "id": 4,
        "label": "Remielle, Phoenix and Velina",
        "agents": [{"name": "Remielle", "image": ""}, {"name": "Phoenix", "image": ""}, {"name": "Velina", "image": ""}],
        "preset_max": 20,
        "preset": 1,
        "mindscape": {"label": "Remielle", "value": 2},
    },
    {
        "id": 5,
        "label": "No mindscape team",
        "agents": [{"name": "A"}],
        "preset_max": 20,
        "preset": 3,
    },
]


def Build(qapp, results: list):
    window = NewTeamGUI(ParseNewTeams(PAYLOAD), results.append, account="Wise")
    window.show()
    return window


def test_SaveReportsEveryTeamWithItsFields(qapp):
    results: list = []
    window = Build(qapp, results)
    remielle, other = window._cards
    remielle.preset.setValue(16)
    other.use.setChecked(False)
    window._Accept()

    answers = [a.AsDict() for a in results[0]]
    assert answers == [
        {"id": 4, "use": 1, "preset": 16, "mindscape": 2},
        {"id": 5, "use": 0, "preset": 0, "mindscape": None},
    ]


def test_DecliningDisablesTheFields(qapp):
    window = Build(qapp, [])
    card = window._cards[0]
    card.use.setChecked(False)
    assert not card.preset.isEnabled()
    assert not card.mindscape.isEnabled()
    window.close()


def test_PresetIsClampedToTheSentRange(qapp):
    window = Build(qapp, [])
    card = window._cards[1]
    card.preset.setValue(99)
    assert card.preset.value() == 20
    window.close()


def test_ClosingWithoutSavingAnswersNothing(qapp):
    results: list = []
    window = Build(qapp, results)
    window.close()
    assert results == [[]]
