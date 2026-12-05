"""Make the model's answer safe for the tiny display, whatever the model returned."""
import re

from .prompts import HUD_MAX_CHARS

_ALLOWED = re.compile(r"[^\x20-\x7E]")
_ARROWS = {"←": "<-", "→": "->", "↑": "^", "↓": "v", "–": "-", "—": "-", "’": "'", "“": '"', "”": '"'}


def clean(text: str, limit: int = HUD_MAX_CHARS) -> str:
    for k, v in _ARROWS.items():
        text = text.replace(k, v)
    text = _ALLOWED.sub("", text)
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut[limit // 2:]:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" -,") + "~"


def render(line1: str, line2: str, hint: str) -> list[str]:
    """Lines to show, top to bottom. Hint goes last and only if present."""
    lines = [clean(line1), clean(line2)]
    if hint.strip():
        lines.append(clean(hint))
    return [ln for ln in lines if ln]
