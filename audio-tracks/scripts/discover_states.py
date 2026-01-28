#!/usr/bin/env python3
"""
IDEA Archive State Discovery Tool
Discovers available states and recordings on dialectsarchive.com
"""

import argparse
import json
from pathlib import Path


# List of all 50 U.S. states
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


def list_states():
    """List all U.S. states for IDEA archive"""
    print("="*60)
    print("50 U.S. STATES FOR IDEA ARCHIVE")
    print("="*60)
    print("\nBase URL pattern:")
    print("  https://www.dialectsarchive.com/<state>")
    print("  https://www.dialectsarchive.com/<state>-<number>")
    print("\n" + "="*60)
    
    for i, state in enumerate(US_STATES, 1):
        url = f"https://www.dialectsarchive.com/{state}"
        print(f"{i:2d}. {state:20s} → {url}")
    
    print("\n" + "="*60)
    print(f"Total: {len(US_STATES)} states")
    print("="*60)


def create_state_template(state_name):
    """Create a template config file for a new state"""
    state_dir = Path(f'states/{state_name}')
    state_dir.mkdir(parents=True, exist_ok=True)
    
    config_file = state_dir / f'{state_name}_config.json'
    
    if config_file.exists():
        print(f"⚠ Config already exists: {config_file}")
        response = input("Overwrite? (y/n): ")
        if response.lower() != 'y':
            return
    
    template = {
        "state": state_name,
        "base_url": f"https://www.dialectsarchive.com/{state_name}",
        "recordings": [
            {
                "id": f"{state_name}-1",
                "audio_url": f"https://www.dialectsarchive.com/wp-content/uploads/YYYY/MM/{state_name}1.mp3?_=1",
                "page_url": f"https://www.dialectsarchive.com/{state_name}-1",
                "metadata": {
                    "age": "UNKNOWN",
                    "gender": "UNKNOWN",
                    "location": "UNKNOWN",
                    "ethnicity": "UNKNOWN",
                    "birth_year": "UNKNOWN",
                    "notes": "Template - update with actual data"
                }
            }
        ],
        "notes": [
            "This is a template config file.",
            "To complete:",
            "1. Visit https://www.dialectsarchive.com/<state> to see available recordings",
            "2. For each recording, visit the page and find audio URL using browser DevTools",
            "3. Add each recording to the 'recordings' array above",
            "4. Update metadata from the page information",
            "5. Run: python3 scripts/download_state.py <state>"
        ]
    }
    
    with open(config_file, 'w') as f:
        json.dump(template, f, indent=2)
    
    print(f"✓ Created template: {config_file}")
    print(f"\nNext steps:")
    print(f"1. Visit https://www.dialectsarchive.com/{state_name}")
    print(f"2. Use browser DevTools to find audio URLs")
    print(f"3. Edit {config_file} with actual URLs")
    print(f"4. Run: python3 scripts/download_state.py {state_name}")


def show_url_discovery_guide():
    """Show guide for discovering URLs using browser DevTools"""
    print("="*60)
    print("HOW TO DISCOVER AUDIO URLs")
    print("="*60)
    print("""
1. Visit the state's page:
   Example: https://www.dialectsarchive.com/california-1

2. Open Browser DevTools:
   - Chrome/Firefox: Press F12 or Cmd+Option+I (Mac)
   - Safari: Enable Developer menu, then Cmd+Option+I

3. Go to Network Tab:
   - Click 'Network' in DevTools
   - Filter by 'Media' or search for '.mp3'

4. Play the Audio:
   - Click play on the audio player on the page
   - Watch Network tab for .mp3 requests

5. Find the Request:
   - Look for a request ending in .mp3
   - Right-click → Copy → Copy URL
   
6. Verify the URL:
   - URL should include query parameter: ?_=1
   - May be in /YYYY/MM/ directory structure
   - Year/month may vary per recording

EXAMPLE URLs from Alabama:
  2012/08/alabama1.mp3?_=1   (recording 1)
  2011/08/alabama2.mp3?_=1   (recordings 2-13)
  2021/05/alabama14.mp3?_=1  (recording 14 - re-uploaded)

KEY LESSON: Files may be in different year/month directories!
Always check each recording individually.
    """)
    print("="*60)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Discover and set up IDEA dialect states'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all 50 U.S. states'
    )
    parser.add_argument(
        '--template',
        metavar='STATE',
        help='Create template config for a state'
    )
    parser.add_argument(
        '--guide',
        action='store_true',
        help='Show URL discovery guide'
    )
    
    args = parser.parse_args()
    
    if args.list:
        list_states()
    elif args.template:
        create_state_template(args.template.lower())
    elif args.guide:
        show_url_discovery_guide()
    else:
        parser.print_help()
        print("\n" + "="*60)
        print("Quick Start Examples:")
        print("="*60)
        print("List all states:")
        print("  python3 scripts/discover_states.py --list")
        print("\nCreate template for new state:")
        print("  python3 scripts/discover_states.py --template california")
        print("\nShow URL discovery guide:")
        print("  python3 scripts/discover_states.py --guide")


if __name__ == '__main__':
    main()

