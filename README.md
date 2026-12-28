# jev-video-bisect

Find the moment something disappears from fixed-camera video, without watching the video.

You give it a video and a yes/no question such as "Is there a suitcase beside the bench?".
It looks at the middle second, asks [Jev](https://typesafe.ai) the question, throws away half of the video, and repeats.
A day of footage takes about 17 looks, and a year takes about 25.

```console
$ jev-video-bisect waiting-room.avi "Is there a suitcase standing beside the front bench at the bottom?"
  0:00:00  there  0.94
  0:05:00  gone   0.04
  0:02:30  there  0.93
  0:03:45  gone   0.04
  0:03:08  there  0.92
  0:03:27  there  0.92
  0:03:36  gone   0.05
  0:03:32  gone   0.06
  0:03:30  gone   0.45
  0:03:29  there  0.84
gone at 0:03:30 (210s): 10 looks, 5.4s, $0.0016
```

## Install

You need Python 3.9 or newer and a [TypeSafe API key](https://console.typesafe.ai/keys).

```sh
git clone https://github.com/tanmay958/jev-video-bisect
cd jev-video-bisect
pip install -e .
export TYPESAFE_API_KEY=...
```

## Use

```sh
jev-video-bisect VIDEO "QUESTION" [--start 60] [--end 3600] [--box 968,902,1154,1072] [--save out]
```

| Option | Meaning |
| --- | --- |
| `--start` | A second when the item was there |
| `--end` | A second when it was gone |
| `--box` | Corners of the item in pixels, to zoom in |
| `--save` | Folder for the before and after frames |

Name the item so that only one thing in the picture can match.
Use `--box` when the item is small.

The first and last seconds are checked before the search starts.
If Jev can't see the item at the start, or still sees it at the end, you get an error instead of a wrong time.

## How well it works

I tested it on every clip I found labelled `person_steals_object` in the [MEVA](https://mevadata.org) security-camera dataset, which is five thefts in four clips.
All methods used the same binary search, and only the thing answering yes or no changed.

| Who answers | Found within 2 s |
| --- | --- |
| Jev | 4 of 5 |
| Pixel comparison | 1 of 5 |
| YOLO11m, not retrained | 0 of 5 |

- Jev needed 36 looks for all five, which took about 25 seconds and cost about $0.006.
- Asking Jev about all 881 seconds found the same four, for about 24 times the cost.
- Frame by frame, Jev was right on 823 of 870 ([raw answers](benchmark/results/jev-every-second.json)).
  The seconds during each theft are not counted.
- The miss is a small closed laptop, with people walking in front of it.

This is a small test.
The question wording was tried out on the suitcase clip first, and the clips are at most five minutes long.

To repeat it:

```sh
python benchmark/run.py jev      # or jev-zoom, pixels, yolo
```

The first run downloads about 430 MB of video.
The `yolo` method also needs `pip install -e '.[yolo]'`.

## Limits

- The camera must not move.
- The item must be there, then gone, and not come back.
- Someone blocking the item at the wrong moment can send the search the wrong way, so check the saved frames.
- TypeSafe says Jev's image support is not ready for production yet.
- Every frame it looks at is sent to TypeSafe's API, so don't use it on footage you aren't allowed to share.

## Credits

The benchmark uses video and labels from the MEVA dataset, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The video is downloaded from the source and is not included here.
Tony Onodi built a [version where a person answers each step](https://onodi.co/bisect).
This project is not affiliated with TypeSafe.

The code is under the [MIT licence](LICENSE).
