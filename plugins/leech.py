# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import os
import time
import asyncio
import hashlib
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.downloader import download_file, extract_filename_from_url
from utils.progress import get_progress_bar, human_readable_size
from utils.parser import parse_media_info, apply_template
from utils.media_utils import take_screenshot, split_file, get_media_metadata
from database import db
from config import Config

from typing import Dict, Any, Optional

@Client.on_message(filters.regex(r'https?://[^\s]+') & (filters.private | filters.channel | filters.group))
async def leech_handler(client, message):
    print(f"[LEECH] Received message from {message.chat.id}, type={message.chat.type}")
    text = message.text or message.caption or ""
    url_match = message.matches[0].group(0)
    url = url_match.strip()
    print(f"[LEECH] URL detected: {url}")
    user_id = message.from_user.id if message.from_user else message.chat.id
    chat_id = message.chat.id
    task_id = f"{chat_id}_{message.id}"
    
    # Security: If not private, check if it's an authorized source channel
    from pyrogram import enums
    if message.chat.type != enums.ChatType.PRIVATE:
        source_channels = await db.get_channels("source")
        if chat_id not in source_channels:
            print(f"[LEECH] Ignored: chat {chat_id} not in authorized source channels")
            return  # Ignore unauthorized channels/groups
    
    # Pre-parsing naming: everything after the URL is a custom template
    # Find text after the URL
    url_end = text.find(url) + len(url)
    remaining = text[url_end:].strip() if url_end < len(text) else ""
    custom_name_template = remaining if remaining and not remaining.startswith("http") else None
    
    print(f"[LEECH] Starting download task for: {url}")
    await process_leech_task(client, chat_id, url, task_id, user_id, custom_name_template)

@Client.on_message(filters.document & filters.private)
async def torrent_file_handler(client, message):
    """Handle .torrent file uploads — download and pass to aria2."""
    if not message.document or not message.document.file_name:
        return
    if not message.document.file_name.lower().endswith(".torrent"):
        return
    
    user_id = message.from_user.id
    chat_id = message.chat.id
    task_id = f"{chat_id}_{message.id}"
    
    status_msg = await message.reply_text("📥 **Received .torrent file.**\nPreparing download...")
    
    try:
        # Download the .torrent file from Telegram
        os.makedirs("downloads", exist_ok=True)
        torrent_path = await client.download_media(message, file_name=f"downloads/{message.document.file_name}")
        if not torrent_path:
            await status_msg.edit_text("❌ Failed to download .torrent file from Telegram.")
            return
        
        # Use the torrent file path as the URL for aria2
        file_path = os.path.join("downloads", message.document.file_name.replace(".torrent", ""))
        await process_leech_task(client, chat_id, torrent_path, task_id, user_id)
        
        # Cleanup torrent file
        if os.path.exists(torrent_path):
            try:
                os.remove(torrent_path)
            except Exception:
                pass
    except Exception as e:
        await status_msg.edit_text(f"❌ **Error:** `{e}`")

@Client.on_message(filters.regex(r'^magnet:\?') & (filters.private | filters.channel | filters.group))
async def magnet_handler(client, message):
    """Handle magnet links that don't start with http."""
    text = message.text or message.caption or ""
    url = text.strip().split()[0]
    user_id = message.from_user.id if message.from_user else message.chat.id
    chat_id = message.chat.id
    task_id = f"{chat_id}_{message.id}"
    
    if message.chat.type != "private":
        source_channels = await db.get_channels("source")
        if chat_id not in source_channels:
            return
    
    await process_leech_task(client, chat_id, url, task_id, user_id)


async def process_leech_task(client, chat_id, url, task_id, user_id, custom_name_template=None):
    """Core leech processing — download, process, upload, archive."""
    # Send initial status message
    status_msg = await client.send_message(
        chat_id,
        "🔍 **Analyzing URL...**\n────────────────────",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Cancel", callback_data=f"cancel_{task_id}")]])
    )

    file_path: Optional[str] = None
    temp_thumb: Optional[str] = None
    thumb_path: Optional[str] = None
    is_user_thumb = False
    extra_files = []

    try:
        async with client.leech_semaphore:
            # Determine initial filename
            if url.startswith("magnet:"):
                original_name = "Torrent_Download"
            elif os.path.exists(url):
                # It's a local .torrent file
                original_name = os.path.basename(url).replace(".torrent", "")
            else:
                original_name = extract_filename_from_url(url)

            # Media Parsing for template
            media_info = parse_media_info(custom_name_template if custom_name_template else original_name)
            if custom_name_template:
                file_name = apply_template(custom_name_template, media_info, original_name)
            else:
                file_name = original_name

            file_path = os.path.join("downloads", file_name)
            os.makedirs("downloads", exist_ok=True)
            
            # Initialize active task entry
            client.active_tasks[task_id] = {
                'file_name': file_name,
                'status': 'Downloading',
                'progress': '0%',
                'user_id': user_id,
                'cancel': False
            }
            
            # ── Download ──────────────────────────────
            success, result = await download_file(
                url, file_path, status_msg, client, 
                client.active_tasks, task_id
            )
        
        if client.active_tasks.get(task_id, {}).get('cancel'):
            await status_msg.edit_text("🚫 **Download Cancelled** by user.")
            return

        if not success:
            await status_msg.edit_text(f"❌ **Download Failed:**\n`{result}`")
            return
        
        # The actual file path may differ from what we set initially
        # (yt-dlp adds extension, aria2 uses torrent's filename, etc.)
        actual_path = result if (isinstance(result, str) and os.path.exists(result)) else file_path
        file_path = actual_path
        file_name = os.path.basename(file_path)
        
        # Check for extra files from torrent
        extra_files = client.active_tasks.get(task_id, {}).get('extra_files', [])
        if extra_files:
            # Remove the main file from extra_files to avoid double-upload
            extra_files = [f for f in extra_files if f != file_path]

        # ── Post-Download Processing ──────────────
        try:
            file_size_text = human_readable_size(os.path.getsize(file_path))
            await status_msg.edit_text(
                f"✅ **Download Complete!** ({file_size_text})\n"
                "────────────────────\n"
                "⚙️ Processing media..."
            )
        except Exception:
            pass
        
        # Get user thumb
        user_thumb = await db.get_user_thumb(user_id)
        
        if user_thumb:
            try:
                thumb_path = await client.download_media(user_thumb)
                is_user_thumb = True
            except Exception:
                thumb_path = None
        else:
            # Auto-screenshot for videos
            video_extensions = ['.mp4', '.mkv', '.avi', '.mov', '.flv', '.wmv', '.webm', '.m4v', '.ts']
            if any(file_name.lower().endswith(ext) for ext in video_extensions):
                temp_thumb = os.path.join("downloads", f"{file_name}_thumb.jpg")
                if await take_screenshot(file_path, temp_thumb):
                    thumb_path = temp_thumb
                else:
                    temp_thumb = None

        # Build all files to upload
        all_files_to_upload = [file_path] + extra_files
        
        for file_idx, current_file in enumerate(all_files_to_upload):
            if not os.path.exists(current_file):
                continue
            
            current_name = os.path.basename(current_file)
            current_size = os.path.getsize(current_file)
            
            # Splitting logic
            try:
                await status_msg.edit_text(
                    f"✅ **Download Complete!**\n────────────────────\n"
                    f"✂️ Checking `{current_name[:30]}` for splitting..."
                )
            except Exception:
                pass
            
            # Meta info for caption
            meta_info = await get_media_metadata(current_file)
            meta_text = ""
            if meta_info:
                meta_text = f"\n🎬 `{meta_info.get('resolution', 'N/A')}` • `{meta_info.get('codec', 'N/A')}`"

            file_parts = await split_file(current_file)
            is_split = len(file_parts) > 1

            # ── Upload each part ──────────────────
            for i, part in enumerate(file_parts):
                part_name = os.path.basename(part)
                
                if is_split:
                    try:
                        await status_msg.edit_text(
                            f"📤 **Uploading** `{current_name[:25]}`\n"
                            f"Part {i+1}/{len(file_parts)}"
                        )
                    except Exception:
                        pass
                else:
                    try:
                        await status_msg.edit_text(f"📤 **Uploading** `{current_name[:30]}`...")
                    except Exception:
                        pass
                
                if task_id in client.active_tasks:
                    client.active_tasks[task_id]['status'] = 'Uploading'

                # Progress callback for upload — bind `i` to avoid closure bug
                upload_start_time = time.time()
                upload_last_update = [0.0]
                
                async def upload_progress(current, total, _part_idx=i, _total_parts=len(file_parts)):
                    if client.active_tasks.get(task_id, {}).get('cancel'):
                        client.stop_transmission()
                    
                    now = time.time()
                    if (now - upload_last_update[0]) > 4:
                        upload_last_update[0] = now
                        progress_text = get_progress_bar(
                            current, total, 
                            f"📤 **Uploading{'  Part ' + str(_part_idx+1) + '/' + str(_total_parts) if _total_parts > 1 else ''}...**",
                            upload_start_time
                        )
                        if task_id in client.active_tasks:
                            pct = (current * 100 / total) if total > 0 else 0
                            client.active_tasks[task_id]['progress'] = f"{pct:.2f}%"
                        try:
                            await status_msg.edit_text(progress_text)
                        except Exception:
                            pass

                # Upload to user
                try:
                    sent_msg = await client.send_document(
                        chat_id=chat_id,
                        document=part,
                        thumb=thumb_path,
                        caption=f"📁 `{current_name}`",
                        progress=upload_progress
                    )
                except Exception as upload_err:
                    await status_msg.edit_text(
                        f"❌ **Upload Failed:**\n`{str(upload_err)[:200]}`\n\n"
                        "This may be due to Telegram file size limits (2GB max)."
                    )
                    return

                # ── Log to database & get search code ──
                post_num = await db.log_download(
                    current_name, 
                    sent_msg.document.file_id, 
                    user_thumb if user_thumb else None, 
                    url, user_id
                )

                # ── Build rich caption with code ──
                size_text = human_readable_size(current_size)
                rich_caption = (
                    f"📁 `{current_name}`\n"
                    f"────────────────────\n"
                    f"💾 **Size:** `{size_text}`{meta_text}\n"
                    f"🔗 **Source:** `{url[:60]}{'...' if len(url) > 60 else ''}`\n"
                    f"🔢 **Code:** `#{post_num}`"
                )
                
                if len(all_files_to_upload) > 1:
                    rich_caption = f"📦 File {file_idx+1}/{len(all_files_to_upload)}\n{rich_caption}"
                
                if is_split:
                    rich_caption += f"\n✂️ Part {i+1}/{len(file_parts)}"
                
                rich_caption += f"\n\n🔍 Use `/code {post_num}` to get this file again"

                # Update caption on the sent message
                try:
                    await sent_msg.edit_caption(rich_caption)
                except Exception:
                    pass

                # ── Dump Channel ──────────────────
                dump_channels = await db.get_channels("dump")
                for dump_id in dump_channels:
                    try:
                        await client.send_document(
                            chat_id=int(dump_id),
                            document=sent_msg.document.file_id,
                            thumb=thumb_path,
                            caption=rich_caption
                        )
                    except Exception as e:
                        print(f"Dump to {dump_id} failed: {e}")

                # ── Auto-Categorization ──────────────────
                if media_info.get('season') or media_info.get('episode'):
                    series_channel = await db.get_config("series_channel_id")
                    if series_channel:
                        try:
                            await client.send_document(
                                chat_id=int(series_channel),
                                document=sent_msg.document.file_id,
                                thumb=thumb_path,
                                caption=f"📺 **Series**\n{rich_caption}"
                            )
                        except Exception as e:
                            print(f"Auto-categorization failed: {e}")

                # Cleanup split part
                if is_split and os.path.exists(part):
                    try:
                        os.remove(part)
                    except Exception:
                        pass

        # ── Success ──────────────────
        try:
            await status_msg.edit_text(
                f"✅ **Done!** `{file_name}`\n"
                f"🔢 Search code: `#{post_num}`\n"
                f"Use `/code {post_num}` to retrieve it."
            )
        except Exception:
            pass
        try:
            await client.logger.log_success("Leech", f"User `{user_id}` — `{file_name}` (#{post_num})")
        except Exception:
            pass
        
    except Exception as e:
        if client.active_tasks.get(task_id, {}).get('cancel'):
            try: 
                await status_msg.edit_text("🚫 **Task Cancelled.**")
            except Exception: 
                pass
        else:
            error_msg = str(e)[:300]
            # Map common errors to user-friendly messages
            if "PEER_ID_INVALID" in error_msg:
                friendly = "Invalid channel ID. Please check your settings with /settings."
            elif "CHAT_WRITE_FORBIDDEN" in error_msg:
                friendly = "Bot doesn't have permission to send messages in this chat."
            elif "FILE_REFERENCE_EXPIRED" in error_msg:
                friendly = "File reference expired. Please try again."
            elif "Timeout" in error_msg or "timeout" in error_msg:
                friendly = "Connection timed out. Please try again later."
            elif "ConnectionError" in error_msg or "connection" in error_msg.lower():
                friendly = "Network connection error. Check your internet and try again."
            else:
                friendly = error_msg
            try:
                await status_msg.edit_text(
                    f"❌ **Task Failed**\n────────────────────\n"
                    f"`{friendly}`\n\n"
                    "💡 Try again or contact the bot admin."
                )
            except Exception:
                pass
            try:
                await client.logger.log_error(f"Task fail for {url}", str(e))
            except Exception:
                pass
    finally:
        # ── Auto-Cleanup downloaded files ──
        if file_path and os.path.exists(file_path):
            try: os.remove(file_path)
            except Exception: pass
        for ef in extra_files:
            if os.path.exists(ef):
                try: os.remove(ef)
                except Exception: pass
        if temp_thumb and os.path.exists(temp_thumb):
            try: os.remove(temp_thumb)
            except Exception: pass
        if thumb_path and not is_user_thumb and os.path.exists(thumb_path):
            try: os.remove(thumb_path)
            except Exception: pass
        if task_id in client.active_tasks:
            client.active_tasks.pop(task_id, None)

@Client.on_callback_query(filters.regex(r"^cancel_(.+)"))
async def cancel_callback(client, callback_query):
    task_id = callback_query.matches[0].group(1)
    
    cancel_tasks = client.active_tasks
    if task_id in cancel_tasks:
        cancel_tasks[task_id]['cancel'] = True
        await callback_query.answer("⏳ Cancellation requested...", show_alert=True)
        try:
            await callback_query.message.edit_text("🚫 **Cancelling task...** Please wait.")
        except Exception:
            pass
    else:
        await callback_query.answer("ℹ️ Task already completed or not found.", show_alert=True)

