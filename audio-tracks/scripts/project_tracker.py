#!/usr/bin/env python3
"""
IDEA Dialect Archive - Master Project Tracker
Shows progress across all U.S. states
"""

import json
from pathlib import Path
from collections import defaultdict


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


def check_state_status(state_name):
    """Check download status for a state"""
    state_dir = Path(f'states/{state_name}')
    
    if not state_dir.exists():
        return {
            'status': 'not_started',
            'recordings': 0,
            'size_mb': 0,
            'details': 'Not started'
        }
    
    config_file = state_dir / f'{state_name}_config.json'
    data_dir = state_dir / 'data'
    
    if not config_file.exists():
        return {
            'status': 'template',
            'recordings': 0,
            'size_mb': 0,
            'details': 'Template created'
        }
    
    # Load config
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    expected = len(config.get('recordings', []))
    
    # Count downloaded files
    if not data_dir.exists():
        return {
            'status': 'configured',
            'recordings': 0,
            'expected': expected,
            'size_mb': 0,
            'details': f'Config ready (0/{expected})'
        }
    
    # Count valid audio files
    downloaded = 0
    total_size = 0
    
    for rec_dir in data_dir.iterdir():
        if rec_dir.is_dir():
            mp3_files = list(rec_dir.glob('*.mp3'))
            if mp3_files:
                size = mp3_files[0].stat().st_size
                if size > 10000:  # Valid file
                    downloaded += 1
                    total_size += size
    
    size_mb = total_size / (1024 * 1024)
    
    if downloaded == expected:
        status = 'complete'
        details = f'Complete ({downloaded}/{expected})'
    elif downloaded > 0:
        status = 'partial'
        details = f'Partial ({downloaded}/{expected})'
    else:
        status = 'started'
        details = f'Started (0/{expected})'
    
    return {
        'status': status,
        'recordings': downloaded,
        'expected': expected,
        'size_mb': size_mb,
        'details': details
    }


def main():
    """Main tracker function"""
    print("="*80)
    print("IDEA DIALECT ARCHIVE - PROJECT TRACKER")
    print("Multi-State Audio Collection Progress")
    print("="*80)
    print()
    
    # Check all states
    states_data = {}
    status_counts = defaultdict(int)
    
    for state in US_STATES:
        states_data[state] = check_state_status(state)
        status_counts[states_data[state]['status']] += 1
    
    # Summary statistics
    total_recordings = sum(s['recordings'] for s in states_data.values())
    total_size = sum(s['size_mb'] for s in states_data.values())
    completed_states = status_counts['complete']
    
    print("📊 OVERALL PROGRESS")
    print("-"*80)
    print(f"States completed:     {completed_states}/50 ({completed_states/50*100:.1f}%)")
    print(f"Total recordings:     {total_recordings}")
    print(f"Total size:           {total_size:.2f} MB")
    print()
    
    print("📈 STATUS BREAKDOWN")
    print("-"*80)
    print(f"✅ Complete:          {status_counts['complete']}")
    print(f"🔄 Partial:           {status_counts['partial']}")
    print(f"⚙️  Configured:        {status_counts['configured']}")
    print(f"📝 Template created:  {status_counts['template']}")
    print(f"⭕ Not started:       {status_counts['not_started']}")
    print()
    
    # Detailed state list
    print("="*80)
    print("DETAILED STATE STATUS")
    print("="*80)
    print(f"{'State':<20} {'Status':<12} {'Files':<10} {'Size (MB)':<12} {'Details'}")
    print("-"*80)
    
    for state in US_STATES:
        data = states_data[state]
        
        # Status emoji
        status_icon = {
            'complete': '✅',
            'partial': '🔄',
            'configured': '⚙️',
            'template': '📝',
            'not_started': '⭕',
            'started': '🚀'
        }.get(data['status'], '❓')
        
        files_str = f"{data['recordings']}" if data['recordings'] > 0 else "-"
        if 'expected' in data:
            files_str = f"{data['recordings']}/{data['expected']}"
        
        size_str = f"{data['size_mb']:.1f}" if data['size_mb'] > 0 else "-"
        
        print(f"{state:<20} {status_icon} {data['status']:<10} {files_str:<10} {size_str:<12} {data['details']}")
    
    print("="*80)
    print()
    
    # Next steps
    if completed_states < 50:
        print("🎯 NEXT STEPS")
        print("-"*80)
        
        # Find states that need work
        not_started = [s for s in US_STATES if states_data[s]['status'] == 'not_started']
        partial = [s for s in US_STATES if states_data[s]['status'] == 'partial']
        
        if not_started:
            print(f"\nStart new state (choose from {len(not_started)} available):")
            for i, state in enumerate(not_started[:5], 1):
                print(f"  {i}. python3 scripts/discover_states.py --template {state}")
        
        if partial:
            print(f"\nComplete partial downloads:")
            for state in partial[:5]:
                print(f"  - python3 scripts/download_state.py {state}")
    else:
        print("🎊 CONGRATULATIONS!")
        print("-"*80)
        print("All 50 states completed!")
        print(f"Total: {total_recordings} recordings, {total_size:.2f} MB")
    
    print()


if __name__ == '__main__':
    main()

