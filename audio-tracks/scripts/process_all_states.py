#!/usr/bin/env python3
"""
Automated State Processor
Processes all 50 U.S. states from IDEA Archive
Discovers URLs, downloads files, creates configs, commits to git
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path
from download_state import StateDownloader


US_STATES = [
    'alabama', 'alaska', 'arizona', 'arkansas', 'california',
    'colorado', 'connecticut', 'delaware', 'florida', 'georgia',
    'hawaii', 'idaho', 'illinois', 'indiana', 'iowa',
    'kansas', 'kentucky', 'louisiana', 'maine', 'maryland',
    'massachusetts', 'michigan', 'minnesota', 'mississippi', 'missouri',
    'montana', 'nebraska', 'nevada', 'new-hampshire', 'new-jersey',
    'new-mexico', 'new-york', 'north-carolina', 'north-dakota', 'ohio',
    'oklahoma', 'oregon', 'pennsylvania', 'rhode-island', 'south-carolina',
    'south-dakota', 'tennessee', 'texas', 'utah', 'vermont',
    'virginia', 'washington', 'west-virginia', 'wisconsin', 'wyoming'
]


def git_commit_state(state_name, recordings_count):
    """Commit state completion to git"""
    try:
        # Check if git is initialized
        result = subprocess.run(
            ['git', 'status'],
            capture_output=True,
            text=True,
            cwd=Path.cwd()
        )
        
        if result.returncode != 0:
            print("⚠ Git not initialized. Skipping commit.")
            return False
        
        # Add state files
        subprocess.run(
            ['git', 'add', f'states/{state_name}/'],
            check=True,
            cwd=Path.cwd()
        )
        
        # Commit
        commit_msg = f"Add {state_name}: {recordings_count} recordings complete"
        subprocess.run(
            ['git', 'commit', '-m', commit_msg],
            check=True,
            cwd=Path.cwd()
        )
        
        print(f"✓ Committed to git: {commit_msg}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"⚠ Git commit failed: {e}")
        return False
    except Exception as e:
        print(f"⚠ Git error: {e}")
        return False


def discover_state_recordings(state_name):
    """Discover recordings for a state using web search"""
    print(f"\n{'='*60}")
    print(f"DISCOVERING: {state_name.upper()}")
    print(f"{'='*60}")
    
    # Try to find recordings by searching
    # This is a placeholder - in practice, we'd use web search API
    # For now, we'll try common patterns
    
    recordings = []
    max_recordings = 50  # Reasonable upper limit
    
    print(f"Searching for {state_name} recordings...")
    
    # Try to find recordings by checking pages
    for i in range(1, max_recordings + 1):
        page_url = f"https://www.dialectsarchive.com/{state_name}-{i}"
        
        # In a real implementation, we'd check if page exists
        # For now, we'll rely on manual discovery or web search
        
        # Placeholder - would need actual web scraping
        pass
    
    return recordings


def process_state(state_name, skip_existing=True):
    """Process a single state"""
    state_dir = Path(f'states/{state_name}')
    config_file = state_dir / f'{state_name}_config.json'
    
    # Skip if already complete
    if skip_existing and config_file.exists():
        with open(config_file, 'r') as f:
            config = json.load(f)
            if config.get('status') == 'complete':
                print(f"⏭️  {state_name.upper()}: Already complete, skipping")
                return True
    
    print(f"\n{'='*80}")
    print(f"PROCESSING STATE: {state_name.upper()}")
    print(f"{'='*80}")
    
    # Step 1: Create template if needed
    if not config_file.exists():
        print(f"Creating template for {state_name}...")
        subprocess.run([
            sys.executable, 'scripts/discover_states.py',
            '--template', state_name
        ], check=True)
    
    # Step 2: Check if config has URLs
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    recordings = config.get('recordings', [])
    if not recordings:
        print(f"⚠ {state_name}: No recordings in config. Need manual URL discovery.")
        return False
    
    # Check if URLs are placeholder
    has_placeholders = any('YYYY' in rec.get('audio_url', '') for rec in recordings)
    if has_placeholders:
        print(f"⚠ {state_name}: Config has placeholder URLs. Need to discover actual URLs.")
        print(f"   Visit: https://www.dialectsarchive.com/{state_name}")
        print(f"   Use browser DevTools or web search to find MP3 URLs")
        return False
    
    # Step 3: Download files
    print(f"Downloading {len(recordings)} recordings...")
    downloader = StateDownloader(state_name)
    success = downloader.download_all()
    
    if not success:
        print(f"⚠ {state_name}: Some downloads failed. Check URLs.")
        return False
    
    # Step 4: Update config status
    config['status'] = 'complete'
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    # Step 5: Commit to git
    git_commit_state(state_name, len(recordings))
    
    print(f"\n✅ {state_name.upper()}: COMPLETE!")
    return True


def main():
    """Main processing loop"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Process all U.S. states from IDEA Archive'
    )
    parser.add_argument(
        '--start-from',
        help='Start from this state (e.g., arizona)',
        default=None
    )
    parser.add_argument(
        '--states',
        nargs='+',
        help='Process specific states only',
        default=None
    )
    parser.add_argument(
        '--skip-existing',
        action='store_true',
        default=True,
        help='Skip states already marked complete'
    )
    
    args = parser.parse_args()
    
    # Determine which states to process
    if args.states:
        states_to_process = [s.lower() for s in args.states]
    else:
        states_to_process = US_STATES.copy()
        if args.start_from:
            start_idx = states_to_process.index(args.start_from.lower())
            states_to_process = states_to_process[start_idx:]
    
    print("="*80)
    print("IDEA ARCHIVE - AUTOMATED STATE PROCESSOR")
    print("="*80)
    print(f"States to process: {len(states_to_process)}")
    print(f"Starting from: {states_to_process[0] if states_to_process else 'N/A'}")
    print("="*80)
    
    completed = 0
    skipped = 0
    failed = 0
    
    for state in states_to_process:
        try:
            if process_state(state, skip_existing=args.skip_existing):
                completed += 1
            else:
                skipped += 1
                print(f"⏸️  {state}: Needs manual URL discovery")
        except KeyboardInterrupt:
            print("\n\n⚠ Interrupted by user")
            break
        except Exception as e:
            print(f"\n❌ {state}: Error - {e}")
            failed += 1
            import traceback
            traceback.print_exc()
        
        # Small delay between states
        time.sleep(1)
    
    # Summary
    print("\n" + "="*80)
    print("PROCESSING SUMMARY")
    print("="*80)
    print(f"✅ Completed: {completed}")
    print(f"⏸️  Skipped: {skipped}")
    print(f"❌ Failed: {failed}")
    print(f"📊 Total: {len(states_to_process)}")
    print("="*80)


if __name__ == '__main__':
    main()

