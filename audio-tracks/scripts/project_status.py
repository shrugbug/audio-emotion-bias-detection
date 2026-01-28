#!/usr/bin/env python3
"""
Project Status Checker
Shows current status of Alabama Dialect Archive project
"""

import os
from pathlib import Path

def check_project_status():
    """Check and display project status"""
    print("="*70)
    print("ALABAMA DIALECT ARCHIVE - PROJECT STATUS")
    print("="*70)
    print()
    
    # Check directories
    base_dir = Path('alabama_dialect_archive')
    if not base_dir.exists():
        print("❌ Directory 'alabama_dialect_archive' not found")
        print("   Run: mkdir -p alabama_dialect_archive")
        return
    
    print("✓ Base directory exists: alabama_dialect_archive/")
    print()
    
    # Check for recordings
    expected_recordings = [f'alabama-{i}' for i in range(1, 15)]
    
    recordings_status = []
    for rec_id in expected_recordings:
        rec_dir = base_dir / rec_id
        mp3_file = rec_dir / f'{rec_id}.mp3'
        csv_file = rec_dir / f'{rec_id}.csv'
        
        status = {
            'id': rec_id,
            'dir_exists': rec_dir.exists(),
            'mp3_exists': mp3_file.exists(),
            'csv_exists': csv_file.exists(),
            'mp3_size': mp3_file.stat().st_size if mp3_file.exists() else 0
        }
        recordings_status.append(status)
    
    # Count statistics
    dirs_exist = sum(1 for s in recordings_status if s['dir_exists'])
    mp3s_exist = sum(1 for s in recordings_status if s['mp3_exists'])
    csvs_exist = sum(1 for s in recordings_status if s['csv_exists'])
    valid_mp3s = sum(1 for s in recordings_status if s['mp3_size'] > 10000)
    
    print(f"📊 STATISTICS")
    print("-"*70)
    print(f"Directories created: {dirs_exist}/14")
    print(f"MP3 files present:   {mp3s_exist}/14")
    print(f"CSV files present:   {csvs_exist}/14")
    print(f"Valid MP3s (>10KB):  {valid_mp3s}/14")
    print()
    
    # Detailed status
    print(f"📁 DETAILED STATUS")
    print("-"*70)
    print(f"{'Recording':<12} {'Dir':<5} {'MP3':<5} {'CSV':<5} {'Size (KB)':<12} {'Status'}")
    print("-"*70)
    
    for status in recordings_status:
        dir_mark = "✓" if status['dir_exists'] else "✗"
        mp3_mark = "✓" if status['mp3_exists'] else "✗"
        csv_mark = "✓" if status['csv_exists'] else "✗"
        size_kb = round(status['mp3_size'] / 1024, 1)
        
        if status['mp3_size'] > 10000:
            file_status = "READY"
        elif status['mp3_exists']:
            file_status = "TOO SMALL (404 error)"
        else:
            file_status = "MISSING"
        
        print(f"{status['id']:<12} {dir_mark:<5} {mp3_mark:<5} {csv_mark:<5} {size_kb:<12} {file_status}")
    
    print()
    
    # Overall status
    print("="*70)
    if valid_mp3s == 14:
        print("✅ PROJECT COMPLETE!")
        print("   All 14 audio files downloaded and validated.")
        print("   Run: python3 check_audio.py")
    elif mp3s_exist == 14 and valid_mp3s == 0:
        print("⚠️  FILES NEED RE-DOWNLOAD")
        print("   All files exist but are too small (404 error pages).")
        print("   Download manually through browser.")
    elif mp3s_exist > 0:
        print(f"🔄 PARTIALLY COMPLETE ({valid_mp3s}/14 valid)")
        print(f"   Download remaining {14 - valid_mp3s} files manually.")
    else:
        print("❌ NOT STARTED")
        print("   No audio files downloaded yet.")
        print("   See QUICK_START.md for instructions.")
    print("="*70)
    print()
    
    # Show available scripts
    print("📝 AVAILABLE SCRIPTS")
    print("-"*70)
    
    scripts = [
        ('check_audio.py', 'Validate audio files (Python)'),
        ('check_audio.sh', 'Validate audio files (Bash)'),
        ('download_with_browser.py', 'Browser automation (needs Selenium)'),
        ('generate_download_commands.py', 'Generate download commands'),
        ('manual_download_commands.sh', 'Ready-to-run download script'),
    ]
    
    for script, description in scripts:
        exists = Path(script).exists()
        mark = "✓" if exists else "✗"
        print(f"{mark} {script:<32} - {description}")
    
    print()
    print("📖 DOCUMENTATION")
    print("-"*70)
    print("✓ QUICK_START.md - Quick start guide (read this first!)")
    print("✓ README.md      - Complete documentation")
    print("✓ alabama_urls.txt - All recording URLs")
    print()
    
    # Next steps
    if valid_mp3s < 14:
        print("🎯 NEXT STEPS")
        print("-"*70)
        print("1. Open QUICK_START.md for instructions")
        print("2. Download audio files manually through browser:")
        print("   Option A: Use browser download extension")
        print("   Option B: Visit each page and save audio")
        print("   Option C: Run: bash manual_download_commands.sh")
        print("3. After download, run: python3 check_audio.py")
        print()
    else:
        print("🎯 NEXT STEPS")
        print("-"*70)
        print("✓ Project setup complete!")
        print("  Begin your dialect analysis work.")
        print()


if __name__ == '__main__':
    check_project_status()

