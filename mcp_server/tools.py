from __future__ import annotations

from pathlib import Path

from src.config import DATA_DIR
from src.workflow import Paper2WechatWorkflow


DEFAULT_SOURCES = ["arxiv", "semantic_scholar"]


def preflight() -> dict:
    return Paper2WechatWorkflow().preflight()


def generate_article(
    topic: str | None = None,
    query: str | None = None,
    paper_url: str | None = None,
    days: int = 7,
    top_k: int = 5,
    sources: list[str] | None = None,
) -> dict:
    return Paper2WechatWorkflow().auto_publish(
        topic=topic,
        query=query,
        paper_url=paper_url,
        days=days,
        sources=sources or DEFAULT_SOURCES,
        top_k=top_k,
        auto_publish=False,
        create_draft=False,
    )


def create_wechat_draft(
    topic: str | None = None,
    query: str | None = None,
    paper_url: str | None = None,
    days: int = 7,
    top_k: int = 5,
    sources: list[str] | None = None,
) -> dict:
    return Paper2WechatWorkflow().create_topic_draft(
        topic=topic or "latest_ai",
        query=query,
        paper_url=paper_url,
        days=days,
        top_k=top_k,
        dry_run=False,
    )


def publish_wechat_article(
    topic: str | None = None,
    query: str | None = None,
    paper_url: str | None = None,
    days: int = 7,
    top_k: int = 5,
    sources: list[str] | None = None,
) -> dict:
    return Paper2WechatWorkflow().auto_publish(
        topic=topic,
        query=query,
        paper_url=paper_url,
        days=days,
        sources=sources or DEFAULT_SOURCES,
        top_k=top_k,
        auto_publish=True,
        create_draft=False,
    )


def publish_existing_article(article_json: str, publish: bool = False) -> dict:
    return Paper2WechatWorkflow().publish_existing_article(
        Path(article_json),
        real_wechat=True,
        publish=publish,
    )


def update_existing_draft(article_json: str, media_id: str, index: int = 0) -> dict:
    return Paper2WechatWorkflow().update_existing_draft(
        Path(article_json),
        media_id=media_id,
        real_wechat=True,
        index=index,
    )


def auto_publish_article(topic: str | None = None, query: str | None = None, days: int = 7, auto_publish: bool = False) -> dict:
    return Paper2WechatWorkflow().auto_publish(
        topic=topic,
        query=query,
        days=days,
        sources=DEFAULT_SOURCES,
        auto_publish=auto_publish,
    )


def collect_papers(topic: str | None = None, query: str | None = None, days: int = 7) -> dict:
    papers = Paper2WechatWorkflow().collect(topic=topic, query=query, days=days, sources=DEFAULT_SOURCES, max_results=25)
    return {"count": len(papers), "output": str(DATA_DIR / "papers" / "latest.json")}


def rank_latest_papers(top_k: int = 5) -> dict:
    workflow = Paper2WechatWorkflow()
    papers = workflow.load_papers_file(Path(DATA_DIR / "papers" / "latest.json"))
    return {"rows": workflow.rank(papers, top_k=top_k)}
