from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from agents import (
    CoordinatorAgent,
    ExplainerAgent,
    PedagogyPlannerAgent,
    ReviewerAgent,
    TermExtractorAgent,
)
from tools import AgentOutputError, GlossaryTool


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Multi-Agent Academic Terminology Explainer for Computer Science Texts"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input-file", type=str, help="Path to text file containing a paragraph")
    group.add_argument("--text", type=str, help="Paragraph text provided directly in the command")
    return parser.parse_args()


def read_input(args: argparse.Namespace) -> str:
    if args.input_file:
        file_path = Path(args.input_file)
        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")
        text = file_path.read_text(encoding="utf-8").strip()
    else:
        text = (args.text or "").strip()

    if not text:
        raise ValueError("Input text is empty. Provide a non-empty paragraph.")
    return text


def build_client() -> tuple[OpenAI, str]:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")
    model = os.getenv("OPENAI_MODEL")

    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is missing. Set it in your environment or .env file.")
    if not model:
        raise EnvironmentError("OPENAI_MODEL is missing. Set it in your environment or .env file.")

    client = OpenAI(api_key=api_key, base_url=base_url)
    return client, model


def main() -> None:
    load_dotenv()
    args = parse_args()

    try:
        input_text = read_input(args)
        client, model = build_client()
        glossary = GlossaryTool("glossary.json")

        coordinator = CoordinatorAgent(
            term_extractor=TermExtractorAgent(client=client, model=model),
            pedagogy_planner=PedagogyPlannerAgent(client=client, model=model),
            explainer=ExplainerAgent(client=client, model=model, glossary=glossary),
            reviewer=ReviewerAgent(client=client, model=model, glossary=glossary),
        )

        result = coordinator.run(input_text)
        print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))

    except (FileNotFoundError, ValueError, EnvironmentError, AgentOutputError) as exc:
        print(f"Error: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
