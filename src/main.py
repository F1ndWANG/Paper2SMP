from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import DATA_DIR, runtime_settings
from .models import PaperMeta
from .storage import read_json, write_json
from .workflow import Paper2WechatWorkflow
from .publisher.wechat_client import WechatClient
from .publisher.status_monitor import StatusMonitor


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paper2wechat", description="AI paper to WeChat article automation")
    sub = parser.add_subparsers(dest="command", required=True)

    collect = sub.add_parser("collect", help="Collect recent papers")
    collect.add_argument("--topic")
    collect.add_argument("--query")
    collect.add_argument("--days", type=int, default=7)
    collect.add_argument("--sources", nargs="+", default=["arxiv"])
    collect.add_argument("--max-results", type=int, default=50)

    rank = sub.add_parser("rank", help="Rank collected papers")
    rank.add_argument("--input", default=str(DATA_DIR / "papers" / "latest.json"))
    rank.add_argument("--top-k", type=int, default=5)

    read = sub.add_parser("read", help="Download and parse one paper from latest collection")
    read.add_argument("--paper-id", required=True)
    read.add_argument("--depth", default="deep")

    write = sub.add_parser("write", help="Generate a WeChat Markdown article")
    write.add_argument("--paper-id", required=True)
    write.add_argument("--template", default="wechat_deep_read")
    write.add_argument("--style", default="technical_readable")

    draft = sub.add_parser("wechat-draft", help="Create a WeChat draft or dry-run draft")
    draft.add_argument("--article", required=True)
    draft.add_argument("--cover")
    draft.add_argument("--real", action="store_true", help="Create a real WeChat draft with configured credentials")

    auto = sub.add_parser("auto-publish", help="Run the full workflow")
    auto.add_argument("--topic")
    auto.add_argument("--query")
    auto.add_argument("--paper-url")
    auto.add_argument("--days", type=int, default=7)
    auto.add_argument("--sources", nargs="+", default=["arxiv"])
    auto.add_argument("--top-k", type=int, default=5)
    auto.add_argument("--create-draft", action="store_true", help="Create a real WeChat draft but do not publish")
    auto.add_argument("--auto-publish", action="store_true")
    auto.add_argument("--no-publish", action="store_true")

    topic_draft = sub.add_parser("draft", help="Generate an article and create a WeChat draft")
    topic_draft.add_argument("--topic", default="latest_ai")
    topic_draft.add_argument("--query")
    topic_draft.add_argument("--paper-url")
    topic_draft.add_argument("--days", type=int, default=7)
    topic_draft.add_argument("--top-k", type=int, default=5)
    topic_draft.add_argument("--dry-run", action="store_true", help="Generate locally without creating a real draft")

    sub.add_parser("check-config", help="Check local runtime configuration")
    sub.add_parser("preflight", help="Check config, DeepSeek/OpenAI connectivity, and WeChat token")

    publish_article = sub.add_parser("wechat-publish", help="Publish an existing generated article JSON")
    publish_article.add_argument("--article-json", required=True)
    publish_article.add_argument("--draft-only", action="store_true", help="Create a real draft without submitting publish")
    publish_article.add_argument("--publish", action="store_true", help="Create draft and submit publish")
    publish_article.add_argument("--dry-run", action="store_true", help="Validate and simulate without calling WeChat")

    update_draft = sub.add_parser("wechat-update-draft", help="Update an existing WeChat draft from generated article JSON")
    update_draft.add_argument("--article-json", required=True)
    update_draft.add_argument("--media-id", required=True)
    update_draft.add_argument("--index", type=int, default=0)
    update_draft.add_argument("--dry-run", action="store_true", help="Validate and simulate without calling WeChat")

    status = sub.add_parser("publish-status", help="Query WeChat publish status")
    status.add_argument("--publish-id", required=True)

    publish_draft = sub.add_parser("publish-draft", help="Submit an existing WeChat draft media_id")
    publish_draft.add_argument("--media-id", required=True)

    sub.add_parser("published-index", help="Show published index")
    return parser


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    workflow = Paper2WechatWorkflow()

    if args.command == "collect":
        papers = workflow.collect(args.topic, args.query, args.days, args.sources, args.max_results)
        print(json.dumps({"count": len(papers), "output": str(DATA_DIR / "papers" / "latest.json")}, ensure_ascii=False, indent=2))
        return

    if args.command == "rank":
        papers = workflow.load_papers_file(Path(args.input))
        rows = workflow.rank(papers, top_k=args.top_k)
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    if args.command == "read":
        paper = _find_paper(args.paper_id)
        path = workflow.read(paper)
        print(json.dumps({"paper_id": args.paper_id, "parsed": str(path)}, ensure_ascii=False, indent=2))
        return

    if args.command == "write":
        paper = _find_paper(args.paper_id)
        article, md_path, html_path = workflow.write_article(paper)
        print(json.dumps({"paper_id": paper.paper_id, "markdown": str(md_path), "html": str(html_path), "word_count": article.word_count}, ensure_ascii=False, indent=2))
        return

    if args.command == "wechat-draft":
        md_path = Path(args.article)
        markdown = md_path.read_text(encoding="utf-8")
        paper = PaperMeta(
            paper_id=md_path.stem,
            title=md_path.stem,
            authors=[],
            abstract="",
            source="local",
            url="",
            pdf_url=None,
            published_at="",
            updated_at=None,
            categories=[],
            keywords=[],
        )
        article, _, _ = workflow.write_article(paper)
        article.markdown = markdown
        article.html = workflow.renderer.render(markdown)
        article.cover_path = args.cover
        report = workflow.draft_or_publish(article, article.html, real_wechat=args.real, publish=False)
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return

    if args.command == "auto-publish":
        result = workflow.auto_publish(
            topic=args.topic,
            query=args.query,
            paper_url=args.paper_url,
            days=args.days,
            sources=args.sources,
            top_k=args.top_k,
            auto_publish=args.auto_publish and not args.no_publish,
            create_draft=args.create_draft and not args.no_publish and not args.auto_publish,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if args.command == "draft":
        result = workflow.create_topic_draft(
            topic=args.topic,
            query=args.query,
            paper_url=args.paper_url,
            days=args.days,
            top_k=args.top_k,
            dry_run=args.dry_run,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if args.command == "check-config":
        print(json.dumps(runtime_settings(), ensure_ascii=False, indent=2))
        return

    if args.command == "preflight":
        print(json.dumps(workflow.preflight(), ensure_ascii=False, indent=2))
        return

    if args.command == "wechat-publish":
        if not args.draft_only and not args.publish:
            raise SystemExit("Use --draft-only or --publish.")
        if args.draft_only and args.publish:
            raise SystemExit("Use only one of --draft-only or --publish.")
        result = workflow.publish_existing_article(
            Path(args.article_json),
            real_wechat=not args.dry_run,
            publish=args.publish,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if args.command == "wechat-update-draft":
        result = workflow.update_existing_draft(
            Path(args.article_json),
            media_id=args.media_id,
            real_wechat=not args.dry_run,
            index=args.index,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    if args.command == "publish-status":
        client = WechatClient(dry_run=False)
        print(json.dumps(client.get_publish_status(args.publish_id), ensure_ascii=False, indent=2))
        return

    if args.command == "publish-draft":
        client = WechatClient(dry_run=False)
        publish_id = client.publish_draft(args.media_id)
        status_payload = StatusMonitor(client).wait(publish_id)
        print(json.dumps({"publish_id": publish_id, "status": status_payload}, ensure_ascii=False, indent=2))
        return

    if args.command == "published-index":
        print(json.dumps(read_json(DATA_DIR / "published_index.json", {}), ensure_ascii=False, indent=2))
        return


def _find_paper(paper_id: str) -> PaperMeta:
    papers = read_json(DATA_DIR / "papers" / "latest.json", [])
    for item in papers:
        if item.get("paper_id") == paper_id:
            return PaperMeta.from_dict(item)
    ranked = read_json(DATA_DIR / "papers" / "ranked_latest.json", [])
    for row in ranked:
        paper = row.get("paper", {})
        if paper.get("paper_id") == paper_id:
            return PaperMeta.from_dict(paper)
    raise SystemExit(f"Paper not found in latest data: {paper_id}")


if __name__ == "__main__":
    main()
