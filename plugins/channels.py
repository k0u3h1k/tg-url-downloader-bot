# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import Config
from database import db

@Client.on_message(filters.command("settings") & filters.private)
async def settings_command_handler(client, message):
    buttons = [
        [
            InlineKeyboardButton("Source Channels", callback_data="list_source"),
            InlineKeyboardButton("Dest Channels", callback_data="list_dest")
        ],
        [
            InlineKeyboardButton("Dump Channel", callback_data="manage_dump")
        ],
        [
            InlineKeyboardButton("Help Guide", callback_data="help_menu")
        ]
    ]
    await message.reply_text(
        Config.SETTINGS_TEXT,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

@Client.on_callback_query(filters.regex("^settings$"))
async def settings_handler(client, callback_query):
    buttons = [
        [
            InlineKeyboardButton("Source Channels", callback_data="list_source"),
            InlineKeyboardButton("Dest Channels", callback_data="list_dest")
        ],
        [
            InlineKeyboardButton("Dump Channel", callback_data="manage_dump")
        ],
        [
            InlineKeyboardButton("Back", callback_data="start")
        ]
    ]
    await callback_query.message.edit_text(
        Config.SETTINGS_TEXT,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

@Client.on_callback_query(filters.regex("^manage_dump$"))
async def dump_channel_settings(client, callback_query):
    dump_id = await db.get_config("dump_channel_id")
    text = f"Current Dump Channel: `{dump_id or 'Not Set'}`\n\nAll downloads are first uploaded here for record keeping."
    buttons = [
        [InlineKeyboardButton("Set Dump Channel", callback_data="add_dump")],
        [InlineKeyboardButton("Back", callback_data="settings")]
    ]
    if dump_id:
        buttons[0] = [InlineKeyboardButton("Change Dump Channel", callback_data="add_dump")]
    
    await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))

@Client.on_callback_query(filters.regex("^list_(source|dest)$"))
async def list_channels(client, callback_query):
    c_type = callback_query.matches[0].group(1)
    channels = await db.get_channels(c_type)
    
    text = f"List of {c_type} channels:\n"
    if not channels:
        text += "None added yet."
    else:
        for c_id in channels:
            text += f"- `{c_id}`\n"
    
    buttons = [
        [InlineKeyboardButton(f"Add {c_type.capitalize()}", callback_data=f"add_{c_type}")],
        [InlineKeyboardButton("Back", callback_data="settings")]
    ]
    await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons))

# State to track users adding channels
waiting_for_config = {}

@Client.on_callback_query(filters.regex("^add_(source|dest|dump)$"))
async def add_channel_prompt(client, callback_query):
    c_type = callback_query.matches[0].group(1)
    user_id = callback_query.from_user.id
    waiting_for_config[user_id] = c_type
    
    await callback_query.answer(f"ℹ️ Send the Channel ID (starting with -100) to add it as a {c_type} channel.", show_alert=True)
    await callback_query.message.reply_text(f"📝 **Add {c_type.capitalize()} Channel**\n────────────────────\nPlease send the Channel ID below:")

# Use group=1 so this handler runs AFTER the URL regex handler (group=0 default)
# Also exclude URLs so this doesn't steal leech messages
@Client.on_message(filters.text & filters.private & ~filters.regex(r'https?://[^\s]+') & ~filters.command(["start", "help", "settings", "status", "search", "showthumb", "delthumb", "addrss", "delrss", "listrss"]), group=1)
async def config_input_handler(client, message):
    user_id = message.from_user.id
    if user_id not in waiting_for_config:
        return
        
    c_type = waiting_for_config.pop(user_id)
    text = message.text.strip()
    
    try:
        if not (text.startswith("-100") or text.lstrip("-").isdigit()):
            await message.reply_text("❌ **Invalid ID.**\nChannel IDs usually start with `-100`. Please try again from settings.")
            return
            
        channel_id = int(text)
        
        if c_type == "dump":
            await db.set_config("dump_channel_id", channel_id)
        else:
            await db.add_channel(channel_id, c_type)
            
        await message.reply_text(f"✅ **Success!**\nAdded `{channel_id}` as a **{c_type}** channel.")
        await client.logger.log_success("Channel Config", f"User `{user_id}` added {c_type} channel `{channel_id}`")
        
    except ValueError:
        await message.reply_text("❌ **Invalid Format.**\nPlease send a valid numeric ID.")
