"""What the engine and its clients agree on: the pipe name and the line format."""

from __future__ import annotations

import json
from typing import Any

PIPE_NAME = "AsusFanController"
MAX_LINE = 16 * 1024


def encode_line(message: dict[str, Any]) -> bytes:
    text = json.dumps(message, ensure_ascii=False, separators=(",", ":"))
    return text.encode("utf-8", "replace") + b"\n"
