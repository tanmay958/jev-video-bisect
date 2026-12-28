from __future__ import annotations

from PIL import Image

from jev_video_bisect import Video


class PixelJudge:
    """Compare the item's box with the first frame. The cut-off is half the change seen by the last frame."""

    def __init__(self, video: Video, theft: dict):
        self._box = tuple(theft["box"])
        self._first = self._patch(video.frame_at(theft["start"]))
        self._cutoff = self._change(video.frame_at(theft["end"])) / 2

    def _patch(self, image: Image.Image) -> bytes:
        return image.crop(self._box).convert("L").resize((32, 32)).tobytes()

    def _change(self, image: Image.Image) -> float:
        patch = self._patch(image)
        return sum(abs(a - b) for a, b in zip(patch, self._first)) / len(patch)

    def probability(self, image: Image.Image) -> float:
        return float(self._change(image) <= self._cutoff)


class YoloJudge:
    """Look for a bag or laptop detection centred on the item's box."""

    BAGS = {24, 26, 28}
    LAPTOP = {63}

    def __init__(self, theft: dict, box: tuple[float, ...], confidence: float = 0.25):
        from ultralytics import YOLO

        self._model = YOLO("yolo11m.pt")
        self._wanted = self.LAPTOP if "laptop" in theft["id"] else self.BAGS
        self._box = box
        self._confidence = confidence

    def probability(self, image: Image.Image) -> float:
        x1, y1, x2, y2 = self._box
        found = self._model.predict(image, imgsz=1280, conf=self._confidence, verbose=False)[0].boxes
        return float(
            any(
                int(kind) in self._wanted
                and abs((left + right - x1 - x2) / 2) < x2 - x1
                and abs((top + bottom - y1 - y2) / 2) < y2 - y1
                for (left, top, right, bottom), kind in zip(found.xyxy.tolist(), found.cls.tolist())
            )
        )
