# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import hashlib
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database import db

# In-memory mapping from short hash → file_id (to avoid Telegram's 64-byte callback_data limit)
_file_id_cache: dict = {}

def _short_hash(file_id: str) -> str:
    """Generate a short hash for a file_id to use as callback_data."""
    h = hashlib.md5(file_id.encode()).hexdigest()[:12]
    _file_id_cache[h] = file_id
    return h

@Client.on_message(filters.command("search") & filters.private)
async def search_handler(client, message):
    if len(message.command) < 2:
        await message.reply_text(
            "🔍 **Search Commands:**\n\n"
            "**By name:** `/search <filename>`\n"
            "**By code:** `/code <number>`\n\n"
            "Every downloaded file gets a unique code shown in its caption."
        )
        return
        
    query = " ".join(message.command[1:])
    status_msg = await message.reply_text(f"🔎 Searching for `{query}`...")
    
    results = await db.search_downloads(query)
    
    if not results:
        await status_msg.edit_text("❌ No files found matching your search.")
        return
    
    text = f"✅ **Found {len(results)} Result(s):**\n\nSelect a file to receive it:"
    buttons = []
    for post_num, name, file_id in results:
        display_name = name[:30] + "..." if len(name) > 30 else name
        short_id = _short_hash(file_id)
        buttons.append([InlineKeyboardButton(
            f"📄 #{post_num} • {display_name}", 
            callback_data=f"gf_{short_id}"
        )])
    
    await status_msg.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))

@Client.on_message(filters.command("code") & filters.private)
async def code_handler(client, message):
    """Look up a file directly by its unique code number."""
    if len(message.command) < 2:
        await message.reply_text("🔢 **Usage:** `/code <number>`\n\nExample: `/code 42`")
        return
    
    code = message.command[1].strip().lstrip('#')
    status_msg = await message.reply_text(f"🔎 Looking up code `#{code}`...")
    
    result = await db.search_by_code(code)
    
    if not result:
        await status_msg.edit_text(f"❌ No file found with code `#{code}`.")
        return
    
    post_num, file_name, file_id = result
    await status_msg.edit_text(f"📤 Sending `#{post_num}` • `{file_name}`...")
    
    try:
        await message.reply_document(file_id, caption=f"📁 **#{post_num}** • `{file_name}`")
        await status_msg.delete()
    except Exception as e:
        error_msg = str(e)[:150]
        await status_msg.edit_text(f"❌ Failed to send: `{error_msg}`")

@Client.on_callback_query(filters.regex(r"^gf_(.+)"))
async def get_file_callback(client, callback_query):
    short_id = callback_query.matches[0].group(1)
    file_id = _file_id_cache.get(short_id)
    
    if not file_id:
        await callback_query.answer("⚠️ File reference expired. Please search again.", show_alert=True)
        return
    
    await callback_query.answer("📤 Sending file...")
    try:
        await callback_query.message.reply_document(file_id)
    except Exception as e:
        error_msg = str(e)[:100]
        await callback_query.message.reply_text(f"❌ Failed to send file: `{error_msg}`")
