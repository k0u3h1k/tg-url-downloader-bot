# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import asyncio
import os
import glob
from utils.progress import get_progress_bar

async def download_aria(url, file_path, status_msg, client, cancel_tasks, task_id):
    """
    Downloads using aria2c — handles HTTP, torrents, magnets, and metalinks.
    For torrents/magnets: does NOT use --out (multi-file compatible).
    Returns (success, actual_file_path_or_error).
    """
    download_dir = os.path.dirname(file_path) or "downloads"
    os.makedirs(download_dir, exist_ok=True)
    
    is_torrent = url.startswith("magnet:") or url.lower().endswith(".torrent")
    
    # Track pre-existing files so we can identify new ones
    pre_existing = set()
    if os.path.isdir(download_dir):
        for root, dirs, files in os.walk(download_dir):
            for f in files:
                pre_existing.add(os.path.join(root, f))
    
    # Build command
    cmd = [
        "aria2c",
        "--dir", download_dir,
        "--summary-interval=3",
        "--max-connection-per-server=16",
        "--split=16",
        "--min-split-size=1M",
        "--max-tries=5",
        "--retry-wait=3",
        "--timeout=60",
        "--connect-timeout=30",
        "--allow-overwrite=true",
        "--auto-file-renaming=false",
        "--console-log-level=notice",
        "--download-result=full",
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    ]
    
    if is_torrent:
        cmd.extend([
            "--seed-time=0",
            "--bt-stop-timeout=0",
            "--bt-tracker-connect-timeout=10",
            "--bt-max-peers=100",
            "--follow-torrent=mem",
        ])
    else:
        # For direct HTTP, we can use --out
        file_name = os.path.basename(file_path)
        if file_name and file_name != "downloaded_file":
            cmd.extend(["--out", file_name])
    
    cmd.append(url)

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        last_update_time = 0.0
        
        while True:
            if cancel_tasks.get(task_id, {}).get('cancel'):
                process.terminate()
                try:
                    await asyncio.wait_for(process.wait(), timeout=10)
                except asyncio.TimeoutError:
                    process.kill()
                return False, "Cancelled"
            
            try:
                line = await asyncio.wait_for(process.stdout.readline(), timeout=30)
            except asyncio.TimeoutError:
                # No output for 30s, check if process still running
                if process.returncode is not None:
                    break
                continue
                
            if not line:
                break
                
            line_str = line.decode(errors='replace').strip()
            
            # Parse progress from aria2 output
            # Format: [#abc123 10MiB/50MiB(20%) CN:1 DL:2.5MiB ETA:15s]
            if "%" in line_str and ("[#" in line_str or "[DL" in line_str):
                now = asyncio.get_event_loop().time()
                if now - last_update_time > 4:
                    last_update_time = now
                    try:
                        # Extract components
                        status_parts = []
                        
                        # Progress percentage
                        if "(" in line_str and "%)" in line_str:
                            pct = line_str.split("(")[-1].split("%)")[0]
                            status_parts.append(f"**Progress:** `{pct}%`")
                            if task_id in cancel_tasks:
                                cancel_tasks[task_id]['progress'] = f"{pct}%"
                        
                        # Size info
                        if "/" in line_str and "(" in line_str:
                            size_part = line_str.split("[#")[1].split("(")[0].strip() if "[#" in line_str else ""
                            if "/" in size_part:
                                parts = size_part.rsplit(" ", 1)
                                if len(parts) > 1:
                                    status_parts.append(f"**Size:** `{parts[-1]}`")
                        
                        # Speed
                        if "DL:" in line_str:
                            dl = line_str.split("DL:")[1].split(" ")[0].split("]")[0]
                            status_parts.append(f"**Speed:** `{dl}/s`")
                        
                        # ETA
                        if "ETA:" in line_str:
                            eta = line_str.split("ETA:")[1].split("]")[0].split(" ")[0]
                            status_parts.append(f"**ETA:** `{eta}`")
                        
                        status_text = "📥 **Downloading (Aria2)...**\n\n" + "\n".join(status_parts)
                        await status_msg.edit_text(status_text)
                    except Exception:
                        try:
                            await status_msg.edit_text(f"📥 **Downloading (Aria2)...**\n\n`{line_str[:150]}`")
                        except Exception:
                            pass

        await process.wait()
        
        if process.returncode == 0:
            # Find newly created files
            new_files = []
            if os.path.isdir(download_dir):
                for root, dirs, files in os.walk(download_dir):
                    for f in files:
                        full_path = os.path.join(root, f)
                        if full_path not in pre_existing and not f.endswith(".aria2"):
                            new_files.append(full_path)
            
            if not new_files:
                # Fallback: check if expected file_path exists
                if os.path.exists(file_path):
                    return True, file_path
                return False, "Aria2 completed but no downloaded file was found."
            
            if len(new_files) == 1:
                actual_path = new_files[0]
                if task_id in cancel_tasks:
                    cancel_tasks[task_id]['file_name'] = os.path.basename(actual_path)
                return True, actual_path
            
            # Multiple files from torrent — return the largest one
            # (upload logic in leech.py will handle it)
            largest = max(new_files, key=os.path.getsize)
            if task_id in cancel_tasks:
                cancel_tasks[task_id]['file_name'] = os.path.basename(largest)
                cancel_tasks[task_id]['extra_files'] = new_files
            return True, largest
        else:
            stderr = await process.stderr.read()
            error_text = stderr.decode(errors='replace')[:300]
            return False, f"Aria2 error (code {process.returncode}): {error_text}"
            
    except FileNotFoundError:
        return False, "aria2c binary not found. Please install aria2."
    except Exception as e:
        return False, f"Aria2 exception: {str(e)[:300]}"
