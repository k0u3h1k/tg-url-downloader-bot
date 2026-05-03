# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import aiohttp
import asyncio
import os
import re
import time
import shutil
import glob
from typing import Dict, List, Optional, Any, Union, Tuple
from utils.progress import get_progress_bar
from utils.ytdlp_utils import download_ytdlp
from utils.aria_utils import download_aria

def check_binaries() -> List[str]:
    """Checks if required binaries are available in the system path."""
    required: List[str] = ["aria2c", "ffmpeg", "ffprobe"]
    missing: List[str] = [bin_name for bin_name in required if not shutil.which(bin_name)]
    return missing

def extract_filename_from_headers(response) -> Optional[str]:
    """Extract filename from Content-Disposition header."""
    cd = response.headers.get('Content-Disposition', '')
    if cd:
        # Try filename*= (RFC 5987) first
        match = re.search(r"filename\*=(?:UTF-8''|utf-8'')(.+?)(?:;|$)", cd, re.IGNORECASE)
        if match:
            from urllib.parse import unquote
            return unquote(match.group(1).strip().strip('"'))
        # Try filename=
        match = re.search(r'filename="?([^";\n]+)"?', cd, re.IGNORECASE)
        if match:
            return match.group(1).strip().strip('"')
    return None

def extract_filename_from_url(url: str) -> str:
    """Extract a usable filename from URL path."""
    from urllib.parse import urlparse, unquote
    parsed = urlparse(url)
    path = unquote(parsed.path)
    name = path.split("/")[-1].split("?")[0].strip()
    if not name or name == "/" or "." not in name:
        return "downloaded_file"
    # Sanitize: remove illegal chars
    name = re.sub(r'[<>:"/\\|?*]', '_', name)
    return name[:200]  # Cap filename length

def classify_url(url: str) -> str:
    """
    Classify URL to determine the best download strategy.
    Returns: 'torrent', 'magnet', 'ytdlp', 'gdrive', 'mega', 'mediafire',
             'gofile', 'pixeldrain', 'cloud', 'direct'
    """
    url_lower = url.lower()
    
    # Torrent / Magnet
    if url_lower.startswith("magnet:"):
        return "magnet"
    if url_lower.endswith(".torrent"):
        return "torrent"
    
    # Google Drive
    gdrive_patterns = [
        "drive.google.com", "docs.google.com/uc", 
        "drive.usercontent.google.com"
    ]
    if any(p in url_lower for p in gdrive_patterns):
        return "gdrive"
    
    # Mega.nz
    if "mega.nz" in url_lower or "mega.co.nz" in url_lower:
        return "mega"
    
    # MediaFire
    if "mediafire.com" in url_lower:
        return "mediafire"
    
    # GoFile
    if "gofile.io" in url_lower:
        return "gofile"
    
    # PixelDrain
    if "pixeldrain.com" in url_lower:
        return "pixeldrain"
    
    # Krakenfiles
    if "krakenfiles.com" in url_lower:
        return "cloud"
    
    # 1fichier
    if "1fichier.com" in url_lower:
        return "cloud"
    
    # Video/streaming sites (yt-dlp handles 1700+ sites)
    ytdlp_sites = [
        "youtube.com", "youtu.be", "twitter.com", "x.com",
        "instagram.com", "facebook.com", "fb.watch", "vimeo.com",
        "dailymotion.com", "twitch.tv", "tiktok.com", "reddit.com",
        "v.redd.it", "streamable.com", "rumble.com", "odysee.com",
        "bitchute.com", "bilibili.com", "nicovideo.jp",
        "crunchyroll.com", "funimation.com", "soundcloud.com",
        "bandcamp.com", "mixcloud.com", "vk.com", "ok.ru",
        "rutube.ru", "peertube", "lbry.tv", "vidio.com",
        "naver.com", "vlive.tv", "weibo.com", "iqiyi.com",
        "youku.com", "tudou.com", "mgtv.com", "le.com",
        "pornhub.com", "xvideos.com", "xhamster.com",
        "eporner.com", "spankbang.com", "redtube.com",
        "archive.org", "ted.com", "imdb.com",
        "hotstar.com", "zee5.com", "sonyliv.com", "jiocinema.com",
        "mxplayer.in", "erosnow.com", "hungama.com",
    ]
    if any(site in url_lower for site in ytdlp_sites):
        return "ytdlp"
    
    return "direct"

def extract_gdrive_id(url: str) -> Optional[str]:
    """Extract file ID from various Google Drive URL formats."""
    patterns = [
        r'/file/d/([a-zA-Z0-9_-]+)',
        r'id=([a-zA-Z0-9_-]+)',
        r'/d/([a-zA-Z0-9_-]+)',
        r'open\?id=([a-zA-Z0-9_-]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def extract_pixeldrain_id(url: str) -> Optional[str]:
    """Extract file ID from PixelDrain URL."""
    match = re.search(r'pixeldrain\.com/u/([a-zA-Z0-9]+)', url)
    return match.group(1) if match else None


async def download_file(
    url: str, 
    file_path: str, 
    status_msg: Any, 
    client: Any, 
    cancel_tasks: Dict[str, Any], 
    task_id: str
) -> Tuple[bool, str]:
    """
    Universal download dispatcher.
    Returns (success: bool, result_path_or_error: str).
    """
    url_type = classify_url(url)
    
    # Check for missing binaries
    missing = check_binaries()
    
    # ── Torrent / Magnet ─────────────────────────────────
    if url_type in ("magnet", "torrent"):
        if "aria2c" in missing:
            return False, "❌ aria2c is not installed. Cannot download torrents/magnets."
        await status_msg.edit_text("🧲 **Detected torrent/magnet link.**\n📥 Using **Aria2** engine...")
        return await download_aria(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    # ── Google Drive ─────────────────────────────────────
    if url_type == "gdrive":
        await status_msg.edit_text("☁️ **Google Drive link detected.**\n📥 Extracting direct download...")
        return await _download_gdrive(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    # ── PixelDrain ───────────────────────────────────────
    if url_type == "pixeldrain":
        await status_msg.edit_text("☁️ **PixelDrain link detected.**\n📥 Downloading...")
        pd_id = extract_pixeldrain_id(url)
        if pd_id:
            direct_url = f"https://pixeldrain.com/api/file/{pd_id}"
            return await _download_direct(direct_url, file_path, status_msg, client, cancel_tasks, task_id)
        return False, "Could not extract PixelDrain file ID."
    
    # ── Mega.nz ──────────────────────────────────────────
    if url_type == "mega":
        await status_msg.edit_text("☁️ **Mega.nz link detected.**\n📥 Downloading...")
        # Try yt-dlp first (it has mega support), fallback to megatools
        success, result = await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)
        if success:
            return success, result
        # Fallback: try megatools if installed
        if shutil.which("megadl"):
            return await _download_megatools(url, file_path, status_msg, client, cancel_tasks, task_id)
        return False, "Mega download failed. Install `megatools` for better Mega support."
    
    # ── yt-dlp sites (YouTube, Twitter, Instagram, etc.) ─
    if url_type == "ytdlp":
        await status_msg.edit_text("🎬 **Video/media site detected.**\n📥 Using **yt-dlp** engine...")
        return await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    # ── MediaFire / GoFile / other cloud ─────────────────
    if url_type in ("mediafire", "gofile", "cloud"):
        await status_msg.edit_text("☁️ **Cloud storage link detected.**\n📥 Attempting extraction...")
        # Try yt-dlp first (it may have extractors)
        success, result = await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)
        if success:
            return success, result
        # Fallback to direct HTTP
        return await _download_direct(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    # ── Direct HTTP Download (with smart fallback chain) ──
    await status_msg.edit_text("📥 **Downloading...**\n────────────────────")
    success, result = await _download_direct(url, file_path, status_msg, client, cancel_tasks, task_id)
    if success:
        return success, result
    
    # Fallback 1: Try yt-dlp (supports many more sites than the list above)
    try:
        await status_msg.edit_text("🔄 Direct download failed. Trying **yt-dlp** engine...")
    except Exception:
        pass
    success, result = await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)
    if success:
        return success, result
    
    # Fallback 2: Try aria2 (better at resuming and handling complex redirects)
    if "aria2c" not in missing:
        try:
            await status_msg.edit_text("🔄 yt-dlp failed. Trying **Aria2** engine...")
        except Exception:
            pass
        return await download_aria(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    return False, f"All download methods failed for this URL."


async def _download_direct(
    url: str,
    file_path: str,
    status_msg: Any,
    client: Any,
    cancel_tasks: Dict[str, Any],
    task_id: str,
    max_retries: int = 3
) -> Tuple[bool, str]:
    """
    Direct HTTP download with retry logic, proper timeouts, and filename extraction.
    """
    timeout = aiohttp.ClientTimeout(total=None, sock_connect=30, sock_read=120)
    start_time = time.time()
    last_update_time = 0.0
    
    for attempt in range(1, max_retries + 1):
        try:
            async with client.http_session.get(
                url, 
                timeout=timeout, 
                allow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            ) as response:
                if response.status == 404:
                    return False, "File not found (404)."
                if response.status == 403:
                    return False, "Access denied (403). The link may require authentication."
                if response.status not in (200, 206):
                    if attempt < max_retries:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return False, f"HTTP Error {response.status}"
                
                # Extract proper filename from headers
                header_name = extract_filename_from_headers(response)
                if header_name:
                    dir_name = os.path.dirname(file_path)
                    file_path = os.path.join(dir_name, re.sub(r'[<>:"/\\|?*]', '_', header_name[:200]))
                    # Update task info with corrected name
                    if task_id in cancel_tasks:
                        cancel_tasks[task_id]['file_name'] = os.path.basename(file_path)
                
                total_size: int = int(response.headers.get('content-length', 0))
                download_count: int = 0
                
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                
                with open(file_path, "wb") as f:
                    async for chunk in response.content.iter_chunked(1024 * 1024):
                        if cancel_tasks.get(task_id, {}).get('cancel'):
                            return False, "Cancelled"
                        
                        if not chunk:
                            break
                            
                        f.write(chunk)
                        download_count += len(chunk)
                        
                        # Update progress every 4 seconds
                        current_time = time.time()
                        if (current_time - last_update_time) > 4.0 and total_size > 0:
                            last_update_time = current_time
                            progress_text = get_progress_bar(
                                download_count, total_size, 
                                "📥 **Downloading...**", start_time
                            )
                            if task_id in cancel_tasks:
                                cancel_tasks[task_id]['progress'] = f"{(download_count * 100 / total_size):.2f}%"
                            try:
                                await status_msg.edit_text(progress_text)
                            except Exception:
                                pass
                
                # Verify file was actually written
                if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
                    return True, file_path
                else:
                    if attempt < max_retries:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    return False, "Download completed but file is empty."
                    
        except asyncio.TimeoutError:
            if attempt < max_retries:
                try:
                    await status_msg.edit_text(f"⏳ Timeout. Retrying... ({attempt}/{max_retries})")
                except Exception:
                    pass
                await asyncio.sleep(2 ** attempt)
                continue
            return False, "Download timed out after multiple retries."
        except aiohttp.ClientError as e:
            if attempt < max_retries:
                await asyncio.sleep(2 ** attempt)
                continue
            return False, f"Network error: {e}"
        except Exception as e:
            if attempt < max_retries:
                await asyncio.sleep(2 ** attempt)
                continue
            return False, str(e)
    
    return False, "Download failed after all retries."


async def _download_gdrive(
    url: str,
    file_path: str,
    status_msg: Any,
    client: Any,
    cancel_tasks: Dict[str, Any],
    task_id: str
) -> Tuple[bool, str]:
    """Download from Google Drive with virus scan bypass."""
    file_id = extract_gdrive_id(url)
    if not file_id:
        # Fallback: try yt-dlp
        return await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)
    
    # Direct download URL
    direct_url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
    
    # Try direct first
    success, result = await _download_direct(direct_url, file_path, status_msg, client, cancel_tasks, task_id)
    if success:
        return success, result
    
    # Try gdown if installed
    if shutil.which("gdown"):
        try:
            download_dir = os.path.dirname(file_path)
            os.makedirs(download_dir, exist_ok=True)
            
            process = await asyncio.create_subprocess_exec(
                "gdown", "--fuzzy", url, "-O", file_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await process.communicate()
            
            if process.returncode == 0 and os.path.exists(file_path):
                return True, file_path
        except Exception:
            pass
    
    # Final fallback: yt-dlp
    return await download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id)


async def _download_megatools(
    url: str,
    file_path: str,
    status_msg: Any,
    client: Any,
    cancel_tasks: Dict[str, Any],
    task_id: str
) -> Tuple[bool, str]:
    """Download from Mega.nz using megatools."""
    try:
        download_dir = os.path.dirname(file_path)
        os.makedirs(download_dir, exist_ok=True)
        
        process = await asyncio.create_subprocess_exec(
            "megadl", "--path", download_dir, url,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode == 0:
            # Find the downloaded file
            files = glob.glob(os.path.join(download_dir, "*"))
            if files:
                newest = max(files, key=os.path.getmtime)
                return True, newest
        
        return False, f"Mega download error: {stderr.decode()[:200]}"
    except Exception as e:
        return False, str(e)
