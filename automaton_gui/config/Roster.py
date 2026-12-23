from __future__ import annotations

from collections.abc import Iterable

# A roster setting is a list of characters the user turns on and off. Only the changes from the
# defaults are saved ("+1011,-1261"), so a default added in a later version still reaches everyone.


def EnabledIds(defaults: Iterable[int], changes: str) -> set[int]:
    """The enabled ids: the defaults with the saved changes applied."""
    enabled = set(defaults)
    for change in changes.split(","):
        sign, number = change.strip()[:1], change.strip()[1:]
        if not number.isdigit():
            continue
        if sign == "+":
            enabled.add(int(number))
        elif sign == "-":
            enabled.discard(int(number))
    return enabled


def ChangesFrom(defaults: Iterable[int], enabled: Iterable[int]) -> str:
    """What to save for `enabled`; "" when it matches the defaults."""
    base, wanted = set(defaults), set(enabled)
    added = [f"+{number}" for number in sorted(wanted - base)]
    removed = [f"-{number}" for number in sorted(base - wanted)]
    return ",".join(added + removed)
