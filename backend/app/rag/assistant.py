from openai import OpenAI

from app.config import settings
from app.rag import vector_store

_SYSTEM_INSTRUCTIONS = """
You are a personal work-habits assistant for a single user.

Answer ONLY using the CONTEXT provided.
If the context doesn't contain enough information,
say so explicitly rather than guessing.

Keep answers concise and specific.
"""


def _format_context(records: list[dict]) -> str:
    if not records:
        return "(no relevant history found)"

    lines = []

    for r in records:
        meta = r["metadata"]

        lines.append(
            f"- [{meta.get('type', 'entry')} on "
            f"{meta.get('date', '?')}] "
            f"{r['text']}"
        )

    return "\n".join(lines)


def _fallback_answer(question: str, records: list[dict]) -> str:
    if not records:
        return (
            "I don't have enough logged history yet "
            "to answer that."
        )

    return (
        "OpenRouter unavailable.\n\n"
        f"Relevant entries:\n{_format_context(records)}"
    )


def ask(user_id: int, question: str) -> str:
    records = vector_store.query(
        user_id,
        question,
        n_results=6,
    )

    if not settings.OPENROUTER_API_KEY:
        return _fallback_answer(question, records)

    try:
        context = _format_context(records)

        prompt = f"""
{_SYSTEM_INSTRUCTIONS}

CONTEXT:
{context}

QUESTION:
{question}
"""

        client = OpenAI(
            api_key=settings.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
        )

        response = client.chat.completions.create(
            model=settings.OPENROUTER_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": _SYSTEM_INSTRUCTIONS,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.3,
            max_tokens=500,
        )

        return response.choices[0].message.content

    except Exception as e:
        print("OpenRouter Error:", str(e))
        return _fallback_answer(question, records)