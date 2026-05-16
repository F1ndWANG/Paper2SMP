from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT_DIR / "configs"


def load_dotenv(path: Path | None = None) -> None:
    env_path = path or ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


load_dotenv()

DATA_DIR = Path(os.getenv("PAPER2WECHAT_DATA_DIR", ROOT_DIR / "data"))


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "PyYAML is required for YAML config parsing. Run: pip install -r requirements.txt"
        ) from exc
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def ensure_data_dirs() -> None:
    for name in [
        "papers",
        "pdfs",
        "parsed",
        "notes",
        "articles",
        "rendered",
        "covers",
        "publish_logs",
        "run_logs",
        "assets",
    ]:
        (DATA_DIR / name).mkdir(parents=True, exist_ok=True)
    published_index = DATA_DIR / "published_index.json"
    if not published_index.exists():
        published_index.write_text("{}", encoding="utf-8")


def topic_to_query(topic: str | None, query: str | None) -> tuple[str, dict[str, Any]]:
    if query:
        return query, {}
    if not topic:
        raise ValueError("Either --topic or --query is required.")
    topics = load_yaml(CONFIG_DIR / "topics.yaml").get("topics", {})
    if topic not in topics:
        known = ", ".join(sorted(topics))
        raise ValueError(f"Unknown topic '{topic}'. Known topics: {known}")
    spec = topics[topic]
    return " OR ".join(spec.get("keywords", [])), spec


def get_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def runtime_settings() -> dict[str, Any]:
    return {
        "data_dir": str(DATA_DIR),
        "openai_api_key_configured": bool(os.getenv("OPENAI_API_KEY")),
        "openai_model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "wechat_configured": bool(os.getenv("WECHAT_APPID") and os.getenv("WECHAT_APPSECRET")),
        "dry_run": get_bool_env("PAPER2WECHAT_DRY_RUN", True),
    }
