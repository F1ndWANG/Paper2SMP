from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from .collectors import ArxivCollector, HFPapersCollector, OpenReviewCollector, SemanticScholarCollector
from .config import DATA_DIR, ensure_data_dirs, topic_to_query
from .models import ArticleDraft, PaperMeta
from .logger import RunLogger
from .parser import PdfParser
from .ranking import Deduplicator, PaperScorer
from .renderer import CoverGenerator, HtmlValidator, MarkdownToWechatRenderer
from .agents import ArticleWriter
from .publisher import DraftService, PublishService, WechatClient
from .safety import QualityGate
from .storage import paper_file_id, read_json, save_latest_papers, save_ranked, write_json
from .llm_client import LLMClient


class Paper2WechatWorkflow:
    def __init__(self) -> None:
        ensure_data_dirs()
        self.arxiv = ArxivCollector()
        self.deduplicator = Deduplicator()
        self.scorer = PaperScorer(deduplicator=self.deduplicator)
        self.parser = PdfParser()
        self.writer = ArticleWriter()
        self.renderer = MarkdownToWechatRenderer()
        self.validator = HtmlValidator()
        self.cover_generator = CoverGenerator()
        self.quality_gate = QualityGate()

    def collect(
        self,
        topic: str | None = None,
        query: str | None = None,
        days: int = 7,
        sources: list[str] | None = None,
        max_results: int = 50,
    ) -> list[PaperMeta]:
        query_text, topic_spec = topic_to_query(topic, query)
        sources = sources or ["arxiv"]
        papers: list[PaperMeta] = []
        if "arxiv" in sources:
            try:
                papers.extend(
                    self.arxiv.search(
                        query_text,
                        days=days,
                        max_results=max_results,
                        categories=topic_spec.get("arxiv_categories") if topic_spec else None,
                    )
                )
            except Exception:
                cached = read_json(DATA_DIR / "papers" / "latest.json", [])
                papers.extend(PaperMeta.from_dict(item) for item in cached)
        if "openreview" in sources:
            papers.extend(OpenReviewCollector().search(query=query_text, max_results=max_results))
        if "hf_papers" in sources:
            papers.extend(HFPapersCollector().search_daily(query=query_text, max_results=max_results))
        papers = self.deduplicator.dedupe(papers)
        if "semantic_scholar" in sources:
            papers = SemanticScholarCollector().enrich(papers)
        save_latest_papers([paper.to_dict() for paper in papers])
        return papers

    def rank(self, papers: list[PaperMeta], top_k: int = 5) -> list[dict]:
        ranked = self.scorer.rank(papers, top_k=top_k)
        rows = [
            {
                "paper": paper.to_dict(),
                "score": score.to_dict(),
                "paper_id": paper.paper_id,
                "title": paper.title,
                "total_score": score.total_score,
                "reasons": score.reasons,
            }
            for paper, score in ranked
        ]
        save_ranked(rows)
        return rows

    def read(self, paper: PaperMeta) -> Path:
        pdf_path = self.parser.download_pdf(paper)
        parsed = self.parser.parse(paper, pdf_path)
        return DATA_DIR / "parsed" / f"{paper_file_id(paper.paper_id)}.json"

    def write_article(self, paper: PaperMeta) -> tuple[ArticleDraft, Path, Path]:
        score = self.scorer.score(paper)
        pdf_path = self.parser.download_pdf(paper)
        parsed = self.parser.parse(paper, pdf_path)
        article = self.writer.write(paper, score, parsed)
        html = self.renderer.render(article.markdown)
        article.html = html
        cover_topic = self.cover_generator.infer_topic(paper.title, paper.abstract, paper.categories)
        article.cover_path = self.cover_generator.generate(paper.title, cover_topic)
        base = paper_file_id(paper.paper_id)
        md_path = DATA_DIR / "articles" / f"{base}.md"
        html_path = DATA_DIR / "rendered" / f"{base}.html"
        md_path.write_text(article.markdown, encoding="utf-8")
        html_path.write_text(html, encoding="utf-8")
        write_json(DATA_DIR / "articles" / f"{base}.json", article.to_dict())
        return article, md_path, html_path

    def draft_or_publish(self, article: ArticleDraft, html: str, real_wechat: bool = False, publish: bool = False):
        client = WechatClient(dry_run=not real_wechat)
        if real_wechat and not client.configured:
            raise RuntimeError("Real publishing requires WECHAT_APPID and WECHAT_APPSECRET.")
        if real_wechat and article.cover_path:
            suffix = Path(article.cover_path).suffix.lower()
            if suffix not in {".jpg", ".jpeg", ".png"}:
                raise RuntimeError("Real WeChat publishing requires a JPG or PNG cover. Install Pillow to generate PNG covers.")
        cover_media_id = client.upload_cover_image(article.cover_path or "")
        draft_media_id = DraftService(client).create(article, html, cover_media_id)
        return PublishService(client).publish(article, draft_media_id, do_publish=publish)

    def create_topic_draft(
        self,
        topic: str | None = "latest_ai",
        query: str | None = None,
        paper_url: str | None = None,
        days: int = 7,
        top_k: int = 5,
        dry_run: bool = False,
    ) -> dict:
        return self.auto_publish(
            topic=topic if not query and not paper_url else None,
            query=query,
            paper_url=paper_url,
            days=days,
            sources=["arxiv", "semantic_scholar"],
            top_k=top_k,
            auto_publish=False,
            create_draft=not dry_run,
        )

    def publish_existing_article(self, article_path: Path, real_wechat: bool, publish: bool):
        payload = read_json(article_path, {})
        if not payload:
            raise RuntimeError(f"Article JSON not found or empty: {article_path}")
        article = ArticleDraft.from_dict(payload)
        article.markdown = self.writer._sanitize_publish_text(article.markdown)
        html = self.renderer.render(article.markdown)
        article.html = html
        validation = self.validator.validate(html)
        if not validation["passed"]:
            raise RuntimeError(f"HTML validation failed: {validation}")
        from .models import ParsedPaper

        parsed_payload = read_json(DATA_DIR / "parsed" / f"{paper_file_id(article.paper_id)}.json", {})
        if parsed_payload:
            quality = self.quality_gate.check(article, ParsedPaper(**parsed_payload), article_path=article_path)
            if not quality.passed:
                raise RuntimeError(f"Quality gate failed: {quality.to_dict()}")
        else:
            quality = None
        report = self.draft_or_publish(article, html, real_wechat=real_wechat, publish=publish)
        return {
            "article": {
                "paper_id": article.paper_id,
                "title": article.title,
                "author": article.author,
                "word_count": article.word_count,
                "source_url": article.source_url,
            },
            "quality": quality.to_dict() if quality else None,
            "html_validation": validation,
            "publish": report.to_dict(),
        }

    def update_existing_draft(self, article_path: Path, media_id: str, real_wechat: bool = True, index: int = 0) -> dict:
        payload = read_json(article_path, {})
        if not payload:
            raise RuntimeError(f"Article JSON not found or empty: {article_path}")
        article = ArticleDraft.from_dict(payload)
        article.markdown = self.writer._sanitize_publish_text(article.markdown)
        html = self.renderer.render(article.markdown)
        article.html = html
        validation = self.validator.validate(html)
        if not validation["passed"]:
            raise RuntimeError(f"HTML validation failed: {validation}")
        if real_wechat and article.cover_path:
            suffix = Path(article.cover_path).suffix.lower()
            if suffix not in {".jpg", ".jpeg", ".png"}:
                raise RuntimeError("Real WeChat draft update requires a JPG or PNG cover.")
        from .models import ParsedPaper

        parsed_payload = read_json(DATA_DIR / "parsed" / f"{paper_file_id(article.paper_id)}.json", {})
        if parsed_payload:
            quality = self.quality_gate.check(article, ParsedPaper(**parsed_payload), article_path=article_path)
            if not quality.passed:
                raise RuntimeError(f"Quality gate failed: {quality.to_dict()}")
        else:
            quality = None
        client = WechatClient(dry_run=not real_wechat)
        if real_wechat and not client.configured:
            raise RuntimeError("Real draft update requires WECHAT_APPID and WECHAT_APPSECRET.")
        cover_media_id = client.upload_cover_image(article.cover_path or "")
        update_response = DraftService(client).update(article, html, cover_media_id, media_id=media_id, index=index)
        return {
            "article": {
                "paper_id": article.paper_id,
                "title": article.title,
                "author": article.author,
                "word_count": article.word_count,
                "source_url": article.source_url,
            },
            "quality": quality.to_dict() if quality else None,
            "html_validation": validation,
            "draft_update": {
                "status": "draft_updated",
                "media_id": media_id,
                "index": index,
                "response": update_response,
            },
        }

    def preflight(self) -> dict:
        result = {
            "config": {},
            "llm": {"ok": False, "error": None},
            "wechat": {"ok": False, "error": None},
        }
        from .config import runtime_settings

        result["config"] = runtime_settings()
        try:
            response = LLMClient().complete("你只输出OK。", "测试连通性，只输出OK。", max_tokens=100)
            result["llm"]["ok"] = bool(response and response.strip())
        except Exception as exc:
            result["llm"]["error"] = str(exc)
        try:
            token = WechatClient(dry_run=False).get_access_token()
            result["wechat"]["ok"] = bool(token)
        except Exception as exc:
            result["wechat"]["error"] = str(exc)
        result["ok"] = bool(result["llm"]["ok"] and result["wechat"]["ok"])
        return result

    def auto_publish(
        self,
        topic: str | None = None,
        query: str | None = None,
        paper_url: str | None = None,
        days: int = 7,
        sources: list[str] | None = None,
        top_k: int = 5,
        auto_publish: bool = False,
        create_draft: bool = False,
    ) -> dict:
        run_logger = RunLogger(uuid4().hex)
        real_wechat = auto_publish or create_draft
        run_logger.event(
            "auto_publish",
            "started",
            {"topic": topic, "query": query, "paper_url": paper_url, "auto_publish": auto_publish, "create_draft": create_draft},
        )
        if paper_url:
            paper = self.arxiv.from_url(paper_url)
            ranked_rows = self.rank([paper], top_k=1)
        else:
            papers = self.collect(topic=topic, query=query, days=days, sources=sources, max_results=max(10, top_k * 5))
            run_logger.event("collect", "completed", {"count": len(papers)})
            ranked_rows = self.rank(papers, top_k=top_k)
            run_logger.event("rank", "completed", {"count": len(ranked_rows)})
            if not ranked_rows:
                raise RuntimeError("No papers found.")
            paper = PaperMeta.from_dict(ranked_rows[0]["paper"])
        run_logger.event("select_paper", "completed", {"paper_id": paper.paper_id, "title": paper.title})
        article, md_path, html_path = self.write_article(paper)
        run_logger.event("write_article", "completed", {"markdown": str(md_path), "html": str(html_path)})
        parsed_payload = read_json(DATA_DIR / "parsed" / f"{paper_file_id(paper.paper_id)}.json", {})
        from .models import ParsedPaper

        quality = self.quality_gate.check(article, ParsedPaper(**parsed_payload), article_path=md_path)
        validation = self.validator.validate(article.html or "")
        run_logger.event("quality_gate", "completed", {"passed": quality.passed, "html_passed": validation["passed"]})
        if not quality.passed or not validation["passed"]:
            if real_wechat:
                run_logger.event("publish", "blocked", {"quality": quality.to_dict(), "html_validation": validation})
                return {
                    "paper": paper.to_dict(),
                    "ranked_candidates": self._ranked_summary(ranked_rows),
                    "article_markdown": str(md_path),
                    "article_html": str(html_path),
                    "quality": quality.to_dict(),
                    "html_validation": validation,
                    "publish": {"status": "blocked_by_quality_gate"},
                    "run_log": str(run_logger.path),
                }
            auto_publish = False
            real_wechat = False
        publish_report = self.draft_or_publish(article, article.html or "", real_wechat=real_wechat, publish=auto_publish)
        run_logger.event("publish", "completed", publish_report.to_dict())
        next_action = self._next_action(publish_report.to_dict(), real_wechat=real_wechat, publish=auto_publish)
        return {
            "paper": paper.to_dict(),
            "ranked_candidates": self._ranked_summary(ranked_rows),
            "article_markdown": str(md_path),
            "article_html": str(html_path),
            "quality": quality.to_dict(),
            "html_validation": validation,
            "publish": publish_report.to_dict(),
            "next_action": next_action,
            "run_log": str(run_logger.path),
        }

    def load_papers_file(self, path: Path) -> list[PaperMeta]:
        payload = read_json(path, [])
        return [PaperMeta.from_dict(item) for item in payload]

    def _ranked_summary(self, rows: list[dict]) -> list[dict]:
        summary = []
        for row in rows[:10]:
            paper = row.get("paper", {})
            summary.append(
                {
                    "paper_id": row.get("paper_id") or paper.get("paper_id"),
                    "title": row.get("title") or paper.get("title"),
                    "total_score": row.get("total_score"),
                    "url": paper.get("url"),
                    "published_at": paper.get("published_at"),
                    "reasons": row.get("reasons", []),
                }
            )
        return summary

    def _next_action(self, publish_report: dict, real_wechat: bool, publish: bool) -> str:
        status = publish_report.get("status")
        media_id = publish_report.get("draft_media_id")
        if real_wechat and not publish and status == "draft_created":
            return f"草稿已创建，请到微信公众号后台草稿箱检查并手动发布。draft_media_id={media_id}"
        if real_wechat and publish and status == "success":
            return "文章已提交发布成功。"
        if real_wechat and status == "failed":
            return f"微信接口失败：{publish_report.get('error')}"
        return "本地 dry-run 已完成，未调用真实微信草稿或发布接口。"
