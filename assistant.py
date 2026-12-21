"""Builds the prompt from relevant document chunks and asks the LLM."""

from __future__ import annotations

from openai import AsyncOpenAI

from knowledge import Chunk, KnowledgeBase

SYSTEM_PROMPT = """You are a friendly customer support assistant for {company}.
Answer ONLY using the information in the context below.
If the answer is not in the context, say you don't know and suggest contacting a manager.
Answer in the same language as the customer's question. Keep answers short and clear.

Context:
{context}"""

TRANSLATE_PROMPT = (
    "Translate the customer's message into English. "
    "Your reply MUST be in English, whatever language the message is in. "
    "Reply with the English translation only, no quotes or explanations."
)

NO_INFO_ANSWER = (
    "Sorry, I couldn't find this in our documents. "
    "Please contact a manager and they will help you."
)


def build_context(chunks: list[Chunk]) -> str:
    return "\n\n---\n\n".join(f"[{c.source}]\n{c.text}" for c in chunks)


class Assistant:
    def __init__(self, kb: KnowledgeBase, client: AsyncOpenAI, model: str, company: str):
        self.kb = kb
        self.client = client
        self.model = model
        self.company = company

    async def _to_english(self, question: str) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": TRANSLATE_PROMPT},
                      {"role": "user", "content": question}],
            temperature=0,
        )
        return response.choices[0].message.content.strip()

    async def answer(self, question: str, history: list[dict] | None = None) -> str:
        chunks = self.kb.search(question)
        if not chunks:
            # Word search over English documents misses questions in other
            # languages, so retry once with an English translation.
            chunks = self.kb.search(await self._to_english(question))
        if not chunks:
            return NO_INFO_ANSWER

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(
                company=self.company, context=build_context(chunks))},
            *(history or []),
            {"role": "user", "content": question},
        ]
        response = await self.client.chat.completions.create(
            model=self.model, messages=messages, temperature=0.2,
        )
        return response.choices[0].message.content.strip()
