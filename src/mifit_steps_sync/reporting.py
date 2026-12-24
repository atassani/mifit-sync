from __future__ import annotations

from collections.abc import Iterable
from typing import TextIO

from .models import PlannedUpdate


def print_updates(updates: Iterable[PlannedUpdate], out: TextIO) -> None:
    for item in updates:
        print(
            f"row {item.row}: {item.monday.isoformat()}..{item.sunday.isoformat()} "
            f"-> {item.steps} steps ({item.source_days}/7 source days)",
            file=out,
        )
