# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from database import db

@Client.on_message(filters.command("addrss") & (filters.private | filters.group))
async def addrss_handler(client, message):
    if len(message.command) < 2:
        await message.reply_text("❌ **Usage:** `/addrss [Feed URL]`")
        return
    
    url = message.command[1]
    chat_id = message.chat.id
    
    try:
        await db.add_rss_feed(url, chat_id)
        await message.reply_text(f"✅ **RSS Feed Added!**\n`{url}`\nBot will monitor this for new links.")
    except Exception as e:
        await message.reply_text(f"❌ **Error adding feed:**\n`{e}`")

@Client.on_message(filters.command("delrss") & (filters.private | filters.group))
async def delrss_handler(client, message):
    if len(message.command) < 2:
        await message.reply_text("❌ **Usage:** `/delrss [Feed URL]`")
        return
        
    url = message.command[1]
    await db.remove_rss_feed(url)
    await message.reply_text(f"🗑️ **RSS Feed Removed!**\n`{url}`")

@Client.on_message(filters.command("listrss") & (filters.private | filters.group))
async def listrss_handler(client, message):
    feeds = await db.get_rss_feeds()
    if not feeds:
        await message.reply_text("✨ **No RSS feeds monitored.**")
        return
        
    res = "📋 **Active RSS Feeds**\n━━━━━━━━━━━━━━\n\n"
    for _, url, chat_id, last_checked in feeds:
        res += f"🔗 `{url}`\n📍 Chat: `{chat_id}`\n⏰ Last Checked: `{last_checked}`\n\n"
    
    await message.reply_text(res)
