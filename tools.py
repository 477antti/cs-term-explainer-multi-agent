from __future__ import annotations

import json
from pathlib import Path


class GlossaryTool:
    """Local JSON-backed glossary lookup tool."""

    def __init__(self, glossary_path: str | Path) -> None:
        self.glossary_path = Path(glossary_path)
        self._glossary = self._load_glossary()

    def _load_glossary(self) -> dict[str, str]:
        if not self.glossary_path.exists():
            raise FileNotFoundError(f"Glossary file not found: {self.glossary_path}")
        data = json.loads(self.glossary_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Glossary must be a JSON object of term -> definition")
        normalized: dict[str, str] = {}
        for k, v in data.items():
            if isinstance(k, str) and isinstance(v, str):
                normalized[k.strip().lower()] = v.strip()
        return normalized

    def lookup(self, term: str) -> str | None:
        return self._glossary.get(term.strip().lower())


class AgentOutputError(RuntimeError):
    """Raised when an agent response cannot be parsed into required JSON format."""


def extract_json_text(raw_text: str) -> str:
    """Best-effort extraction for JSON body from model output."""
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text
