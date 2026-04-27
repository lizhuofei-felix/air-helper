from __future__ import annotations

import json
from typing import Any


def parse_json_text(json_text: str) -> dict[str, Any]:
    data = json.loads(json_text)
    if isinstance(data, dict):
        return data
    return {"items": data}
