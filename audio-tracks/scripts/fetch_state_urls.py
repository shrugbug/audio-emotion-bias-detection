#!/usr/bin/env python3
"""
Fetch State URLs from IDEA Archive
Directly fetches HTML pages and extracts MP3 URLs
"""

import requests
import re
import json
import sys
from pathlib import Path
from urllib.parse import urljoin


def fetch_state_page(state_name, recording_num=1):
    """Fetch a state recording page and extract MP3 URL"""
    page_url = f"https://www.dialectsarchive.com/{state_name}-{recording_num}"
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        response = requests.get(page_url, headers=headers, timeout=10)
        
        if response.status_code == 404:
            return None, None
        
        if response.status_code != 200:
            print(f"⚠ HTTP {response.status_code} for {page_url}")
            return None, None
        
        html = response.text
        
        # Pattern 1: Look for <source> tag in <audio>
        source_pattern = r'<source[^>]+src=["\']([^"\']+\.mp3[^"\']*)["\']'
        matches = re.findall(source_pattern, html, re.IGNORECASE)
        
        if matches:
            audio_url = matches[0]
            # Ensure absolute URL
            if not audio_url.startswith('http'):
                audio_url = urljoin(page_url, audio_url)
            # Add query parameter if not present
            if '?_=' not in audio_url:
                audio_url += '?_=1' if '?' not in audio_url else '&_=1'
            return page_url, audio_url
        
        # Pattern 2: Look for direct MP3 links
        mp3_pattern = r'https://www\.dialectsarchive\.com/wp-content/uploads/(\d{4})/(\d{2})/[^"\']+\.mp3'
        matches = re.findall(mp3_pattern, html, re.IGNORECASE)
        
        if matches:
            # Reconstruct URL
            year, month = matches[0]
            state_prefix = state_name.replace('-', '')
            audio_url = f"https://www.dialectsarchive.com/wp-content/uploads/{year}/{month}/{state_prefix}{recording_num}.mp3?_=1"
            return page_url, audio_url
        
        return page_url, None
        
    except requests.RequestException as e:
        print(f"⚠ Error fetching {page_url}: {e}")
        return None, None


def discover_state_recordings(state_name, max_recordings=50):
    """Discover all recordings for a state"""
    print(f"\n{'='*60}")
    print(f"Discovering recordings for: {state_name.upper()}")
    print(f"{'='*60}")
    
    recordings = []
    
    for i in range(1, max_recordings + 1):
        page_url, audio_url = fetch_state_page(state_name, i)
        
        if page_url is None:
            # 404 means no more recordings
            break
        
        if audio_url:
            recording = {
                "id": f"{state_name}-{i}",
                "audio_url": audio_url,
                "page_url": page_url,
                "metadata": {
                    "notes": f"Auto-discovered - recording {i}"
                }
            }
            recordings.append(recording)
            print(f"✓ Found: {state_name}-{i} → {audio_url}")
        else:
            print(f"⚠ {state_name}-{i}: Page exists but no MP3 URL found")
            # Still add it so user can manually find URL
            recordings.append({
                "id": f"{state_name}-{i}",
                "audio_url": f"https://www.dialectsarchive.com/wp-content/uploads/YYYY/MM/{state_name.replace('-', '')}{i}.mp3?_=1",
                "page_url": page_url,
                "metadata": {
                    "notes": "Page exists - need to find URL manually"
                }
            })
    
    return recordings


def update_config(state_name, recordings):
    """Update state config file with discovered recordings"""
    config_file = Path(f'states/{state_name}/{state_name}_config.json')
    
    if not config_file.exists():
        print(f"⚠ Config file not found: {config_file}")
        return False
    
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    config['recordings'] = recordings
    config['total_recordings'] = len(recordings)
    
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✓ Updated config: {config_file}")
    print(f"  Found {len(recordings)} recordings")
    
    return True


def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/fetch_state_urls.py <state_name> [max_recordings]")
        print("Example: python3 scripts/fetch_state_urls.py arizona 10")
        sys.exit(1)
    
    state_name = sys.argv[1].lower()
    max_recordings = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    
    # Discover recordings
    recordings = discover_state_recordings(state_name, max_recordings)
    
    if not recordings:
        print(f"\n❌ No recordings found for {state_name}")
        sys.exit(1)
    
    # Update config
    if update_config(state_name, recordings):
        print(f"\n✅ Discovery complete for {state_name}")
        print(f"   Next: python3 scripts/download_state.py {state_name}")
    else:
        print(f"\n⚠ Could not update config file")


if __name__ == '__main__':
    main()

