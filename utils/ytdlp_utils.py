# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import asyncio
import os
import yt_dlp
from utils.progress import get_progress_bar

async def download_ytdlp(url, file_path, status_msg, client, cancel_tasks, task_id):
    """
    Downloads media using yt-dlp with real-time progress updates.
    Handles format merging, retries, and proper event loop usage.
    Returns (success, actual_file_path_or_error).
    """
    # Capture the running loop BEFORE entering the executor thread
    loop = asyncio.get_running_loop()
    start_time = loop.time()
    last_update = [0.0]  # Use list for mutability in closure
    actual_path = [None]  # Track actual output filename
    
    def progress_hook(d):
        if d['status'] == 'downloading':
            if cancel_tasks.get(task_id, {}).get('cancel'):
                raise yt_dlp.utils.DownloadCancelled("Cancellation requested")
                
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded = d.get('downloaded_bytes', 0)
            
            if total and task_id in cancel_tasks:
                cancel_tasks[task_id]['progress'] = f"{(downloaded * 100 / total):.2f}%"
            
            if total:
                now = loop.time()
                if now - last_update[0] > 4:
                    last_update[0] = now
                    progress_text = get_progress_bar(
                        downloaded, total, 
                        "📥 **Downloading (yt-dlp)...**", start_time
                    )
                    try:
                        asyncio.run_coroutine_threadsafe(
                            status_msg.edit_text(progress_text),
                            loop
                        ).result(timeout=5)
                    except Exception:
                        pass
        
        elif d['status'] == 'finished':
            actual_path[0] = d.get('filename')
    
    # Build output template — use video's actual title for the filename
    base_dir = os.path.dirname(file_path)
    outtmpl = os.path.join(base_dir, "%(title)s.%(ext)s")
    
    # Detect if ffmpeg is available for format merging
    import shutil
    has_ffmpeg = shutil.which('ffmpeg') is not None
    
    if has_ffmpeg:
        # With ffmpeg: grab absolute best video + best audio, merge into mp4
        # Prioritize: 4K > 1080p > any resolution, prefer mp4/m4a containers
        fmt = (
            'bestvideo[height>=2160][ext=mp4]+bestaudio[ext=m4a]/'
            'bestvideo[height>=1080][ext=mp4]+bestaudio[ext=m4a]/'
            'bestvideo[ext=mp4]+bestaudio[ext=m4a]/'
            'bestvideo+bestaudio/'
            'best'
        )
    else:
        # Without ffmpeg: can't merge streams, get the best single pre-muxed file
        # Prioritize highest resolution single streams available
        fmt = (
            'best[height>=1080][ext=mp4]/'
            'best[height>=720][ext=mp4]/'
            'best[ext=mp4]/'
            'best'
        )
    
    ydl_opts = {
        'format': fmt,
        'outtmpl': outtmpl,
        'progress_hooks': [progress_hook],
        'quiet': True,
        'no_warnings': True,
        'retries': 10,
        'fragment_retries': 10,
        'file_access_retries': 5,
        'extractor_retries': 5,
        'retry_sleep_functions': {'http': lambda n: 2 ** n},
        'geo_bypass': True,
        'nocheckcertificate': True,
        'prefer_free_formats': False,
        'socket_timeout': 30,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        },
        'noprogress': True,
        'no_color': True,
        # Handle playlists — download only one video
        'noplaylist': True,
        'playlist_items': '1',
    }
    
    if has_ffmpeg:
        ydl_opts['merge_output_format'] = 'mp4'

    try:
        def run_download():
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if info:
                    return ydl.prepare_filename(info)
            return None
        
        result_path = await loop.run_in_executor(None, run_download)
        
        # Determine actual file path
        final_path = actual_path[0] or result_path or file_path
        
        # yt-dlp may have added/changed extension; find the actual file
        if not os.path.exists(final_path):
            # Search for any recently downloaded file in the output dir
            import glob
            matches = glob.glob(os.path.join(base_dir, "*"))
            if matches:
                final_path = matches[0]
            else:
                return False, "yt-dlp reported success but no file was found."
        
        # Update task info with actual filename
        if task_id in cancel_tasks:
            cancel_tasks[task_id]['file_name'] = os.path.basename(final_path)
        
        return True, final_path
        
    except yt_dlp.utils.DownloadCancelled:
        return False, "Cancelled"
    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        # Clean up common verbose errors
        if "Unsupported URL" in error_msg:
            return False, "This URL is not supported by yt-dlp."
        if "Private video" in error_msg:
            return False, "This video is private and cannot be downloaded."
        if "HTTP Error 403" in error_msg:
            return False, "Access forbidden (403). The content may be geo-restricted."
        return False, f"yt-dlp error: {error_msg[:300]}"
    except Exception as e:
        if "Cancellation" in str(e) or "cancel" in str(e).lower():
            return False, "Cancelled"
        return False, f"yt-dlp failed: {str(e)[:300]}"
