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


class PedagogyPlanItem(BaseModel):
    term: str
    difficulty_level: str
    explanation_strategy: str
    teaching_focus: str

    @field_validator("difficulty_level")
    @classmethod
    def validate_difficulty_level(cls, value: str) -> str:
        allowed = {"beginner", "intermediate", "advanced"}
        v = value.strip().lower()
        if v not in allowed:
            raise ValueError(f"difficulty_level must be one of: {sorted(allowed)}")
        return v

    @field_validator("explanation_strategy")
    @classmethod
    def validate_strategy(cls, value: str) -> str:
        allowed = {"definition_first", "analogy_first", "example_first"}
        v = value.strip().lower()
        if v not in allowed:
            raise ValueError(f"explanation_strategy must be one of: {sorted(allowed)}")
        return v


class PedagogyPlanPayload(BaseModel):
    plans: list[PedagogyPlanItem]


class ExplanationPayload(BaseModel):
    terms: list[ExplainedTerm]


class ReviewResult(BaseModel):
    approved: bool
    feedback: str = ""


class FinalResult(BaseModel):
    input_text: str
    pedagogy_plan: list[PedagogyPlanItem]
    terms: list[ExplainedTerm]
    review: ReviewResult
    revision_rounds: int = Field(ge=0, le=1)
