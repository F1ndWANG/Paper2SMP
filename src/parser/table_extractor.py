from __future__ import annotations

import re
from textwrap import shorten


class TableExtractor:
    def extract(self, text: str) -> list[dict]:
        tables: list[dict] = []
        for match in re.finditer(r"(?is)(Table\s+\d+[:.\s].{20,900})(?=\n\s*(?:Table|Figure|Fig\.|\d+\s+[A-Z])|\Z)", text):
            caption = " ".join(match.group(1).split())
            tables.append({"caption": shorten(caption, width=500, placeholder="...")})
            if len(tables) >= 12:
                break
        return tables
