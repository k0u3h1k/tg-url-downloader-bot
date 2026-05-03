# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    API_ID = int(os.getenv("API_ID", 0))
    API_HASH = os.getenv("API_HASH", "")
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")
    LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", 0))
    
    # UI Texts
    START_TEXT = (
        "✨ **Welcome to the Elite URL Downloader!** ✨\n\n"
        "I can help you seamlessly capture files from the web and archive them directly to your Telegram channels.\n\n"
        "⚡️ **Fast** ∘ 🛡 **Stable** ∘ 🎯 **Efficient**\n\n"
        "👨‍💻 **Dev:** @Koushik_Sama"
    )
    HELP_TEXT = (
        "📖 **Advanced User Guide**\n\n"
        "📥 **Direct Leech**\n"
        "└ Paste any supported URL to download directly to Telegram.\n\n"
        "🧠 **Smart Rename (AI)**\n"
        "└ Easily rename series by adding a custom name after the link.\n"
        "└ `Tags:` `{Season}` and `{Episode}`\n"
        "└ `Example:` `[URL] Friends_S{Season}E{Episode}`\n\n"
        "🗄 **Archives**\n"
        "└ All downloaded files are auto-logged to your Dump Channel.\n\n"
        "⚙️ **Configuration**\n"
        "└ Use the settings to set custom thumbnails or channel IDs.\n\n"
        "👨‍💻 **Dev:** @Koushik_Sama"
    )
    ABOUT_TEXT = (
        "🤖 **About This Elite Bot**\n\n"
        "A high-performance, asynchronous Telegram Downloader built with Pyrogram.\n\n"
        "🛠 **Version:** `2.1` (AI-Powered 🧠)\n"
        "💎 **Features:** Smart Media Recognition, Persistent Logs, Custom Repositories.\n\n"
        "📈 **Status:** 🟢 `Operational`\n\n"
        "👨‍💻 **Dev:** @Koushik_Sama"
    )
    SETTINGS_TEXT = (
        "⚙️ **Control Panel**\n\n"
        "Customize your bot experience. Manage your **Source**, **Destination**, and **Dump** channels seamlessly below:\n\n"
        "👨‍💻 **Dev:** @Koushik_Sama"
    )
