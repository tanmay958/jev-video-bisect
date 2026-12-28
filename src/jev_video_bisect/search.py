from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


class NotSearchable(ValueError):
    """The item is not visible at the start, or is still visible at the end."""


@dataclass(frozen=True)
class Look:
    second: int
    probability: float

    @property
    def present(self) -> bool:
        return self.probability > 0.5


@dataclass(frozen=True)
class SearchResult:
    gone_at: int
    looks: list[Look] = field(default_factory=list)


def find_disappearance(
    probability_at: Callable[[int], float], start: int, end: int, check_ends: bool = True
) -> SearchResult:
    """Return the first second in [start, end] at which the item is gone."""
    if start >= end:
        raise ValueError(f"start ({start}) must be before end ({end})")
    looks: list[Look] = []

    def look(second: int) -> bool:
        looks.append(Look(second, probability_at(second)))
        return looks[-1].present

    if check_ends:
        if not look(start):
            raise NotSearchable(
                f"item not seen at {start}s (p={looks[-1].probability:.2f}); "
                "start later, zoom in with a crop, or reword the question"
            )
        if look(end):
            raise NotSearchable(f"item still seen at {end}s (p={looks[-1].probability:.2f})")

    low, high = start, end
    while low < high:
        middle = (low + high) // 2
        if look(middle):
            low = middle + 1
        else:
            high = middle
    return SearchResult(gone_at=low, looks=looks)
