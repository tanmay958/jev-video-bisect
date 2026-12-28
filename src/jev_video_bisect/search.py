from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

CLEARLY_THERE = 0.6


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
    probability_at: Callable[[int], float],
    start: int,
    end: int,
    check_ends: bool = True,
    double_check: bool = True,
) -> SearchResult:
    """Return the first second in [start, end] at which the item is gone.

    With `double_check`, the seconds 1, 2, 4, 8, ... after the answer are checked too.
    If the item is clearly there again, it was only blocked, so the search resumes from that point.
    """
    if start >= end:
        raise ValueError(f"start ({start}) must be before end ({end})")
    looks: dict[int, Look] = {}

    def look(second: int) -> Look:
        if second not in looks:
            looks[second] = Look(second, probability_at(second))
        return looks[second]

    def halve(low: int, high: int) -> int:
        while low < high:
            middle = (low + high) // 2
            if look(middle).present:
                low = middle + 1
            else:
                high = middle
        return low

    def last_seen_after(second: int) -> int | None:
        seen, gap = None, 1
        while second + gap < end:
            if look(second + gap).probability >= CLEARLY_THERE:
                seen = second + gap
            gap *= 2
        return seen

    if check_ends:
        if not look(start).present:
            raise NotSearchable(
                f"item not seen at {start}s (p={looks[start].probability:.2f}); "
                "start later, zoom in with a crop, or reword the question"
            )
        if look(end).present:
            raise NotSearchable(f"item still seen at {end}s (p={looks[end].probability:.2f})")

    gone_at = halve(start, end)
    while double_check and (seen := last_seen_after(gone_at)) is not None:
        gone_at = halve(seen + 1, end)
    return SearchResult(gone_at=gone_at, looks=list(looks.values()))
