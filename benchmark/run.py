from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path

from baselines import PixelJudge, YoloJudge

from jev_video_bisect import JevJudge, Video, crop_square, find_disappearance

HERE = Path(__file__).parent
CLIPS = HERE / "clips"
MEVA = "https://mevadata-public-01.s3.amazonaws.com/drops-123-r13/"
TOLERANCE = 2


def download(clip: str) -> Path:
    path = CLIPS / Path(clip).name
    if not path.exists():
        CLIPS.mkdir(exist_ok=True)
        print(f"downloading {path.name}", flush=True)
        partial = path.with_suffix(".part")
        urllib.request.urlretrieve(MEVA + clip, partial)
        partial.rename(path)
    return path


def make_judge(method: str, theft: dict, video: Video):
    if method == "pixels":
        return PixelJudge(video, theft)
    if method == "yolo":
        return YoloJudge(theft)
    return JevJudge(theft["question"])


def seconds_off(theft: dict, second: int) -> int:
    return max(theft["last_there"] + 1 - second, second - theft["first_gone"], 0)


def run(method: str, theft: dict) -> dict:
    with Video(download(theft["clip"])) as video:
        judge = make_judge(method, theft, video)

        def probability_at(second: int) -> float:
            frame = video.frame_at(second)
            return judge.probability(crop_square(frame, theft["box"]) if method == "jev-zoom" else frame)

        began = time.monotonic()
        result = find_disappearance(probability_at, theft["start"], theft["end"], check_ends=False)
        return {
            "id": theft["id"],
            "landed": result.gone_at,
            "off": seconds_off(theft, result.gone_at),
            "looks": [[look.second, round(look.probability, 2)] for look in result.looks],
            "seconds": round(time.monotonic() - began, 1),
            "dollars": round(getattr(judge, "cost", 0.0), 6),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare yes/no judges on five labelled thefts.")
    parser.add_argument("method", choices=["jev", "jev-zoom", "pixels", "yolo"])
    method = parser.parse_args().method
    rows = [run(method, theft) for theft in json.loads((HERE / "thefts.json").read_text())]
    for row in rows:
        print(f"{row['id']:26} landed {row['landed']:3}s  off {row['off']:3}s  {len(row['looks'])} looks")
    found = sum(row["off"] <= TOLERANCE for row in rows)
    looks = sum(len(row["looks"]) for row in rows)
    print(
        f"{method}: {found} of {len(rows)} within {TOLERANCE}s, {looks} looks, "
        f"{sum(row['seconds'] for row in rows):.1f}s, ${sum(row['dollars'] for row in rows):.4f}"
    )
    output = HERE / "results" / f"{method}.json"
    output.write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
