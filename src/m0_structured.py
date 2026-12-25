"""Module 0, Day 1: get the answer as fixed fields instead of free text."""
from anthropic import Anthropic
from pydantic import BaseModel

from rag import LLM_MODEL, PROMPT, retrieve


class Answer(BaseModel):
    found: bool              # did the context contain the answer?
    answer: str              # short answer for the user
    document: str | None     # main document used
    page: int | None         # main page used
    control_ids: list[str]   # control or requirement IDs mentioned


def ask_structured(question: str) -> Answer:
    chunks = retrieve(question)
    context = "\n\n".join(
        f"[{i}] ({c['source']}, page {c['page']})\n{c['text']}" for i, c in enumerate(chunks, 1)
    )
    response = Anthropic().messages.parse(
        model=LLM_MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": PROMPT.format(context=context, question=question)}],
        output_format=Answer,
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"No usable answer: {response.stop_reason}")
    return response.parsed_output


def main():
    for question in [
        "How should CUI on portable storage devices be protected?",
        "What does control AC-2 require?",
    ]:
        result = ask_structured(question)
        print(f"\nQ: {question}")
        print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
