# ═══════════════════════════════════════════
#  Made By @Koushik_Sama
# ═══════════════════════════════════════════

import re

def parse_media_info(text):
    """
    Intelligently extracts Season and Episode from a string.
    Returns a dictionary with 'season' and 'episode' as strings, or None if not found.
    """
    results = {'season': '01', 'episode': '01'}
    found = False

    # Patterns for Year (to avoid mistaking them for seasons)
    year_pattern = r'[.\s\(\[](\d{4})[.\s\)\]]'
    text = re.sub(year_pattern, ' ', text) # Strip years for better detection
    
    # Patterns for Season
    season_patterns = [
        r'[S|s](\d+)',               # S01, s1
        r'Season\s*(\d+)',           # Season 01, Season 1
        r'S\s*(\d+)',                # S 01, S1
    ]

    # Patterns for Episode
    episode_patterns = [
        r'[E|e](\d+)',               # E01, e1
        r'Episode\s*(\d+)',          # Episode 01, Episode1
        r'Ep\s*(\d+)',               # Ep 01, Ep1
        r'[xX](\d+)',                # x01
        r'-\s*(\d{1,3})[.\s]',        # - 01 .
        r'[.\s](\d{1,3})[.\s]',      # .01.
    ]

    # Combined patterns (High Priority)
    combined_patterns = [
        r'[S|s](\d+)[E|e](\d+)',      # S01E01
        r'(\d+)[xX](\d+)',            # 1x01
        r'Season\s*(\d+)\s*Ep\w*\s*(\d+)', # Season 1 Episode 1
        r'[.\s-](\d{1})(\d{2})[.\s-]', # 105 -> S01 E05
        r'[.\s-](\d{2})(\d{2})[.\s-]', # 0105 -> S01 E05
    ]

    # Try combined first
    for pattern in combined_patterns:
        match = re.search(pattern, text)
        if match:
            results['season'] = match.group(1).zfill(2)
            results['episode'] = match.group(2).zfill(2)
            found = True
            break
    
    if not found:
        # Try individual
        for pattern in season_patterns:
            match = re.search(pattern, text)
            if match:
                results['season'] = match.group(1).zfill(2)
                found = True
                break
        
        for pattern in episode_patterns:
            match = re.search(pattern, text)
            if match:
                results['episode'] = match.group(1).zfill(2)
                found = True
                break
                
    return results # Return result dictionary

def apply_template(template, info, original_filename):
    """
    Replaces {Season} and {Episode} in the template.
    Returns the final filename.
    """
    if not template:
        return original_filename
        
    res = template.replace("{Season}", info['season'])
    res = res.replace("{Episode}", info['episode'])
    
    # Ensure extension is preserved if template doesn't have one
    if "." not in res and "." in original_filename:
        ext = original_filename.split(".")[-1]
        res = f"{res}.{ext}"
        
    return res
