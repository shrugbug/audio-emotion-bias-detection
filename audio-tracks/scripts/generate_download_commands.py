#!/usr/bin/env python3
"""
Generate Manual Download Commands
Creates shell commands for manually downloading audio files
"""

RECORDINGS = [
    ('alabama-1', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama1.mp3'),
    ('alabama-2', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama2.mp3'),
    ('alabama-3', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama3.mp3'),
    ('alabama-4', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama4.mp3'),
    ('alabama-5', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama5.mp3'),
    ('alabama-6', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama6.mp3'),
    ('alabama-7', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama7.mp3'),
    ('alabama-8', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama8.mp3'),
    ('alabama-9', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama9.mp3'),
    ('alabama-10', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama10.mp3'),
    ('alabama-11', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama11.mp3'),
    ('alabama-12', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama12.mp3'),
    ('alabama-13', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama13.mp3'),
    ('alabama-14', 'https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama14.mp3'),
]

def generate_curl_commands():
    """Generate curl commands for each file"""
    print("# Alabama Dialect Archive - Manual Download Commands")
    print("# Copy and paste these commands to download files manually\n")
    print("# Create base directory")
    print("mkdir -p alabama_dialect_archive\n")
    
    for rec_id, url in RECORDINGS:
        print(f"# Download {rec_id}")
        print(f"mkdir -p alabama_dialect_archive/{rec_id}")
        print(f"curl -o alabama_dialect_archive/{rec_id}/{rec_id}.mp3 '{url}'")
        print()

def generate_wget_commands():
    """Generate wget commands for each file"""
    print("\n# Using wget (if preferred over curl):")
    print("mkdir -p alabama_dialect_archive\n")
    
    for rec_id, url in RECORDINGS:
        print(f"mkdir -p alabama_dialect_archive/{rec_id}")
        print(f"wget -O alabama_dialect_archive/{rec_id}/{rec_id}.mp3 '{url}'")
        print()

def generate_browser_urls():
    """Generate list of URLs for browser downloading"""
    print("\n# Direct URLs (for browser downloads or download managers):\n")
    for rec_id, url in RECORDINGS:
        print(f"{rec_id}: {url}")

def save_to_file():
    """Save commands to a file"""
    with open('manual_download_commands.sh', 'w') as f:
        f.write("#!/bin/bash\n")
        f.write("# Alabama Dialect Archive - Manual Download Script\n")
        f.write("# Run this script to download all files\n\n")
        f.write("mkdir -p alabama_dialect_archive\n\n")
        
        for rec_id, url in RECORDINGS:
            f.write(f"echo 'Downloading {rec_id}...'\n")
            f.write(f"mkdir -p alabama_dialect_archive/{rec_id}\n")
            f.write(f"curl -o alabama_dialect_archive/{rec_id}/{rec_id}.mp3 '{url}'\n")
            f.write("echo\n\n")
        
        f.write("echo 'Download complete!'\n")
        f.write("echo 'Run: python3 check_audio.py'\n")
    
    print("\n✓ Commands saved to: manual_download_commands.sh")
    print("Run with: bash manual_download_commands.sh")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--save':
        save_to_file()
    else:
        print("Alabama Dialect Archive - Download Command Generator")
        print("="*60)
        generate_curl_commands()
        print("\n" + "="*60)
        generate_browser_urls()
        print("\n" + "="*60)
        print("\nTo save as a script: python3 generate_download_commands.py --save")

