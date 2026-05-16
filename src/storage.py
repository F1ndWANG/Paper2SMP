from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import DATA_DIR, ensure_data_dirs


def slugify(value: str, fallback: str = "paper") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", value).strip("-").lower()
    return cleaned[:90] or fallback


def paper_file_id(paper_id: str) -> str:
    return slugify(paper_id.replace(":", "-"), "paper")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_latest_papers(papers: list[dict[str, Any]]) -> Path:
    ensure_data_dirs()
    dated = DATA_DIR / "papers" / f"{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    write_json(dated, papers)
    return write_json(DATA_DIR / "papers" / "latest.json", papers)


def save_ranked(rows: list[dict[str, Any]]) -> Path:
    ensure_data_dirs()
    return write_json(DATA_DIR / "papers" / "ranked_latest.json", rows)

