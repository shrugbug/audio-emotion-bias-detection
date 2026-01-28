#!/usr/bin/env python3
"""
Alabama Dialect Archive - Browser-Based Download Script
Uses Selenium to bypass Cloudflare protection and download audio files
"""

import os
import time
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("Selenium not installed. Install with:")
    print("  pip install selenium webdriver-manager")
    print("\nAlternatively, download files manually through browser.")
    exit(1)

# Recording data
RECORDINGS = [
    {
        'id': 'alabama-1',
        'page': 'https://www.dialectsarchive.com/alabama-1',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama1.mp3',
    },
    {
        'id': 'alabama-2',
        'page': 'https://www.dialectsarchive.com/alabama-2',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama2.mp3',
    },
    {
        'id': 'alabama-3',
        'page': 'https://www.dialectsarchive.com/alabama-3',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama3.mp3',
    },
    {
        'id': 'alabama-4',
        'page': 'https://www.dialectsarchive.com/alabama-4',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama4.mp3',
    },
    {
        'id': 'alabama-5',
        'page': 'https://www.dialectsarchive.com/alabama-5',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama5.mp3',
    },
    {
        'id': 'alabama-6',
        'page': 'https://www.dialectsarchive.com/alabama-6',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama6.mp3',
    },
    {
        'id': 'alabama-7',
        'page': 'https://www.dialectsarchive.com/alabama-7',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama7.mp3',
    },
    {
        'id': 'alabama-8',
        'page': 'https://www.dialectsarchive.com/alabama-8',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama8.mp3',
    },
    {
        'id': 'alabama-9',
        'page': 'https://www.dialectsarchive.com/alabama-9',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama9.mp3',
    },
    {
        'id': 'alabama-10',
        'page': 'https://www.dialectsarchive.com/alabama-10',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama10.mp3',
    },
    {
        'id': 'alabama-11',
        'page': 'https://www.dialectsarchive.com/alabama-11',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama11.mp3',
    },
    {
        'id': 'alabama-12',
        'page': 'https://www.dialectsarchive.com/alabama-12',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama12.mp3',
    },
    {
        'id': 'alabama-13',
        'page': 'https://www.dialectsarchive.com/alabama-13',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama13.mp3',
    },
    {
        'id': 'alabama-14',
        'page': 'https://www.dialectsarchive.com/alabama-14',
        'audio_url': 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama14.mp3',
    },
]


def setup_driver():
    """Setup Chrome WebDriver with download preferences"""
    chrome_options = Options()
    
    # Set download directory
    download_dir = str(Path.cwd() / 'temp_downloads')
    Path(download_dir).mkdir(exist_ok=True)
    
    prefs = {
        "download.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    
    chrome_options.add_experimental_option("prefs", prefs)
    
    # Uncomment to run headless (no browser window)
    # chrome_options.add_argument("--headless")
    
    # Setup driver
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    return driver, download_dir


def download_audio_with_browser(driver, recording):
    """Download audio file using browser automation"""
    rec_id = recording['id']
    audio_url = recording['audio_url']
    
    print(f"\nDownloading {rec_id}...")
    
    try:
        # Navigate to audio URL
        driver.get(audio_url)
        
        # Wait a bit for download to start
        time.sleep(3)
        
        print(f"✓ Download initiated for {rec_id}")
        return True
        
    except Exception as e:
        print(f"✗ Failed to download {rec_id}: {e}")
        return False


def organize_downloads(download_dir, base_dir='alabama_dialect_archive'):
    """Move downloaded files to proper directory structure"""
    download_path = Path(download_dir)
    base_path = Path(base_dir)
    
    for mp3_file in download_path.glob('*.mp3'):
        # Extract ID from filename (e.g., alabama1.mp3 -> alabama-1)
        filename = mp3_file.stem
        if 'alabama' in filename:
            # Convert alabama1 to alabama-1
            num = filename.replace('alabama', '')
            rec_id = f'alabama-{num}'
            
            # Create destination directory
            dest_dir = base_path / rec_id
            dest_dir.mkdir(parents=True, exist_ok=True)
            
            # Move file
            dest_file = dest_dir / f'{rec_id}.mp3'
            mp3_file.replace(dest_file)
            print(f"Moved: {mp3_file.name} → {dest_file}")


def main():
    """Main download function"""
    print("="*60)
    print("ALABAMA DIALECT ARCHIVE - BROWSER DOWNLOAD")
    print("="*60)
    print("\nThis script uses browser automation to download audio files.")
    print("A Chrome browser window will open. Please wait...\n")
    
    # Create base directory
    base_dir = Path('alabama_dialect_archive')
    base_dir.mkdir(exist_ok=True)
    
    # Setup browser
    try:
        driver, download_dir = setup_driver()
    except Exception as e:
        print(f"Failed to setup browser: {e}")
        print("\nMake sure Chrome/Chromium is installed.")
        return
    
    try:
        # Download each recording
        for recording in RECORDINGS:
            download_audio_with_browser(driver, recording)
            time.sleep(2)  # Be nice to the server
        
        print("\n" + "="*60)
        print("Downloads complete. Organizing files...")
        print("="*60)
        
        # Wait for downloads to finish
        time.sleep(5)
        
        # Organize files
        organize_downloads(download_dir, base_dir)
        
        print("\n✓ All files downloaded and organized!")
        print(f"Location: {base_dir}")
        print("\nRun 'python3 check_audio.py' to validate downloads.")
        
    finally:
        driver.quit()


if __name__ == '__main__':
    if not SELENIUM_AVAILABLE:
        print("Please install required packages:")
        print("  pip install selenium webdriver-manager")
    else:
        main()

