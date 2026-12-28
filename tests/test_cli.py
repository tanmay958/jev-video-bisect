from conftest import BOX, GONE_AT

from jev_video_bisect import JevJudge, cli


def test_end_to_end(clip, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test")

    def probability(self, image):
        red, green, _ = image.resize((1, 1)).getpixel((0, 0))
        return 0.9 if red - green > 5 else 0.1

    monkeypatch.setattr(JevJudge, "probability", probability)
    box = ",".join(map(str, BOX))
    assert cli.main([str(clip), "Is there a red square?", "--box", box, "--save", str(tmp_path / "out")]) == 0
    assert f"gone at 0:00:{GONE_AT}" in capsys.readouterr().out
    assert {path.name for path in (tmp_path / "out").iterdir()} == {"before.jpg", "after.jpg"}


def test_missing_video(monkeypatch, capsys):
    monkeypatch.setenv("TYPESAFE_API_KEY", "test")
    assert cli.main(["missing.mp4", "Is there a bag?"]) == 1
    assert "error:" in capsys.readouterr().err
