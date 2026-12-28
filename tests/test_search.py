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
    result = find_disappearance(judge(seconds // 3), 0, seconds - 1, check_ends=False, double_check=False)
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


@pytest.mark.parametrize("blocked", [range(50, 51), range(45, 56), range(12, 13), range(60, 70)])
def test_blocked_view_is_not_a_disappearance(blocked):
    def probability_at(second):
        return 0.1 if second >= 80 or second in blocked else 0.9

    assert find_disappearance(probability_at, 0, 100).gone_at == 80


def test_plain_halving_is_fooled_where_the_double_check_is_not():
    def probability_at(second):
        return 0.1 if second >= 80 or 49 <= second <= 52 else 0.9

    assert find_disappearance(probability_at, 0, 100, double_check=False).gone_at == 49
    assert find_disappearance(probability_at, 0, 100).gone_at == 80


def test_unsure_answers_do_not_restart_the_search():
    assert find_disappearance(lambda s: 0.9 if s < 30 else 0.55 if s == 34 else 0.1, 0, 100).gone_at == 30


def test_no_second_is_checked_twice():
    looks = find_disappearance(judge(30), 0, 100).looks
    assert len({look.second for look in looks}) == len(looks)
