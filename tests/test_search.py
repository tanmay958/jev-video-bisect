import math

import pytest

from jev_video_bisect import NotSearchable, find_disappearance


def judge(gone_at):
    return lambda second: 0.9 if second < gone_at else 0.1


@pytest.mark.parametrize("gone_at", range(1, 101))
def test_finds_every_position(gone_at):
    assert find_disappearance(judge(gone_at), 0, 100).gone_at == gone_at


@pytest.mark.parametrize(("seconds", "looks"), [(86_400, 17), (31_536_000, 25)])
def test_a_day_and_a_year(seconds, looks):
    result = find_disappearance(judge(seconds // 3), 0, seconds - 1, check_ends=False)
    assert result.gone_at == seconds // 3
    assert len(result.looks) <= looks == math.ceil(math.log2(seconds))


def test_item_missing_at_start():
    with pytest.raises(NotSearchable, match="not seen at 5s"):
        find_disappearance(lambda second: 0.1, 5, 50)


def test_item_never_leaves():
    with pytest.raises(NotSearchable, match="still seen at 50s"):
        find_disappearance(lambda second: 0.9, 5, 50)


def test_empty_range():
    with pytest.raises(ValueError, match="before end"):
        find_disappearance(judge(3), 5, 5)
