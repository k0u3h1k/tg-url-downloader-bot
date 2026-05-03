# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import feedparser
import asyncio
import aiohttp

async def get_rss_entries(url):
    """
    Fetches and parses an RSS feed with proper timeout handling.
    """
    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return []
                content = await response.text()
                feed = feedparser.parse(content)
                return feed.entries
    except asyncio.TimeoutError:
        print(f"Timeout fetching RSS {url}")
        return []
    except Exception as e:
        print(f"Error fetching RSS {url}: {e}")
        return []

def extract_link(entry):
    """
    Tries to find the best download link in an RSS entry.
    """
    # Try enclosures first (common for podcasts/direct download feeds)
    if hasattr(entry, 'enclosures') and entry.enclosures:
        href = entry.enclosures[0].get('href')
        if href:
            return href
    
    # Try the main link
    if hasattr(entry, 'link') and entry.link:
        return entry.link
        
    return None
