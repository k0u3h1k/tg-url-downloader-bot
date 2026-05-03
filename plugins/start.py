# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import Config

@Client.on_message(filters.command("start") & filters.private)
async def start_handler(client, message):
    buttons = [
        [
            InlineKeyboardButton("📖 Help Guide", callback_data="help"),
            InlineKeyboardButton("ℹ️ About Bot", callback_data="about")
        ],
        [
            InlineKeyboardButton("⚙️ Settings & Channels", callback_data="settings"),
            InlineKeyboardButton("🖼️ My Thumbnail", callback_data="showthumb_cb")
        ]
    ]
    await message.reply_text(
        f"{Config.START_TEXT}\n\n━━━━━━━━━━━━━━━━━━━━\n👤 **Account Status:** 🟢 `Authorized`\n🆔 **User ID:** `{message.from_user.id}`",
        reply_markup=InlineKeyboardMarkup(buttons)
    )

@Client.on_callback_query(filters.regex("^help$"))
async def help_callback(client, callback_query):
    # Redirect to the new help menu logic
    from plugins.help import help_command_handler
    # We can just call it or edit 
    await callback_query.message.edit_text(
        "📖 **Help Guide**\n\nUse `/help` in chat for the full list of commands with descriptions.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Detailed Help", callback_data="help_menu")], [InlineKeyboardButton("Back", callback_data="start")]])
    )

@Client.on_callback_query(filters.regex("^about$"))
async def about_callback(client, callback_query):
    await callback_query.message.edit_text(
        Config.ABOUT_TEXT,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Back", callback_data="start")]])
    )

@Client.on_callback_query(filters.regex("^start$"))
async def back_start_callback(client, callback_query):
    user_id = callback_query.from_user.id
    buttons = [
        [
            InlineKeyboardButton("📖 Help Guide", callback_data="help"),
            InlineKeyboardButton("ℹ️ About Bot", callback_data="about")
        ],
        [
            InlineKeyboardButton("⚙️ Settings & Channels", callback_data="settings"),
            InlineKeyboardButton("🖼️ My Thumbnail", callback_data="showthumb_cb")
        ]
    ]
    await callback_query.message.edit_text(
        f"{Config.START_TEXT}\n\n━━━━━━━━━━━━━━━━━━━━\n👤 **Account Status:** 🟢 `Authorized`\n🆔 **User ID:** `{user_id}`",
        reply_markup=InlineKeyboardMarkup(buttons)
    )
