# jev-video-bisect

Find the moment something disappears from fixed-camera video, without watching the video.

You give it a video and a yes/no question such as "Is there a suitcase beside the bench?".
It looks at the middle second, asks [Jev](https://typesafe.ai) the question, throws away half of the video, and repeats.
Then it double-checks a few later seconds, in case someone was only standing in front of the item.

A day of footage takes about 17 looks to search and up to 17 more to double-check.
A year takes about 25 of each.

```console
$ jev-video-bisect lobby.avi "Is there a laptop on the round table near the doors?" --start 240 --box 857,398,959,431
  0:04:00  there  0.61
  0:05:00  gone   0.15
  0:04:30  gone   0.05
  0:04:15  gone   0.08
  0:04:07  there  0.57
  0:04:11  gone   0.15
  0:04:09  gone   0.04
  0:04:08  gone   0.09
  0:04:10  gone   0.47
  0:04:12  gone   0.27
  0:04:16  there  0.89
  0:04:24  gone   0.05
  0:04:40  gone   0.12
  0:04:38  gone   0.07
  0:04:27  gone   0.05
  0:04:22  gone   0.05
  0:04:19  there  0.71
  0:04:21  gone   0.07
  0:04:20  there  0.83
  0:04:23  gone   0.06
  0:04:25  gone   0.04
  0:04:29  gone   0.05
  0:04:37  gone   0.05
  0:04:53  gone   0.08
gone at 0:04:21 (261s): 24 looks, 10.7s, $0.0034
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
jev-video-bisect VIDEO "QUESTION" [--start 60] [--end 3600] [--box 968,902,1154,1072] [--fast] [--save out]
```

| Option | Meaning |
| --- | --- |
| `--start` | A second when the item was there |
| `--end` | A second when it was gone |
| `--box` | Corners of the item in pixels, to zoom in |
| `--fast` | Skip the double-check |
| `--save` | Folder for the before and after frames |

Name the item so that only one thing in the picture can match.
Use `--box` when the item is small.

The first and last seconds are checked before the search starts.
If Jev can't see the item at the start, or still sees it at the end, you get an error instead of a wrong time.

## The double-check

When someone blocks the item, a model says "gone", and one wrong "gone" ruins a plain binary search.
So after it finds a moment, the tool looks 1, 2, 4, 8 and so on seconds later.
If the item is clearly there again, it was only blocked, and the search starts again from that point.

This is what solves the laptop clip, where people keep walking in front of the table.

## How well it works

I tested it on every clip I found labelled `person_steals_object` in the [MEVA](https://mevadata.org) security-camera dataset, which is five thefts in four clips.
All methods used the same search, and only the thing answering yes or no changed.
The numbers are thefts found within 2 seconds.

| Who answers | Halving only | With double-check |
| --- | --- | --- |
| Jev, zoomed in | 4 of 5 | **5 of 5** |
| Jev, whole picture | 4 of 5 | 4 of 5 |
| Pixel comparison | 1 of 5 | 1 of 5 |
| YOLO11m, zoomed in or not | 0 of 5 | 0 of 5 |

- The 5 of 5 run took 83 looks in total and cost about $0.012.
- On the whole picture, Jev was right on 823 of 870 single frames ([raw answers](benchmark/results/jev-every-second.json)).
  The seconds during each theft are not counted.

This is a small test, so don't read it as a general accuracy figure.
The double-check was designed after seeing the laptop clip fail, and it was tested on the same five thefts.
The question wording was tried out on the suitcase clip first, and the clips are at most five minutes long.
YOLO was used as it comes, without training it on these items.

To repeat it:

```sh
python benchmark/run.py jev-zoom      # or jev, pixels, yolo, yolo-zoom; add --fast for halving only
```

The first run downloads about 430 MB of video.
The YOLO methods also need `pip install -e '.[yolo]'`.

## Limits

- The camera must not move.
- The item must be there, then gone, and not come back.
- A view that stays blocked for a long time can still fool it, so check the saved frames.
- TypeSafe says Jev's image support is not ready for production yet.
- Every frame it looks at is sent to TypeSafe's API, so don't use it on footage you aren't allowed to share.

## Related work

Halving a video to find a theft is not a new idea.

- [cctv-theft-finder](https://github.com/daanishmufti/cctv-theft-finder) does the whole job automatically with image matching, and handles blocked views by trusting the last time the item was seen.
- [Tony Onodi's tool](https://onodi.co/bisect) does the halving while a person answers each step.
- A [2018 University of Colombo thesis](https://dl.ucsc.cmb.ac.lk/jspui/bitstream/123456789/4828/1/2018MCS066.pdf) searches video for the last time a removed object was seen.
- [T*](https://arxiv.org/abs/2504.02259) searches long videos for the frames that answer a question.

What this project adds is a yes/no model as the judge, so you only type a question, and a comparison of judges on the same labelled thefts.

## Credits

The benchmark uses video and labels from the MEVA dataset, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The video is downloaded from the source and is not included here.
This project is not affiliated with TypeSafe.

The code is under the [MIT licence](LICENSE).
