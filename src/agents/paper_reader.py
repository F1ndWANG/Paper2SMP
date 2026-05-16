from __future__ import annotations

from textwrap import shorten

from ..models import ParsedPaper


class PaperReader:
    def read(self, paper: ParsedPaper) -> dict:
        evidence = []
        for section_name in ["abstract", "introduction", "method", "experiments", "limitations", "conclusion"]:
            text = getattr(paper, section_name, "")
            if text:
                evidence.append(
                    {
                        "section": section_name,
                        "text": shorten(" ".join(text.split()), width=900, placeholder="..."),
                    }
                )
        return {
            "title": paper.title,
            "abstract": paper.abstract,
            "evidence": evidence,
        }
