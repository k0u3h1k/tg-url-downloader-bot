# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import asyncio
import os
import subprocess

async def take_screenshot(file_path, output_path):
    """
    Takes a screenshot of a video file at the 10% mark using FFmpeg.
    """
    try:
        # Get duration
        cmd_dur = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", file_path
        ]
        process = await asyncio.create_subprocess_exec(
            *cmd_dur, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await process.communicate()
        duration = float(stdout.decode().strip())
        
        # Take screenshot at 10%
        ss_time = duration * 0.1
        cmd_ss = [
            "ffmpeg", "-ss", str(ss_time), "-i", file_path,
            "-vframes", "1", "-q:v", "2", output_path, "-y"
        ]
        process = await asyncio.create_subprocess_exec(
            *cmd_ss, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        await process.communicate()
        return os.path.exists(output_path)
    except Exception as e:
        print(f"Screenshot failed: {e}")
        return False

async def get_media_metadata(file_path):
    """
    Extracts resolution and codec info using ffprobe.
    """
    try:
        cmd = [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,codec_name",
            "-of", "json", file_path
        ]
        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, _ = await process.communicate()
        import json
        data = json.loads(stdout.decode())
        
        if 'streams' in data and data['streams']:
            stream = data['streams'][0]
            width = stream.get('width')
            height = stream.get('height')
            codec = stream.get('codec_name', 'unknown')
            
            # Map common resolutions
            res = "Unknown"
            if height:
                if height >= 2160: res = "4k"
                elif height >= 1080: res = "1080p"
                elif height >= 720: res = "720p"
                elif height >= 480: res = "480p"
                else: res = f"{height}p"
                
            return {
                'resolution': res,
                'codec': codec.upper(),
                'width': width,
                'height': height
            }
    except Exception:
        pass
    return None

async def split_file(file_path, max_size=1.9 * 1024 * 1024 * 1024):
    """
    Splits a file into parts if it's larger than max_size.
    Returns a list of part paths.
    """
    file_size = os.path.getsize(file_path)
    if file_size <= max_size:
        return [file_path]
        
    parts = []
    base_name = os.path.basename(file_path)
    dir_name = os.path.dirname(file_path)
    part_count = 1
    
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(int(max_size))
            if not chunk:
                break
            
            part_path = os.path.join(dir_name, f"{base_name}.part{part_count:03d}")
            with open(part_path, "wb") as pf:
                pf.write(chunk)
            
            parts.append(part_path)
            part_count += 1
            
    return parts
