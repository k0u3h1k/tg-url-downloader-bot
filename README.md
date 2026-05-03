# Telegram URL Downloader Bot

A professional Telegram bot that downloads files from URLs and sends them back with progress tracking.

## Features
- **URL Leeching:** Simply send a link, and the bot handles the rest.
- **Progress Bars:** Real-time updates for both download and upload stages.
- **Cancel Button:** Stop active transfers instantly.
- **Channel Management:** Configure source and destination channels via the UI.
- **Inline Menus:** Modern interaction with inline buttons.

## Setup
1. Rename `.env.template` to `.env`.
2. Fill in your `API_ID`, `API_HASH`, and `BOT_TOKEN`.
3. Install dependencies: `pip install -r requirements.txt`.
4. Run the bot: `python bot.py`.

## Project Structure
- `bot.py`: Main entry point.
- `config.py`: Configuration and text strings.
- `database.py`: SQLite database management.
- `utils/`: Download and progress utilities.
- `plugins/`: Bot command and callback handlers.
