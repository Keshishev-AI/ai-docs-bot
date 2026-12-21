"""Telegram bot that answers customer questions using company documents + AI."""

from __future__ import annotations

import asyncio
import logging
import os
from collections import defaultdict, deque

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv
from openai import AsyncOpenAI

from assistant import Assistant
from knowledge import KnowledgeBase

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
COMPANY_NAME = os.getenv("COMPANY_NAME", "our company")
DOCS_FOLDER = os.getenv("DOCS_FOLDER", "docs")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}
HISTORY_TURNS = 3  # how many previous question/answer pairs the bot remembers per user

dp = Dispatcher()
kb = KnowledgeBase.from_folder(DOCS_FOLDER)
assistant = Assistant(kb, AsyncOpenAI(), MODEL, COMPANY_NAME)
histories: dict[int, deque] = defaultdict(lambda: deque(maxlen=HISTORY_TURNS * 2))


@dp.message(CommandStart())
async def start(message: Message) -> None:
    histories.pop(message.from_user.id, None)
    await message.answer(
        f"Hi! I'm the {COMPANY_NAME} assistant 🤖\n"
        "Ask me anything about our menu, prices, opening hours, delivery or loyalty program."
    )


@dp.message(Command("reset"))
async def reset(message: Message) -> None:
    histories.pop(message.from_user.id, None)
    await message.answer("Conversation cleared. Ask me a new question!")


@dp.message(Command("reload"))
async def reload_docs(message: Message) -> None:
    """Admins can update documents without restarting the bot."""
    if message.from_user.id not in ADMIN_IDS:
        return
    global kb
    kb = KnowledgeBase.from_folder(DOCS_FOLDER)
    assistant.kb = kb
    await message.answer(f"Documents reloaded: {len(kb.chunks)} sections.")


@dp.message(F.text)
async def handle_question(message: Message, bot: Bot) -> None:
    await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
    history = histories[message.from_user.id]
    try:
        reply = await assistant.answer(message.text, list(history))
    except Exception:
        logging.exception("AI request failed")
        reply = "Sorry, something went wrong. Please try again in a minute."
    else:
        history.extend([
            {"role": "user", "content": message.text},
            {"role": "assistant", "content": reply},
        ])
    await message.answer(reply)


async def main() -> None:
    logging.info("Loaded %d document sections from '%s'", len(kb.chunks), DOCS_FOLDER)
    await dp.start_polling(Bot(BOT_TOKEN))


if __name__ == "__main__":
    asyncio.run(main())
