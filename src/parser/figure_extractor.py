from __future__ import annotations

import re
from pathlib import Path
from textwrap import shorten

from ..config import DATA_DIR
from ..storage import paper_file_id


class FigureExtractor:
    model_keywords = [
        "architecture",
        "framework",
        "overview",
        "pipeline",
        "model",
        "method",
        "approach",
        "system",
        "training",
        "inference",
        "algorithm",
    ]
    structural_keywords = [
        "architecture",
        "framework",
        "overview",
        "pipeline",
        "system",
        "block",
    ]
    chart_keywords = [
        "accuracy",
        "loss",
        "learning rate",
        "validation",
        "training accuracy",
        "training loss",
    ]

    def extract(self, text: str) -> list[dict]:
        figures: list[dict] = []
        for match in re.finditer(r"(?is)\b((?:Figure|Fig\.)\s*\d+[:.\s].{20,700})", text):
            caption = self._clean_caption(match.group(1), 500)
            figures.append(
                {
                    "caption": caption,
                    "score": self._score_text(caption),
                }
            )
            if len(figures) >= 12:
                break
        return figures

    def extract_model_figure(self, page_texts: list[str], pdf_path: Path, paper_id: str) -> dict | None:
        if not page_texts or not pdf_path.exists():
            return None
        caption_candidates = []
        fallback_candidates = []
        for index, text in enumerate(page_texts[:12]):
            if self._is_reference_page(text):
                continue
            caption = self._best_caption(text)
            score = self._score_text(caption) + 10 if caption else max(0, self._score_text(text) - 8)
            if index <= 3:
                score += 2
            if re.search(r"(?i)\b(Figure|Fig\.)\s*1\b", text):
                score += 4
            if score > 0:
                target = caption_candidates if caption else fallback_candidates
                target.append((score, index, text))
        candidates = caption_candidates or fallback_candidates
        if not candidates:
            return None
        candidates.sort(reverse=True, key=lambda row: row[0])
        _, page_index, text = candidates[0]
        caption = self._best_caption(text) or f"PDF page {page_index + 1}"
        image_path = self._render_page(pdf_path, page_index, paper_id, caption)
        if not image_path:
            return None
        return {
            "caption": caption,
            "page_number": page_index + 1,
            "image_path": str(image_path),
            "kind": "model_figure_candidate",
        }

    def _score_text(self, text: str) -> int:
        lowered = text.casefold()
        score = 0
        for keyword in self.model_keywords:
            if keyword in lowered:
                score += 3
        for keyword in self.structural_keywords:
            if keyword in lowered:
                score += 6
        for keyword in self.chart_keywords:
            if keyword in lowered:
                score -= 4
        score += min(4, len(re.findall(r"(?i)\b(Figure|Fig\.)\s*\d+", text)))
        return score

    def _best_caption(self, text: str) -> str:
        captions = []
        for match in re.finditer(r"(?is)\b((?:Figure|Fig\.)\s*\d+[:.\s].{20,700})", text):
            caption = self._clean_caption(match.group(1), 260)
            captions.append((self._score_text(caption), caption))
        if not captions:
            return ""
        captions.sort(reverse=True, key=lambda row: row[0])
        return captions[0][1]

    def _clean_caption(self, value: str, width: int) -> str:
        caption = " ".join(value.split())
        # pypdf often joins the next section after a caption; trim on common section
        # headings while keeping the actual figure sentence.
        caption = re.split(
            r"\s+(?:\d+(?:\.\d+)*\s+)?(?:Introduction|Background|Method|Approach|Experiments|Results|Conclusion|Encoder|Decoder|Attention)\b",
            caption,
            maxsplit=1,
        )[0]
        return shorten(caption, width=width, placeholder="...")

    def _is_reference_page(self, text: str) -> bool:
        if re.search(r"(?im)^\s*references\s*$", text):
            return True
        citation_lines = len(re.findall(r"(?m)^\s*\[\d+\]", text))
        if citation_lines >= 6:
            return True
        if text.casefold().count("arxiv preprint") >= 5:
            return True
        return False

    def _render_page(self, pdf_path: Path, page_index: int, paper_id: str, caption: str = "") -> Path | None:
        try:
            import fitz  # type: ignore
        except ImportError:
            return None
        output_dir = DATA_DIR / "assets"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{paper_file_id(paper_id)}-model-figure-page-{page_index + 1}.png"
        try:
            with fitz.open(str(pdf_path)) as document:
                if page_index >= document.page_count:
                    return None
                page = document.load_page(page_index)
                clip = self._figure_clip(page, caption)
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), clip=clip, alpha=False)
                pixmap.save(str(output_path))
        except Exception:
            return None
        return output_path

    def _figure_clip(self, page, caption: str):
        page_rect = page.rect
        match = re.search(r"(?i)\b(?:Figure|Fig\.)\s*\d+", caption)
        if not match:
            return page_rect
        rects = []
        for term in self._caption_search_terms(match.group(0)):
            rects = page.search_for(term)
            if rects:
                break
        if not rects:
            return page_rect
        caption_rect = rects[0]
        grouped_rect = self._grouped_figure_rect(page, caption_rect)
        if grouped_rect:
            return self._expand_rect(grouped_rect, page_rect)
        image_rect = self._nearest_image_rect(page, caption_rect)
        if image_rect:
            return self._expand_rect(image_rect, page_rect)
        drawing_rect = self._nearest_drawing_rect(page, caption_rect)
        if drawing_rect:
            return self._expand_rect(drawing_rect, page_rect)
        top = max(page_rect.y0, caption_rect.y0 - page_rect.height * 0.48)
        bottom = min(page_rect.y1, caption_rect.y1 + page_rect.height * 0.06)
        return page_rect.__class__(page_rect.x0, top, page_rect.x1, bottom)

    def _grouped_figure_rect(self, page, caption_rect):
        try:
            blocks = page.get_text("dict").get("blocks", [])
            text_blocks = page.get_text("blocks")
        except Exception:
            return None

        caption_block = None
        for block in text_blocks:
            rect = page.rect.__class__(*block[:4])
            if self._contains_rect(rect, caption_rect):
                caption_block = rect
                break
        if not caption_block:
            caption_block = caption_rect

        top_limit = max(page.rect.y0, caption_rect.y0 - page.rect.height * 0.35)
        header_limit = page.rect.y0 + page.rect.height * 0.09
        candidates = []
        for block in blocks:
            bbox = block.get("bbox")
            if not bbox:
                continue
            rect = page.rect.__class__(*bbox)
            if rect.y1 > caption_rect.y0 + 2:
                continue
            if rect.y0 < top_limit:
                continue
            if rect.y1 <= header_limit:
                continue
            candidates.append(rect)
        if not candidates:
            return None

        grouped = candidates[0]
        for rect in candidates[1:]:
            grouped = grouped | rect
        grouped = grouped | caption_block

        area = grouped.width * grouped.height
        page_area = max(1.0, page.rect.width * page.rect.height)
        if area < page_area * 0.01 or area > page_area * 0.65:
            return None
        return grouped

    def _nearest_image_rect(self, page, caption_rect):
        try:
            blocks = page.get_text("dict").get("blocks", [])
        except Exception:
            return None
        page_area = max(1.0, page.rect.width * page.rect.height)
        candidates = []
        for block in blocks:
            if block.get("type") != 1 or not block.get("bbox"):
                continue
            rect = page.rect.__class__(*block["bbox"])
            if rect.y1 > caption_rect.y0 + 2:
                continue
            if caption_rect.y0 - rect.y1 > page.rect.height * 0.72:
                continue
            area = rect.width * rect.height
            if area < page_area * 0.01:
                continue
            distance = max(0, caption_rect.y0 - rect.y1)
            candidates.append((distance, -area, rect))
        if not candidates:
            return None
        candidates.sort(key=lambda row: (row[0], row[1]))
        return candidates[0][2]

    def _nearest_drawing_rect(self, page, caption_rect):
        try:
            drawings = page.get_drawings()
        except Exception:
            return None
        page_area = max(1.0, page.rect.width * page.rect.height)
        rects = []
        for drawing in drawings:
            rect = drawing.get("rect")
            if not rect:
                continue
            if rect.y1 > caption_rect.y0 + 2:
                continue
            if caption_rect.y0 - rect.y1 > page.rect.height * 0.72:
                continue
            if rect.width < 2 or rect.height < 2:
                continue
            area = rect.width * rect.height
            if area > page_area * 0.9:
                continue
            rects.append(rect)
        if not rects:
            return None

        clusters = []
        for rect in rects:
            merged = False
            for index, cluster in enumerate(clusters):
                if self._rects_touch(cluster, rect, gap=12):
                    clusters[index] = cluster | rect
                    merged = True
                    break
            if not merged:
                clusters.append(rect)

        candidates = []
        for rect in clusters:
            area = rect.width * rect.height
            if area < page_area * 0.01:
                continue
            distance = max(0, caption_rect.y0 - rect.y1)
            candidates.append((distance, -area, rect))
        if not candidates:
            return None
        candidates.sort(key=lambda row: (row[0], row[1]))
        return candidates[0][2]

    def _rects_touch(self, left, right, gap: float) -> bool:
        return not (
            left.x1 + gap < right.x0
            or right.x1 + gap < left.x0
            or left.y1 + gap < right.y0
            or right.y1 + gap < left.y0
        )

    def _contains_rect(self, outer, inner) -> bool:
        return outer.x0 <= inner.x0 and outer.y0 <= inner.y0 and outer.x1 >= inner.x1 and outer.y1 >= inner.y1

    def _caption_search_terms(self, value: str) -> list[str]:
        match = re.match(r"(?i)\b(Figure|Fig\.)\s*(\d+)", value)
        if not match:
            return [value]
        label, number = match.groups()
        canonical = f"{label} {number}"
        return [value, canonical] if canonical != value else [value]

    def _expand_rect(self, rect, page_rect):
        margin_x = max(6, rect.width * 0.03)
        margin_y = max(6, rect.height * 0.03)
        return page_rect.__class__(
            max(page_rect.x0, rect.x0 - margin_x),
            max(page_rect.y0, rect.y0 - margin_y),
            min(page_rect.x1, rect.x1 + margin_x),
            min(page_rect.y1, rect.y1 + margin_y),
        )
