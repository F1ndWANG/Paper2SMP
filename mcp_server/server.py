from __future__ import annotations

from .tools import (
    auto_publish_article,
    collect_papers,
    create_wechat_draft,
    generate_article,
    preflight,
    publish_existing_article,
    publish_wechat_article,
    rank_latest_papers,
    update_existing_draft,
)


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as exc:
        raise SystemExit("Install MCP support first: pip install mcp") from exc

    mcp = FastMCP("paper2wechat")

    @mcp.tool()
    def preflight_tool() -> dict:
        """Check DeepSeek/OpenAI and WeChat credentials before draft or publish."""
        return preflight()

    @mcp.tool()
    def generate_article_tool(
        topic: str | None = None,
        query: str | None = None,
        paper_url: str | None = None,
        days: int = 7,
        top_k: int = 5,
    ) -> dict:
        """Generate a WeChat-ready article locally without calling WeChat publish APIs."""
        return generate_article(topic=topic, query=query, paper_url=paper_url, days=days, top_k=top_k)

    @mcp.tool()
    def create_wechat_draft_tool(
        topic: str | None = None,
        query: str | None = None,
        paper_url: str | None = None,
        days: int = 7,
        top_k: int = 5,
    ) -> dict:
        """Generate an article and create a real WeChat draft without publishing."""
        return create_wechat_draft(topic=topic, query=query, paper_url=paper_url, days=days, top_k=top_k)

    @mcp.tool()
    def publish_wechat_article_tool(
        topic: str | None = None,
        query: str | None = None,
        paper_url: str | None = None,
        days: int = 7,
        top_k: int = 5,
    ) -> dict:
        """Generate an article, create a WeChat draft, and submit it for publish."""
        return publish_wechat_article(topic=topic, query=query, paper_url=paper_url, days=days, top_k=top_k)

    @mcp.tool()
    def publish_existing_article_tool(article_json: str, publish: bool = False) -> dict:
        """Create a WeChat draft or publish from an already generated data/articles/*.json file."""
        return publish_existing_article(article_json=article_json, publish=publish)

    @mcp.tool()
    def update_existing_draft_tool(article_json: str, media_id: str, index: int = 0) -> dict:
        """Replace an existing WeChat draft article with a generated article JSON."""
        return update_existing_draft(article_json=article_json, media_id=media_id, index=index)

    @mcp.tool()
    def auto_publish_article_tool(
        topic: str | None = "llm_post_training",
        query: str | None = None,
        days: int = 7,
        auto_publish: bool = False,
    ) -> dict:
        return auto_publish_article(topic=topic, query=query, days=days, auto_publish=auto_publish)

    @mcp.tool()
    def collect_papers_tool(topic: str | None = "llm_post_training", query: str | None = None, days: int = 7) -> dict:
        return collect_papers(topic=topic, query=query, days=days)

    @mcp.tool()
    def rank_latest_papers_tool(top_k: int = 5) -> dict:
        return rank_latest_papers(top_k=top_k)

    mcp.run()


if __name__ == "__main__":
    main()
