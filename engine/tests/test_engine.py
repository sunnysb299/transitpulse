"""Offline tests: no network, no API key. A fake client stands in for Claude."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from transitpulse import Engine, Request  # noqa: E402
from transitpulse import hud, imageprep, prompts  # noqa: E402
from transitpulse.engine import EngineError  # noqa: E402

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class FakeClient:
    def __init__(self, payload: dict, stop_reason: str = "end_turn"):
        self.payload, self.stop_reason, self.calls = payload, stop_reason, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(
            stop_reason=self.stop_reason, model=kw["model"],
            content=[SimpleNamespace(type="text", text=json.dumps(self.payload))],
        )


GOOD = {"status": "answer", "line1": "Trenton - Trk 9", "line2": "6:42 PM - On time", "hint": "",
        "spoken": "Trenton, track 9, 6:42, on time.", "confidence": "high", "evidence": "6:42 TRENTON NJT 3863 9 ON TIME"}


def photo():
    return (SAMPLES / "board_clear.jpg").read_bytes()


def test_board_answer_flows_to_hud():
    fake = FakeClient(GOOD)
    ans = Engine(client=fake).analyze(Request(photo(), "board", destination="Trenton", local_time="Fri 6:31 PM"))
    assert ans.ok and ans.hud_lines == ["Trenton - Trk 9", "6:42 PM - On time"]
    call = fake.calls[0]
    assert call["output_config"]["format"]["schema"] == prompts.OUTPUT_SCHEMA
    text = call["messages"][0]["content"][1]["text"]
    assert "Trenton" in text and "6:31 PM" in text and "Board Lock-On" in text
    assert call["messages"][0]["content"][0]["source"]["media_type"] == "image/jpeg"


def test_board_requires_destination():
    with pytest.raises(EngineError):
        Engine(client=FakeClient(GOOD)).analyze(Request(photo(), "board"))


def test_hint_is_third_line_and_cleaned():
    ans = Engine.to_answer({**GOOD, "hint": "← Tracks 7-9, stairs left"}, 1.0, "m")
    assert ans.hud_lines[2] == "<- Tracks 7-9, stairs left"


def test_long_lines_are_clipped_to_hud_width():
    out = hud.clean("NJ Transit Northeast Corridor to Trenton - Track 9")
    assert len(out) <= prompts.HUD_MAX_CHARS and out.endswith("~")


def test_refusal_and_truncation_become_errors():
    for reason in ("refusal", "max_tokens"):
        with pytest.raises(EngineError):
            Engine(client=FakeClient(GOOD, stop_reason=reason)).analyze(
                Request(photo(), "board", destination="Trenton"))


def test_image_is_downscaled():
    from PIL import Image
    import base64, io
    big = Image.new("RGB", (4000, 3000), "white")
    buf = io.BytesIO(); big.save(buf, "PNG")
    _, data = imageprep.prepare(buf.getvalue())
    w, h = Image.open(io.BytesIO(base64.b64decode(data))).size
    assert max(w, h) == imageprep.MAX_EDGE


def test_schema_is_strict():
    assert prompts.OUTPUT_SCHEMA["additionalProperties"] is False
    assert set(prompts.OUTPUT_SCHEMA["required"]) == set(prompts.OUTPUT_SCHEMA["properties"])


def test_webp_from_glasses_is_accepted():
    # The official AIUI scanner sample receives WebP photos from the glasses camera.
    from PIL import Image
    import io
    buf = io.BytesIO(); Image.new("RGB", (2016, 1512), "black").save(buf, "WEBP")
    media_type, _ = imageprep.prepare(buf.getvalue())
    assert media_type == "image/jpeg"
