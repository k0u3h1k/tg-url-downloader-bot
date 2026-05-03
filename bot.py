# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
#  Telegram Leech Bot — Elite URL Downloader
# ═══════════════════════════════════════════

import aiohttp
import asyncio
from pyrogram import Client
from config import Config
from database import db
from utils.rss_utils import get_rss_entries, extract_link

class DownloaderBot(Client):
    def __init__(self):
        super().__init__(
            "url_downloader_bot",
            api_id=Config.API_ID,
            api_hash=Config.API_HASH,
            bot_token=Config.BOT_TOKEN,
            plugins=dict(root="plugins")
        )
        self.http_session = None
        self.leech_semaphore = asyncio.Semaphore(3) # Max 3 concurrent leeching tasks
        self.active_tasks = {} # Global tracking for /status
        from utils.logger import Logger
        self.logger = Logger(self)

    async def start(self) -> None:
        print("Connecting to database...")
        await db.connect()
        print("Connecting to Telegram...")
        await super().start()
        print("Connected to Telegram!")
        self.http_session = aiohttp.ClientSession()
        
        # Dependency check
        from utils.downloader import check_binaries
        missing = check_binaries()
        if missing:
            print(f"WARNING: Missing binaries: {missing}")
            try:
                await self.logger.log_error(f"Startup Warning: Missing binaries: {', '.join(missing)}. Some features may not work.")
            except Exception:
                pass

        try:
            await self.logger.log("Bot has been initialized and is online!")
        except Exception as e:
            print(f"WARNING: Could not send startup log to LOG_CHANNEL_ID ({Config.LOG_CHANNEL_ID}): {e}")
            print("The bot will still work, but logging to Telegram is disabled. Check your LOG_CHANNEL_ID.")
        # Set bot commands menu
        from pyrogram.types import BotCommand
        await self.set_bot_commands([
            BotCommand("start", "🚀 Start the Bot"),
            BotCommand("help", "📖 Get Help & Usage Guide"),
            BotCommand("settings", "⚙️ Manage Channels & Config"),
            BotCommand("status", "📊 View Active Tasks"),
            BotCommand("search", "🔍 Search Processed Files"),
            BotCommand("showthumb", "🖼️ View Set Thumbnail"),
            BotCommand("delthumb", "🗑️ Remove Thumbnail"),
            BotCommand("addrss", "📡 Add RSS Feed"),
            BotCommand("listrss", "📜 List RSS Feeds")
        ])
        print("Bot started!")
        # Start RSS monitor
        asyncio.create_task(self.monitor_rss())

    async def monitor_rss(self):
        """
        Background task to check RSS feeds periodically.
        """
        print("RSS Monitor Background Task Started...")
        while True:
            try:
                feeds = await db.get_rss_feeds()
                for feed_id, url, chat_id, _ in feeds:
                    entries = await get_rss_entries(url)
                    for entry in entries:
                        entry_id = entry.get('id') or entry.get('link')
                        if not entry_id: continue
                        
                        if not await db.is_rss_processed(entry_id):
                            link = extract_link(entry)
                            if link:
                                # Trigger leech programmatically
                                # We construct a message-like object or just call the logic
                                # For simplicity, we send a message to ourselves or handle it here
                                print(f"New RSS entry found: {link}")
                                await self.trigger_rss_leech(chat_id, link, entry.get('title', 'RSS Entry'))
                                await db.mark_rss_processed(feed_id, entry_id)
                    
                    await db.update_rss_check_time(feed_id)
            except Exception as e:
                print(f"RSS Monitor Error: {e}")
            
            await asyncio.sleep(600) # Check every 10 minutes

    async def trigger_rss_leech(self, chat_id, url, title):
        """
        Trigger a leech task for an RSS link.
        """
        try:
            from plugins.leech import process_leech_task
            task_id = f"rss_{int(asyncio.get_event_loop().time())}"
            # Use bot's own ID or a generic ID for automated tasks
            bot_info = await self.get_me()
            user_id = bot_info.id
            
            print(f"Triggering automated leech for: {title}")
            asyncio.create_task(process_leech_task(self, chat_id, url, task_id, user_id))
        except Exception as e:
            print(f"Error triggering RSS leech: {e}")

    async def stop(self, *args):
        await super().stop()
        if self.http_session:
            await self.http_session.close()
        await db.close()
        print("Bot stopped!")

if __name__ == "__main__":
    app = DownloaderBot()
    app.run()

