from __future__ import annotations

import csv
from io import StringIO


def parse_csv_text(csv_text: str) -> list[dict[str, str]]:
    reader = csv.DictReader(StringIO(csv_text))
    return [dict(row) for row in reader]
