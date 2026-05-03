# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

from pyrogram import Client, filters
from utils.progress import human_readable_size

@Client.on_message(filters.command("status") & filters.private)
async def status_handler(client, message):
    if not client.active_tasks:
        await message.reply_text("✨ **No active tasks at the moment.**")
        return
        
    status_text = "📊 **Active Tasks Monitoring**\n"
    status_text += "━━━━━━━━━━━━━━━━━━━━\n\n"
    
    for task_id, info in client.active_tasks.items():
        file_name = info.get('file_name', 'Unknown')
        status = info.get('status', 'Processing')
        progress = info.get('progress', '0%')
        
        status_text += f"📄 **File:** `{file_name[:30]}...`\n"
        status_text += f"{'📥' if status == 'Downloading' else '📤' if status == 'Uploading' else '🌀'} **Status:** `{status}` | **Progress:** `{progress}`\n"
        status_text += f"🆔 **Task ID:** `{task_id}`\n"
        status_text += "────────────────────\n"
        
    status_text += f"\n🔥 **Total Active Tasks:** `{len(client.active_tasks)}`"
    
    await message.reply_text(status_text)
