import json

import pytest
from PIL import Image

from jev_video_bisect import JevError, JevJudge
from jev_video_bisect import judge as judge_module

IMAGE = Image.new("RGB", (3000, 1000))
GOOD = (200, None, json.dumps({"answers": {"item": {"noul": 0.8}}, "usage": {"input_tokens": 1000}}))


@pytest.fixture
def replies(monkeypatch):
    queue, sent = [], []

    def post(self, body):
        sent.append(json.loads(body))
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(JevJudge, "_post", post)
    monkeypatch.setattr(judge_module.time, "sleep", lambda seconds: None)
    return queue, sent


def test_reads_probability_and_cost(replies):
    replies[0].append(GOOD)
    judge = JevJudge("Is there a bag?", api_key="test")
    assert judge.probability(IMAGE) == 0.8
    assert judge.cost == pytest.approx(0.042e-3)
    assert "`camera`" in replies[1][0]["questions"]["item"]["instructions"]


def test_retries_then_succeeds(replies):
    replies[0].extend([(429, "0", "slow down"), ConnectionResetError(), GOOD])
    assert JevJudge("Is there a bag?", api_key="test").probability(IMAGE) == 0.8


def test_bad_key_is_not_retried(replies):
    replies[0].extend([(401, None, "bad key"), GOOD])
    with pytest.raises(JevError, match="401"):
        JevJudge("Is there a bag?", api_key="test").probability(IMAGE)
    assert len(replies[1]) == 1


def test_missing_key(monkeypatch):
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    with pytest.raises(JevError, match="TYPESAFE_API_KEY"):
        JevJudge("Is there a bag?")
