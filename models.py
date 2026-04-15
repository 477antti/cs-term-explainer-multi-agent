from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class TermSelection(BaseModel):
    terms: list[str] = Field(min_length=3, max_length=5)

    @field_validator("terms")
    @classmethod
    def normalize_terms(cls, terms: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for term in terms:
            t = term.strip()
            if not t:
                continue
            key = t.lower()
            if key not in seen:
                seen.add(key)
                cleaned.append(t)
        if len(cleaned) < 3 or len(cleaned) > 5:
            raise ValueError("terms must contain between 3 and 5 unique non-empty terms")
        return cleaned


class ExplainedTerm(BaseModel):
    term: str
    simple_explanation: str
    analogy_or_example: str
    context_role: str


class ExplanationPayload(BaseModel):
    terms: list[ExplainedTerm]


class ReviewResult(BaseModel):
    approved: bool
    feedback: str = ""


class FinalResult(BaseModel):
    input_text: str
    terms: list[ExplainedTerm]
    review: ReviewResult
    revision_rounds: int = Field(ge=0, le=1)
