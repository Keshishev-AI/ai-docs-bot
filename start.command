#!/bin/bash
# Double-click to set up and start the Telegram bot
cd "$(dirname "$0")" || exit 1
echo "== Sunny Bean bot: setup =="
if ! command -v python3 >/dev/null; then
  echo "Python 3 not found. macOS will offer to install developer tools - accept, then run this file again."
  xcode-select --install 2>/dev/null; read -p "Press Enter to close"; exit 1
fi
[ -d .venv ] || python3 -m venv .venv || { read -p "Press Enter to close"; exit 1; }
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt || { echo "Install failed"; read -p "Press Enter to close"; exit 1; }
if [ ! -f .env ] || grep -q "your-token-from-botfather\|your-openai-api-key" .env; then
  [ -f .env ] || cp .env.example .env
  open -e .env
  echo
  echo "TextEdit opened the .env file."
  echo "Paste your bot token and OpenAI key instead of the placeholders, save (Cmd+S), close it,"
  read -p "then press Enter here to start the bot... "
fi
echo "== Starting the bot (keep this window open, Ctrl+C to stop) =="
python bot.py
read -p "Bot stopped. Press Enter to close"
