# Multi-Agent Academic Terminology Explainer for Computer Science Texts

## Project purpose
This project is a minimal final-project-quality example of an **agentic AI system** for an AI Engineering course. It helps students understand difficult CS terms in a paragraph from papers or lecture notes.

## Agents (exactly 5)
1. **Coordinator Agent**
   - Orchestrates the workflow.
   - Calls other agents in sequence.
   - Handles one review-and-revision loop.

2. **Term Extractor Agent**
   - Extracts 3–5 key CS terms from the input paragraph.

3. **Pedagogy Planner Agent**
   - For each extracted term, decides:
     - `difficulty_level` (`beginner`, `intermediate`, `advanced`)
     - `explanation_strategy` (`definition_first`, `analogy_first`, `example_first`)
     - `teaching_focus` (short instructional emphasis tied to the paragraph)

4. **Explainer Agent**
   - Produces for each term:
     - `simple_explanation`
     - `analogy_or_example`
     - `context_role`
   - Uses both the pedagogy plan and glossary tool results.

5. **Reviewer Agent**
   - Checks accuracy, clarity, contextual relevance, and analogy quality.
   - Also checks alignment with the pedagogy plan.
   - Returns approval or actionable feedback.

## Orchestration pattern
This uses a **Coordinator/Supervisor pattern** with review and revision:

1. Coordinator → Term Extractor
2. Coordinator → Pedagogy Planner
3. Coordinator → Explainer
4. Coordinator → Reviewer
5. If reviewer rejects, Coordinator sends feedback to Explainer for **one revision max**
6. Coordinator calls Reviewer again and returns final structured JSON

## Tool description
### Glossary Lookup Tool (real local tool call)
- Implemented with `glossary.json` + `GlossaryTool.lookup()` in `tools.py`.
- Explainer uses glossary entries to ground explanations.
- Reviewer uses glossary entries as verification hints.

## Setup
### Requirements
- Python 3.11+

### Install dependencies
```bash
pip install -r requirements.txt