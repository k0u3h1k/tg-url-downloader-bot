# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

@Client.on_message(filters.command("help") & filters.private)
async def help_command_handler(client, message):
    help_text = (
        "📖 **Telegram Leech Bot — Complete Guide**\n\n"
        "**This bot downloads files from virtually any source and uploads them to Telegram.**\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🚀 **Core — Downloading**\n"
        "├ **Send any URL** — Just paste a link and the bot downloads it automatically.\n"
        "├ **Magnet links** — Paste a `magnet:?` link for torrent downloads via Aria2.\n"
        "├ **Send .torrent file** — Upload a .torrent file and the bot will process it.\n"
        "├ `/status` — View all active downloading/uploading tasks.\n"
        "├ `/search [query]` — Search for previously downloaded files.\n"
        "└ **Cancel** — Use the Cancel button on any active download.\n\n"
        "☁️ **Supported Sources**\n"
        "├ 📺 **Video Sites** — YouTube, Twitter/X, Instagram, Facebook, TikTok, Vimeo, Dailymotion, Twitch, Reddit, and 1700+ more via yt-dlp\n"
        "├ ☁️ **Cloud Storage** — Google Drive, Mega.nz, MediaFire, GoFile, PixelDrain, 1fichier\n"
        "├ 🧲 **Torrents** — Magnet links and .torrent files via Aria2\n"
        "└ 🌐 **Direct Links** — Any direct HTTP/HTTPS file URL\n\n"
        "🧠 **Smart Rename (Templates)**\n"
        "└ Rename series files automatically using tags:\n"
        "  └ `[URL] ShowName_S{Season}E{Episode}`\n"
        "  └ Example: `https://example.com/video.mp4 Friends_S01E05`\n\n"
        "📡 **RSS Feed Monitoring**\n"
        "├ `/addrss [url]` — Register a new RSS feed for auto-download.\n"
        "├ `/delrss [url]` — Remove an existing RSS feed.\n"
        "└ `/listrss` — List all active RSS feeds.\n\n"
        "🖼️ **Thumbnails**\n"
        "├ `/showthumb` — View your current custom thumbnail.\n"
        "├ `/delthumb` — Remove your custom thumbnail.\n"
        "└ *Send any image* to set it as your custom thumbnail.\n\n"
        "⚙️ **Settings & Channels**\n"
        "└ `/settings` — Manage Source, Destination, and Dump channels.\n\n"
        "💡 **Tips:**\n"
        "├ Files larger than 2GB are automatically split.\n"
        "├ Video thumbnails are auto-generated if no custom thumb is set.\n"
        "└ The bot tries multiple download engines if one fails."
    )
    
    buttons = [[InlineKeyboardButton("Back to Menu", callback_data="start")]]
    await message.reply_text(help_text, reply_markup=InlineKeyboardMarkup(buttons))

@Client.on_callback_query(filters.regex("^help_menu$"))
async def help_callback_handler(client, callback_query):
    help_text = (
        "📖 **Quick Reference Guide**\n\n"
        "🚀 **Downloads** — Paste any URL, magnet link, or send a .torrent file\n"
        "☁️ **Cloud** — Google Drive, Mega, MediaFire, GoFile, PixelDrain\n"
        "📺 **Video** — YouTube, Twitter/X, Instagram, TikTok, and 1700+ sites\n"
        "🧲 **Torrents** — Magnet links and .torrent file uploads\n"
        "🧠 **Rename** — `[URL] Name_S{Season}E{Episode}`\n\n"
        "📡 **RSS** — `/addrss`, `/delrss`, `/listrss`\n"
        "🖼️ **Thumbs** — `/showthumb`, `/delthumb`, or send a photo\n"
        "⚙️ **Config** — `/settings` to manage channels\n"
        "📊 **Monitor** — `/status` to track active downloads\n"
        "🔍 **Find** — `/search [query]` to find past downloads"
    )
    await callback_query.message.edit_text(
        help_text,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Full Guide", callback_data="help_full")], [InlineKeyboardButton("Back", callback_data="start")]])
    )

@Client.on_callback_query(filters.regex("^help_full$"))
async def help_full_callback(client, callback_query):
    """Redirect to the full help command handler."""
    # Reuse the full help text from the command handler
    from plugins.help import help_command_handler
    # Edit the message with full help text
    help_text = (
        "📖 **Telegram Leech Bot — Complete Guide**\n\n"
        "**This bot downloads files from virtually any source and uploads them to Telegram.**\n\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🚀 **Core — Downloading**\n"
        "├ **Send any URL** — Just paste a link and the bot downloads it.\n"
        "├ **Magnet links** — Paste a `magnet:?` link.\n"
        "├ **Send .torrent file** — Upload a .torrent file.\n"
        "├ `/status` — View active tasks.\n"
        "├ `/search [query]` — Search past files.\n"
        "└ **Cancel** — Use the Cancel button.\n\n"
        "☁️ **Supported Sources**\n"
        "├ 📺 YouTube, Twitter/X, Instagram, TikTok, + 1700 more\n"
        "├ ☁️ Google Drive, Mega, MediaFire, GoFile, PixelDrain\n"
        "├ 🧲 Magnet links and .torrent files\n"
        "└ 🌐 Any direct HTTP/HTTPS URL\n\n"
        "🧠 **Rename:** `[URL] Name_S{Season}E{Episode}`\n"
        "📡 **RSS:** `/addrss`, `/delrss`, `/listrss`\n"
        "🖼️ **Thumbs:** `/showthumb`, `/delthumb`, send photo\n"
        "⚙️ `/settings` — Channel management"
    )
    await callback_query.message.edit_text(
        help_text,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="start")]])
    )
