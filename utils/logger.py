# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import time
import sys
from config import Config

class Logger:
    def __init__(self, client):
        self.client = client
        self.log_channel = Config.LOG_CHANNEL_ID

    def _safe_print(self, text):
        """Print text safely on Windows (handles Unicode emoji)."""
        try:
            print(text)
        except UnicodeEncodeError:
            print(text.encode('ascii', 'replace').decode('ascii'))

    async def log(self, text):
        """Sends a log message to the log channel."""
        if not self.log_channel:
            self._safe_print(f"DEBUG: {text}")
            return
            
        try:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            formatted_text = f"🕒 **[{timestamp}]**\n\n{text}"
            await self.client.send_message(self.log_channel, formatted_text)
        except Exception as e:
            self._safe_print(f"Failed to send log to Telegram: {e}")
            self._safe_print(f"Original Log: {text}")

    async def log_error(self, error_text, traceback=None):
        """Sends an error log to the log channel."""
        text = f"❌ **ERROR ALERT**\n\n`{error_text}`"
        if traceback:
            text += f"\n\n**Traceback:**\n`{traceback}`"
        await self.log(text)

    async def log_success(self, task_name, details):
        """Sends a success log to the log channel."""
        text = f"✅ **SUCCESS: {task_name}**\n\n{details}"
        await self.log(text)
