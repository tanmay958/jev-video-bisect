from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .judge import JevError, JevJudge
from .search import NotSearchable, find_disappearance
from .video import Video, crop_square


def clock(second: int) -> str:
    return f"{second // 3600}:{second % 3600 // 60:02d}:{second % 60:02d}"


def parse_box(text: str) -> tuple[int, int, int, int]:
    parts = tuple(int(value) for value in text.split(","))
    if len(parts) != 4 or parts[0] >= parts[2] or parts[1] >= parts[3]:
        raise argparse.ArgumentTypeError("use x1,y1,x2,y2 in pixels, with x1 < x2 and y1 < y2")
    return parts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find the second an item disappears from fixed-camera video."
    )
    parser.add_argument("video", type=Path)
    parser.add_argument("question", help='for example "Is there a suitcase beside the front bench?"')
    parser.add_argument("--start", type=int, default=0, help="a second when the item was there (default: 0)")
    parser.add_argument("--end", type=int, help="a second when it was gone (default: end of the video)")
    parser.add_argument("--box", type=parse_box, help="x1,y1,x2,y2 around the item, to zoom in on it")
    parser.add_argument("--fast", action="store_true", help="skip the double-check for a blocked view")
    parser.add_argument("--save", type=Path, help="folder for the frames just before and after")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    began = time.monotonic()
    try:
        judge = JevJudge(args.question)
        with Video(args.video) as video:
            end = video.last_second if args.end is None else args.end

            def probability_at(second: int) -> float:
                frame = video.frame_at(second)
                answer = judge.probability(crop_square(frame, args.box) if args.box else frame)
                print(
                    f"  {clock(second)}  {'there' if answer > 0.5 else 'gone ':5}  {answer:.2f}", flush=True
                )
                return answer

            result = find_disappearance(probability_at, args.start, end, double_check=not args.fast)
            if args.save:
                args.save.mkdir(parents=True, exist_ok=True)
                video.frame_at(result.gone_at - 1).save(args.save / "before.jpg")
                video.frame_at(result.gone_at).save(args.save / "after.jpg")
    except (NotSearchable, JevError, ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(
        f"gone at {clock(result.gone_at)} ({result.gone_at}s): {len(result.looks)} looks, "
        f"{time.monotonic() - began:.1f}s, ${judge.cost:.4f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
