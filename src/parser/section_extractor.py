from __future__ import annotations

import re


class SectionExtractor:
    section_aliases = {
        "introduction": ["introduction", "background"],
        "related_work": ["related work", "preliminaries"],
        "method": ["method", "approach", "methodology", "model"],
        "experiments": ["experiment", "experiments", "evaluation", "results"],
        "ablation": ["ablation", "analysis"],
        "limitations": ["limitation", "limitations", "discussion"],
        "conclusion": ["conclusion", "conclusions"],
    }

    def extract(self, text: str) -> dict[str, str]:
        normalized = re.sub(r"\r\n?", "\n", text)
        headings = list(re.finditer(r"(?im)^\s*(?:\d+(?:\.\d+)*\s+)?([A-Z][A-Za-z ]{3,40})\s*$", normalized))
        sections: dict[str, str] = {key: "" for key in self.section_aliases}
        for index, heading in enumerate(headings):
            name = heading.group(1).strip().casefold()
            start = heading.end()
            end = headings[index + 1].start() if index + 1 < len(headings) else len(normalized)
            body = normalized[start:end].strip()
            target = self._target_for(name)
            if target and not sections[target]:
                sections[target] = self._trim(body)
        if not any(sections.values()):
            sections["introduction"] = self._trim(normalized[:5000])
            sections["conclusion"] = self._trim(normalized[-2500:])
        return sections

    def _target_for(self, heading: str) -> str | None:
        for target, aliases in self.section_aliases.items():
            if any(alias in heading for alias in aliases):
                return target
        return None

    def _trim(self, value: str, limit: int = 4500) -> str:
        return re.sub(r"\n{3,}", "\n\n", value).strip()[:limit]

