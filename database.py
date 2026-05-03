# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import aiosqlite

class Database:
    def __init__(self, db_path="bot.db"):
        self.db_path = db_path
        self._db = None

    async def connect(self):
        if self._db is None:
            self._db = await aiosqlite.connect(self.db_path)
            # Existing channels table
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS channels (
                    id INTEGER PRIMARY KEY,
                    channel_id INTEGER UNIQUE,
                    type TEXT -- 'source', 'destination', or 'dump'
                )
            """)
            # Global config table
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            # Download logs table with auto-incrementing post number
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS downloads_log (
                    post_num INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT,
                    file_id TEXT,
                    thumb_id TEXT,
                    url TEXT,
                    user_id INTEGER,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    custom_thumb TEXT,
                    settings_json TEXT
                )
            """)
            # RSS Feeds table
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS rss_feeds (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE,
                    chat_id INTEGER,
                    last_checked DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # RSS History table to avoid duplicates
            await self._db.execute("""
                CREATE TABLE IF NOT EXISTS rss_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    feed_id INTEGER,
                    entry_id TEXT UNIQUE,
                    processed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (feed_id) REFERENCES rss_feeds(id)
                )
            """)
            await self._db.commit()

    async def set_config(self, key, value):
        await self._db.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, str(value)))
        await self._db.commit()

    async def get_config(self, key):
        async with self._db.execute("SELECT value FROM config WHERE key = ?", (key,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

    async def add_download(self, file_name, file_id, url, user_id):
        # Use existing log_download but renamed for clarity in planning if needed
        # Actually our existing method is log_download
        return await self.log_download(file_name, file_id, None, url, user_id)

    async def log_download(self, file_name, file_id, thumb_id, url, user_id):
        cursor = await self._db.execute(
            "INSERT INTO downloads_log (file_name, file_id, thumb_id, url, user_id) VALUES (?, ?, ?, ?, ?)",
            (file_name, file_id, thumb_id, url, user_id)
        )
        post_num = cursor.lastrowid
        await self._db.commit()
        return post_num

    async def search_downloads(self, query):
        """Searches for files matching the query."""
        if not self._db:
            return []
        async with self._db.execute(
            "SELECT post_num, file_name, file_id FROM downloads_log WHERE file_name LIKE ? ORDER BY post_num DESC LIMIT 10",
            (f"%{query}%",)
        ) as cursor:
            return await cursor.fetchall()

    async def search_by_code(self, code):
        """Look up a file by its unique post number code."""
        if not self._db:
            return None
        try:
            post_num = int(code)
        except (ValueError, TypeError):
            return None
        async with self._db.execute(
            "SELECT post_num, file_name, file_id FROM downloads_log WHERE post_num = ?",
            (post_num,)
        ) as cursor:
            return await cursor.fetchone()

    async def get_user_thumb(self, user_id):
        async with self._db.execute("SELECT custom_thumb FROM users WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

    async def set_user_thumb(self, user_id, thumb_id):
        await self._db.execute("INSERT OR REPLACE INTO users (user_id, custom_thumb) VALUES (?, ?)", (user_id, thumb_id))
        await self._db.commit()

    async def add_channel(self, channel_id, channel_type):
        await self._db.execute("INSERT OR IGNORE INTO channels (channel_id, type) VALUES (?, ?)", (channel_id, channel_type))
        await self._db.commit()

    async def remove_channel(self, channel_id, channel_type):
        await self._db.execute("DELETE FROM channels WHERE channel_id = ? AND type = ?", (channel_id, channel_type))
        await self._db.commit()

    async def get_channels(self, channel_type):
        async with self._db.execute("SELECT channel_id FROM channels WHERE type = ?", (channel_type,)) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    # RSS Methods
    async def add_rss_feed(self, url, chat_id):
        await self._db.execute("INSERT OR REPLACE INTO rss_feeds (url, chat_id) VALUES (?, ?)", (url, chat_id))
        await self._db.commit()

    async def get_rss_feeds(self):
        async with self._db.execute("SELECT id, url, chat_id, last_checked FROM rss_feeds") as cursor:
            return await cursor.fetchall()

    async def remove_rss_feed(self, url):
        await self._db.execute("DELETE FROM rss_feeds WHERE url = ?", (url,))
        await self._db.commit()

    async def is_rss_processed(self, entry_id):
        async with self._db.execute("SELECT 1 FROM rss_history WHERE entry_id = ?", (entry_id,)) as cursor:
            return await cursor.fetchone() is not None

    async def mark_rss_processed(self, feed_id, entry_id):
        await self._db.execute("INSERT INTO rss_history (feed_id, entry_id) VALUES (?, ?)", (feed_id, entry_id))
        await self._db.commit()

    async def update_rss_check_time(self, feed_id):
        await self._db.execute("UPDATE rss_feeds SET last_checked = CURRENT_TIMESTAMP WHERE id = ?", (feed_id,))
        await self._db.commit()

    async def close(self):
        if self._db:
            await self._db.close()

db = Database()
