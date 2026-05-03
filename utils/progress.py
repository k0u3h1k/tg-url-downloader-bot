# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import time

def get_progress_bar(current, total, status_text, start_time):
    """Generate a premium formatted progress bar with speed and ETA."""
    if total <= 0 or current < 0:
        return f"{status_text}\n\n▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱▱ `0%`\n⏳ Preparing..."
    
    now = time.time()
    diff = max(now - start_time, 0.001)
    
    percentage = min(current * 100 / total, 100.0)
    speed = current / diff
    
    if speed > 0:
        eta_seconds = max((total - current) / speed, 0)
    else:
        eta_seconds = 0
    
    # Premium progress bar with gradient blocks
    bar_length = 20
    filled = int(bar_length * min(current, total) // total)
    bar = "▰" * filled + "▱" * (bar_length - filled)
    
    return (
        f"{status_text}\n\n"
        f"{bar} `{percentage:.1f}%`\n\n"
        f"⚡ `{human_readable_size(speed)}/s`  •  "
        f"📦 `{human_readable_size(current)}` / `{human_readable_size(total)}`\n"
        f"⏳ `{human_readable_time_seconds(eta_seconds)}` remaining"
    )

def human_readable_size(size, decimal_places=2):
    """Convert byte count to human-readable string."""
    if size is None or size < 0:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.{decimal_places}f} {unit}"
        size /= 1024.0
    return f"{size:.{decimal_places}f} PB"

def human_readable_time_seconds(seconds):
    """Convert seconds to human-readable time string."""
    if seconds <= 0:
        return "0s"
    seconds = int(seconds)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    
    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"

# Keep old function for backward compat
def human_readable_time(milliseconds):
    """Convert milliseconds to human-readable time string."""
    return human_readable_time_seconds(milliseconds / 1000)
