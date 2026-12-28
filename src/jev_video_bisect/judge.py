from __future__ import annotations

import base64
import http.client
import io
import json
import os
import time
import uuid

from PIL import Image

from .video import MAX_SIDE

HOST = "api.typesafe.ai"
DOLLARS_PER_TOKEN = 0.042e-6
RETRYABLE = {429, 500, 502, 503, 504}


class JevError(RuntimeError):
    pass


class JevJudge:
    """Ask Jev one yes/no question about an image. The image is called `camera` in the question."""

    def __init__(
        self, question: str, api_key: str | None = None, model: str = "jev-1.16.0", attempts: int = 5
    ):
        self._key = api_key or os.environ.get("TYPESAFE_API_KEY", "")
        if not self._key:
            raise JevError("set TYPESAFE_API_KEY (create a key at https://console.typesafe.ai/keys)")
        self.question = question if "`camera`" in question else f"{question} Look at `camera`."
        self.model = model
        self.attempts = attempts
        self.input_tokens = 0
        self._connection: http.client.HTTPSConnection | None = None

    @property
    def cost(self) -> float:
        return self.input_tokens * DOLLARS_PER_TOKEN

    def probability(self, image: Image.Image) -> float:
        body = json.dumps(self._payload(image))
        for attempt in range(1, self.attempts + 1):
            try:
                status, retry_after, data = self._post(body)
            except (OSError, http.client.HTTPException) as error:
                self._connection = None
                status, retry_after, data = 503, None, str(error)
            if status == 200:
                answer = json.loads(data)
                self.input_tokens += answer["usage"]["input_tokens"]
                return float(answer["answers"]["item"]["noul"])
            if status not in RETRYABLE or attempt == self.attempts:
                raise JevError(f"Jev returned {status}: {data[:300]}")
            time.sleep(float(retry_after or attempt))
        raise JevError("no attempts allowed")

    def _payload(self, image: Image.Image) -> dict:
        image = image.convert("RGB")
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=90)
        reference = str(uuid.uuid4())
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return {
            "model": self.model,
            "state": {"camera": reference},
            "assets": {reference: {"type": "image", "format": "jpg", "data_base64": encoded}},
            "questions": {"item": {"type": "noul", "instructions": self.question}},
        }

    def _post(self, body: str) -> tuple[int, str | None, str]:
        if self._connection is None:
            self._connection = http.client.HTTPSConnection(HOST, timeout=30)
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
            "TypeSafe-Danger-Zone-Images": "true",
        }
        self._connection.request("POST", "/v1/systemone", body, headers)
        response = self._connection.getresponse()
        return response.status, response.getheader("retry-after"), response.read().decode()
