import av
import pytest
from PIL import Image, ImageDraw

GONE_AT = 37
LENGTH = 60
FPS = 10
BOX = (200, 120, 300, 220)


@pytest.fixture(scope="session")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("clip") / "square.mp4"
    with av.open(str(path), "w") as output:
        stream = output.add_stream("mpeg4", rate=FPS)
        stream.width, stream.height, stream.pix_fmt = 640, 480, "yuv420p"
        for number in range(LENGTH * FPS):
            image = Image.new("RGB", (640, 480), "white")
            if number < GONE_AT * FPS:
                ImageDraw.Draw(image).rectangle(BOX, fill="red")
            for packet in stream.encode(av.VideoFrame.from_image(image)):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)
    return path
