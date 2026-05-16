from __future__ import annotations

import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError

from ..models import PaperMeta


ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"


class ArxivCollector:
    endpoint = "https://export.arxiv.org/api/query"

    def search(
        self,
        query: str,
        days: int = 7,
        max_results: int = 50,
        categories: list[str] | None = None,
    ) -> list[PaperMeta]:
        search_query = self._build_query(query, categories)
        params = {
            "search_query": search_query,
            "start": "0",
            "max_results": str(max_results),
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        try:
            xml = self._fetch(url)
        except RuntimeError:
            fallback_query = self._build_query(" OR ".join(terms[:4]) if (terms := self._split_terms(query)) else query, None)
            fallback_params = {
                "search_query": fallback_query,
                "start": "0",
                "max_results": str(min(max_results, 10)),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            fallback_url = f"{self.endpoint}?{urllib.parse.urlencode(fallback_params)}"
            xml = self._fetch(fallback_url)
        root = ET.fromstring(xml)
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        papers: list[PaperMeta] = []
        for entry in root.findall(f"{ATOM}entry"):
            paper = self._parse_entry(entry)
            if days > 0 and self._parse_datetime(paper.published_at) < cutoff:
                continue
            papers.append(paper)
        return papers

    def from_url(self, paper_url: str) -> PaperMeta:
        match = re.search(r"arxiv\.org/(?:abs|pdf)/([^?#]+)", paper_url)
        if not match:
            raise ValueError("Only arXiv URLs are supported for --paper-url in the MVP.")
        arxiv_id = match.group(1).replace(".pdf", "")
        params = {"id_list": arxiv_id}
        url = f"{self.endpoint}?{urllib.parse.urlencode(params)}"
        root = ET.fromstring(self._fetch(url))
        entry = root.find(f"{ATOM}entry")
        if entry is None:
            raise ValueError(f"arXiv paper not found: {arxiv_id}")
        return self._parse_entry(entry)

    def _build_query(self, query: str, categories: list[str] | None) -> str:
        terms = self._split_terms(query)
        if terms:
            keyword_query = " OR ".join(f'all:"{term}"' for term in terms[:12])
        else:
            keyword_query = f'all:"{query}"'
        if not categories:
            return keyword_query
        category_query = " OR ".join(f"cat:{category}" for category in categories)
        return f"({keyword_query}) AND ({category_query})"

    def _split_terms(self, query: str) -> list[str]:
        return [term.strip() for term in re.split(r"\s+OR\s+", query) if term.strip()]

    def _fetch(self, url: str) -> bytes:
        last_error: Exception | None = None
        for attempt in range(4):
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Paper2Wechat/0.1 contact: local",
                    "Accept": "application/atom+xml, application/xml;q=0.9, */*;q=0.8",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=45) as response:
                    return response.read()
            except HTTPError as exc:
                last_error = exc
                if exc.code == 429 and attempt < 3:
                    time.sleep(8 * (attempt + 1))
                    continue
                break
            except (URLError, TimeoutError) as exc:
                last_error = exc
                if attempt < 3:
                    time.sleep(3 * (attempt + 1))
                    continue
                break
        raise RuntimeError(f"arXiv request failed after retries: {last_error}")

    def _parse_entry(self, entry: ET.Element) -> PaperMeta:
        arxiv_url = self._text(entry, f"{ATOM}id")
        arxiv_id = arxiv_url.rstrip("/").split("/")[-1]
        title = " ".join(self._text(entry, f"{ATOM}title").split())
        abstract = " ".join(self._text(entry, f"{ATOM}summary").split())
        authors = [
            self._text(author, f"{ATOM}name")
            for author in entry.findall(f"{ATOM}author")
            if self._text(author, f"{ATOM}name")
        ]
        categories = [
            node.attrib.get("term", "")
            for node in entry.findall(f"{ATOM}category")
            if node.attrib.get("term")
        ]
        pdf_url = None
        for link in entry.findall(f"{ATOM}link"):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href")
                break
        if pdf_url and not pdf_url.endswith(".pdf"):
            pdf_url = f"{pdf_url}.pdf"
        return PaperMeta(
            paper_id=f"arxiv:{arxiv_id}",
            title=title,
            authors=authors,
            abstract=abstract,
            source="arxiv",
            url=arxiv_url,
            pdf_url=pdf_url,
            published_at=self._text(entry, f"{ATOM}published"),
            updated_at=self._text(entry, f"{ATOM}updated"),
            categories=categories,
            keywords=[],
            venue=None,
        )

    def _text(self, node: ET.Element, path: str) -> str:
        found = node.find(path)
        return found.text.strip() if found is not None and found.text else ""

    def _parse_datetime(self, value: str) -> datetime:
        if not value:
            return datetime.min.replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
