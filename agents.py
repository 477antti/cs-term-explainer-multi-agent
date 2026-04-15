from __future__ import annotations

import json
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from models import ExplanationPayload, FinalResult, ReviewResult, TermSelection
from prompts import (
    EXPLAINER_SYSTEM_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
    TERM_EXTRACTOR_SYSTEM_PROMPT,
)
from tools import AgentOutputError, GlossaryTool, extract_json_text


class BaseAgent:
    def __init__(self, client: OpenAI, model: str) -> None:
        self.client = client
        self.model = model

    def _json_chat(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content or ""
        try:
            return json.loads(extract_json_text(content))
        except json.JSONDecodeError as exc:
            raise AgentOutputError(f"Model returned malformed JSON: {content}") from exc


class TermExtractorAgent(BaseAgent):
    def run(self, input_text: str) -> TermSelection:
        user_prompt = (
            "Paragraph:\n"
            f"{input_text}\n\n"
            "Extract 3 to 5 terms only. Return JSON."
        )
        data = self._json_chat(TERM_EXTRACTOR_SYSTEM_PROMPT, user_prompt)
        try:
            return TermSelection.model_validate(data)
        except ValidationError as exc:
            raise AgentOutputError(f"Invalid term extractor output: {exc}") from exc


class ExplainerAgent(BaseAgent):
    def __init__(self, client: OpenAI, model: str, glossary: GlossaryTool) -> None:
        super().__init__(client, model)
        self.glossary = glossary

    def run(
        self,
        input_text: str,
        terms: list[str],
        reviewer_feedback: str | None = None,
    ) -> ExplanationPayload:
        glossary_hits: dict[str, str] = {}
        for term in terms:
            definition = self.glossary.lookup(term)
            if definition:
                glossary_hits[term] = definition

        feedback_block = f"Reviewer feedback for revision: {reviewer_feedback}" if reviewer_feedback else ""
        user_prompt = (
            f"Input paragraph:\n{input_text}\n\n"
            f"Terms to explain: {terms}\n\n"
            f"Glossary tool results (use when useful): {glossary_hits}\n\n"
            f"{feedback_block}\n"
            "Return JSON only."
        )
        data = self._json_chat(EXPLAINER_SYSTEM_PROMPT, user_prompt)
        try:
            payload = ExplanationPayload.model_validate(data)
        except ValidationError as exc:
            raise AgentOutputError(f"Invalid explainer output: {exc}") from exc

        produced_terms = {item.term.lower().strip() for item in payload.terms}
        required_terms = {t.lower().strip() for t in terms}
        if produced_terms != required_terms:
            raise AgentOutputError(
                "Explainer must return exactly the same set of terms requested"
            )
        return payload


class ReviewerAgent(BaseAgent):
    def __init__(self, client: OpenAI, model: str, glossary: GlossaryTool) -> None:
        super().__init__(client, model)
        self.glossary = glossary

    def run(self, input_text: str, explanation_payload: ExplanationPayload) -> ReviewResult:
        verification_notes: dict[str, str] = {}
        for item in explanation_payload.terms:
            definition = self.glossary.lookup(item.term)
            if definition:
                verification_notes[item.term] = definition

        user_prompt = (
            f"Input paragraph:\n{input_text}\n\n"
            f"Explanations to review:\n{explanation_payload.model_dump_json(indent=2)}\n\n"
            f"Glossary verification tool results: {verification_notes}\n\n"
            "Return JSON only."
        )
        data = self._json_chat(REVIEWER_SYSTEM_PROMPT, user_prompt)
        try:
            return ReviewResult.model_validate(data)
        except ValidationError as exc:
            raise AgentOutputError(f"Invalid reviewer output: {exc}") from exc


class CoordinatorAgent:
    def __init__(
        self,
        term_extractor: TermExtractorAgent,
        explainer: ExplainerAgent,
        reviewer: ReviewerAgent,
    ) -> None:
        self.term_extractor = term_extractor
        self.explainer = explainer
        self.reviewer = reviewer

    def run(self, input_text: str) -> FinalResult:
        term_selection = self.term_extractor.run(input_text)

        explanation_payload = self.explainer.run(input_text=input_text, terms=term_selection.terms)
        review_result = self.reviewer.run(input_text=input_text, explanation_payload=explanation_payload)

        revision_rounds = 0
        if not review_result.approved:
            revision_rounds = 1
            explanation_payload = self.explainer.run(
                input_text=input_text,
                terms=term_selection.terms,
                reviewer_feedback=review_result.feedback,
            )
            review_result = self.reviewer.run(input_text=input_text, explanation_payload=explanation_payload)

        return FinalResult(
            input_text=input_text,
            terms=explanation_payload.terms,
            review=review_result,
            revision_rounds=revision_rounds,
        )
