# AI Customer Support Telegram Bot

A Telegram bot that answers customer questions using **your company's own documents** and **ChatGPT**.
Drop your menu, price list, FAQ or policies into the `docs` folder — the bot reads them and answers customers 24/7, in any language.

The demo uses a fictional coffee shop, *Sunny Bean Coffee*.

## What it does

- Answers questions about prices, opening hours, delivery, loyalty program and more
- Uses **only** information from your documents — if the answer isn't there, it says so and suggests contacting a manager instead of making things up
- Replies in the customer's language (English, Russian, Spanish, …)
- Remembers the last few messages, so follow-up questions work ("And how much is a large one?")
- Admins can update documents and reload them with `/reload` — no restart needed

## Example

> **Customer:** Do you have vegan food?
> **Bot:** Yes! Our vegan options are avocado toast, the granola bowl with coconut yogurt, and any drink with oat milk.
>
> **Customer:** Is delivery free?
> **Bot:** Delivery is free for orders over $20, otherwise it costs $3. It usually takes 30–45 minutes.

## How it works

1. Documents (`.md` / `.txt`) are split into small sections.
2. When a customer asks something, the bot finds the most relevant sections (TF-IDF search — fast, free, no extra services).
3. Only those sections are sent to the AI together with the question, which keeps answers accurate and API costs low.

## Tech stack

Python 3.10+ · aiogram 3 · OpenAI API · scikit-learn · pytest

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env      # then fill in your tokens
python bot.py
```

You need a bot token from [@BotFather](https://t.me/BotFather) and an OpenAI API key.

## Tests

```bash
pytest
```

Tests run offline: the AI is replaced with a fake client, so they are free and fast.

## Customize for your business

- Replace the files in `docs/` with your own documents
- Set `COMPANY_NAME` in `.env`
- Change the model with `OPENAI_MODEL` (default `gpt-4o-mini`)
