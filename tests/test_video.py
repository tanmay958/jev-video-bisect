import pytest
from conftest import BOX, GONE_AT, LENGTH

from jev_video_bisect import Video, crop_square, find_disappearance


def redness(image):
    red, green, _ = image.resize((1, 1)).getpixel((0, 0))
    return red - green


def test_length(clip):
    with Video(clip) as video:
        assert video.last_second == LENGTH - 1


@pytest.mark.parametrize("second", [0, GONE_AT - 1, GONE_AT, LENGTH - 1, 5])
def test_random_access(clip, second):
    with Video(clip) as video:
        red = redness(video.frame_at(second).crop(BOX)) > 100
    assert red == (second < GONE_AT)


def test_past_the_end(clip):
    with Video(clip) as video, pytest.raises(ValueError, match="no frame"):
        video.frame_at(LENGTH + 5)


def test_search_on_video(clip):
    with Video(clip) as video:
        result = find_disappearance(
            lambda second: float(redness(crop_square(video.frame_at(second), BOX)) > 5), 0, video.last_second
        )
    assert result.gone_at == GONE_AT


@pytest.mark.parametrize("box", [BOX, (0, 0, 20, 20), (620, 460, 640, 480), (0, 0, 640, 480)])
def test_crop_stays_inside(clip, box):
    with Video(clip) as video:
        assert crop_square(video.frame_at(0), box).size == (1080, 1080)
