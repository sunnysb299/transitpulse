"""One call: photo + goal -> short answer for the glasses.

This is the piece that does not need the glasses. On the phone, the Rokid SDK
hands us the photo bytes; we call Engine.analyze(); we push Answer.hud_lines
back to the glasses display.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Literal

import logging

import anthropic

from . import hud, imageprep, prompts

log = logging.getLogger("transitpulse")

Mode = Literal["board", "sign", "guide"]

DEFAULT_MODEL = os.environ.get("TP_MODEL", "claude-opus-5-5")
# Latency matters more than depth here: one photo, one short answer.
DEFAULT_EFFORT = os.environ.get("TP_EFFORT", "low")


@dataclass
class Request:
    image_bytes: bytes
    mode: Mode
    destination: str | None = None   # board mode: where the wearer is going
    line: str | None = None          # optional: "NJ Transit", "A train", "Train 3847"
    question: str | None = None      # sign mode: "Can I park here?"
    local_time: str | None = None    # "Fri Dec 5 2026, 6:31 PM"


@dataclass
class Answer:
    status: str
    hud_lines: list[str]
    spoken: str
    confidence: str
    evidence: str
    latency_s: float
    model: str
    raw: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "answer"


class EngineError(Exception):
    pass


class Engine:
    def __init__(self, client: anthropic.Anthropic | None = None,
                 model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT):
        # Zero-arg client reads ANTHROPIC_API_KEY or an `ant auth login` profile.
        # Short timeout and one retry: a wearer won't wait 30 seconds.
        if client is None:
            # A key pasted into a dashboard often carries a trailing space or newline, which makes
            # every request fail as a "connection error". Strip it.
            key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
            client = anthropic.Anthropic(api_key=key or None, timeout=20.0, max_retries=1)
        self.client = client
        self.model = model
        self.effort = effort

    def analyze(self, req: Request) -> Answer:
        if req.mode == "board" and not req.destination:
            raise EngineError("Board mode needs a destination.")
        media_type, data = imageprep.prepare(req.image_bytes)
        text = prompts.user_text(req.mode, req.destination, req.question, req.local_time, req.line)

        t0 = time.monotonic()
        try:
            resp = self.client.beta.messages.create(
                model=self.model,
                max_tokens=4000,
                system=prompts.SYSTEM,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": data}},
                        {"type": "text", "text": text},
                    ],
                }],
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": prompts.OUTPUT_SCHEMA},
                },
                # If a safety classifier declines, the API retries on a fallback model in the same call.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.RateLimitError as e:
            log.warning("Claude rate limited: %s", e)
            raise EngineError("Busy - try again") from e
        except anthropic.AuthenticationError as e:
            log.error("Claude rejected the API key (401): %s", e)
            raise EngineError("Server: bad Claude key") from e
        except anthropic.APIStatusError as e:
            log.error("Claude API error %s: %s", e.status_code, e)
            raise EngineError(f"Claude error {e.status_code}") from e
        except anthropic.APIConnectionError as e:
            log.error("Server could not reach Claude: %r (cause: %r)", e, e.__cause__)
            raise EngineError("Server can't reach Claude") from e
        latency = time.monotonic() - t0

        if resp.stop_reason == "refusal":
            raise EngineError("Can't help with that one")
        if resp.stop_reason == "max_tokens":
            raise EngineError("Answer cut off")
        text_block = next((b for b in resp.content if b.type == "text"), None)
        if text_block is None:
            raise EngineError("Empty answer")
        return self.to_answer(json.loads(text_block.text), latency, resp.model)

    @staticmethod
    def to_answer(data: dict, latency: float, model: str) -> Answer:
        return Answer(
            status=data["status"],
            hud_lines=hud.render(data["line1"], data["line2"], data.get("hint", "")),
            spoken=data["spoken"],
            confidence=data["confidence"],
            evidence=data.get("evidence", ""),
            latency_s=round(latency, 2),
            model=model,
            raw=data,
        )
