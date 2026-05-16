from __future__ import annotations

import urllib.request
from pathlib import Path

from ..config import DATA_DIR
from ..models import PaperMeta, ParsedPaper
from ..storage import paper_file_id, write_json
from .figure_extractor import FigureExtractor
from .section_extractor import SectionExtractor
from .table_extractor import TableExtractor


class PdfParser:
    def __init__(self) -> None:
        self.extractor = SectionExtractor()
        self.figure_extractor = FigureExtractor()
        self.table_extractor = TableExtractor()

    def download_pdf(self, paper: PaperMeta) -> Path | None:
        if not paper.pdf_url:
            return None
        path = DATA_DIR / "pdfs" / f"{paper_file_id(paper.paper_id)}.pdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > 0:
            return path
        request = urllib.request.Request(paper.pdf_url, headers={"User-Agent": "Paper2Wechat/0.1"})
        with urllib.request.urlopen(request, timeout=45) as response:
            path.write_bytes(response.read())
        return path

    def parse(self, paper: PaperMeta, pdf_path: Path | None = None) -> ParsedPaper:
        page_texts: list[str] = []
        if pdf_path and pdf_path.exists():
            page_texts = self._extract_page_texts(pdf_path)
        text = "\n\n".join(page_texts)
        sections = self.extractor.extract(text) if text else {}
        figures = self.figure_extractor.extract(text) if text else []
        if pdf_path and page_texts:
            model_figure = self.figure_extractor.extract_model_figure(page_texts, pdf_path, paper.paper_id)
            if model_figure:
                figures.insert(0, model_figure)
        parsed = ParsedPaper(
            paper_id=paper.paper_id,
            title=paper.title,
            abstract=paper.abstract,
            introduction=sections.get("introduction", paper.abstract),
            related_work=sections.get("related_work", ""),
            method=sections.get("method", ""),
            experiments=sections.get("experiments", ""),
            ablation=sections.get("ablation", ""),
            limitations=sections.get("limitations", ""),
            conclusion=sections.get("conclusion", ""),
            figures=figures,
            tables=self.table_extractor.extract(text) if text else [],
        )
        write_json(DATA_DIR / "parsed" / f"{paper_file_id(paper.paper_id)}.json", parsed.to_dict())
        return parsed

    def _extract_text(self, pdf_path: Path) -> str:
        return "\n\n".join(self._extract_page_texts(pdf_path))

    def _extract_page_texts(self, pdf_path: Path) -> list[str]:
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError:
            return []
        reader = PdfReader(str(pdf_path))
        pages = []
        for page in reader.pages[:30]:
            pages.append(page.extract_text() or "")
        return pages
