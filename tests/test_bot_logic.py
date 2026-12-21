import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assistant import NO_INFO_ANSWER, Assistant  # noqa: E402
from knowledge import KnowledgeBase, split_into_chunks  # noqa: E402

kb = KnowledgeBase.from_folder(ROOT / "docs")


def top_source(question: str) -> str:
    return kb.search(question)[0].source


def test_documents_loaded():
    assert len(kb.chunks) >= 3


def test_search_finds_right_document():
    assert top_source("How much does a cappuccino cost?") == "menu_and_prices.md"
    assert top_source("What time do you open on Saturday?") == "hours_and_delivery.md"
    assert top_source("Is delivery free?") == "hours_and_delivery.md"
    assert top_source("How do loyalty points work?") == "loyalty_and_policies.md"


def test_unrelated_question_returns_nothing():
    assert kb.search("quantum chromodynamics lattice") == []


def test_chunks_respect_size_limit():
    text = "\n\n".join(["word " * 50] * 10)
    assert all(len(c) <= 800 for c in split_into_chunks(text))


class FakeClient:
    """Stands in for OpenAI so tests run offline and free."""

    def __init__(self, content=" A cappuccino is $3.80. "):
        self.content = content
        self.calls = []
        self.last_messages = None
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    async def create(self, model, messages, temperature):
        self.last_messages = messages
        self.calls.append(messages)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))])


def test_assistant_sends_relevant_context_to_ai():
    client = FakeClient()
    bot = Assistant(kb, client, "test-model", "Sunny Bean Coffee")
    reply = asyncio.run(bot.answer("How much is a cappuccino?"))
    assert reply == "A cappuccino is $3.80."
    system = client.last_messages[0]["content"]
    assert "Cappuccino — $3.80" in system and "Sunny Bean Coffee" in system


def test_assistant_skips_ai_when_nothing_found():
    client = FakeClient(content="quantum chromodynamics lattice")
    bot = Assistant(kb, client, "test-model", "Sunny Bean Coffee")
    assert asyncio.run(bot.answer("quantum chromodynamics lattice")) == NO_INFO_ANSWER
    assert len(client.calls) == 1  # only the translation retry, no answer request


def test_non_english_question_is_translated_for_search():
    client = FakeClient(content="opening hours")
    bot = Assistant(kb, client, "test-model", "Sunny Bean Coffee")
    asyncio.run(bot.answer("Какие у вас часы работы?"))
    assert len(client.calls) == 2  # translation, then the answer
    assert "Opening hours" in client.calls[1][0]["content"]
