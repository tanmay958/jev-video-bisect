from __future__ import annotations

from pathlib import Path

import av
from PIL import Image

MAX_SIDE = 1568
ZOOM_SIDE = 1080


class Video:
    def __init__(self, path: str | Path):
        self._container = av.open(str(path))
        self._stream = self._container.streams.video[0]
        self._stream.thread_type = "AUTO"
        self._origin = float((self._stream.start_time or 0) * self._stream.time_base)

    @property
    def last_second(self) -> int:
        if self._stream.duration:
            length = float(self._stream.duration * self._stream.time_base)
        else:
            length = self._container.duration / av.time_base
        frame = 1 / float(self._stream.average_rate or 1)
        return max(0, int(length - frame))

    def frame_at(self, second: float) -> Image.Image:
        target = self._origin + second
        half_frame = 0.5 / float(self._stream.average_rate or 1)
        self._container.seek(int(target / self._stream.time_base), stream=self._stream)
        for frame in self._container.decode(self._stream):
            if frame.time is not None and frame.time >= target - half_frame:
                return frame.to_image()
        raise ValueError(f"no frame at {second}s")

    def close(self) -> None:
        self._container.close()

    def __enter__(self) -> Video:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def square_around(
    size: tuple[int, int], box: tuple[int, int, int, int], margin: float
) -> tuple[int, int, int]:
    """Return (left, top, side) of a square around an (x1, y1, x2, y2) box, kept inside the image."""
    width, height = size
    x1, y1, x2, y2 = box
    side = min(int(max(360, margin * max(x2 - x1, y2 - y1))), width, height)
    left = int(min(max(0, (x1 + x2 - side) / 2), width - side))
    top = int(min(max(0, (y1 + y2 - side) / 2), height - side))
    return left, top, side


def crop_square(image: Image.Image, box: tuple[int, int, int, int], margin: float = 3.5) -> Image.Image:
    """Crop a square `margin` times the longer side of the box, and enlarge it."""
    left, top, side = square_around(image.size, box, margin)
    return image.crop((left, top, left + side, top + side)).resize((ZOOM_SIDE, ZOOM_SIDE))
