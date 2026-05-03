# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from database import db
import os

@Client.on_message(filters.photo & filters.private)
async def set_thumb_handler(client, message):
    user_id = message.from_user.id
    # We use the file_id of the largest photo version
    thumb_id = message.photo.file_id
    await db.set_user_thumb(user_id, thumb_id)
    await message.reply_text("✅ **Success!** Custom thumbnail saved for your account.")

@Client.on_message(filters.command("delthumb") & filters.private)
async def del_thumb_handler(client, message):
    user_id = message.from_user.id
    await db.set_user_thumb(user_id, None)
    await message.reply_text("🗑️ **Deleted.** Custom thumbnail removed.")

@Client.on_callback_query(filters.regex("^showthumb_cb$"))
async def show_thumb_callback(client, callback_query):
    user_id = callback_query.from_user.id
    thumb_id = await db.get_user_thumb(user_id)
    if thumb_id:
        await callback_query.message.reply_photo(thumb_id, caption="🖼 **Your current custom thumbnail.**")
        await callback_query.answer()
    else:
        await callback_query.answer("⚠️ No custom thumbnail set. Send any photo to set one!", show_alert=True)
