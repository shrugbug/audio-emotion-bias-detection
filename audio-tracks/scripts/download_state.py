#!/usr/bin/env python3
"""
Generic State Dialect Downloader
Downloads audio files for any U.S. state from IDEA Archive
"""

import os
import csv
import argparse
import urllib.request
import urllib.error
from pathlib import Path
import json


class StateDownloader:
    """Generic downloader for any state"""
    
    def __init__(self, state_name, config_file=None):
        self.state_name = state_name.lower()
        self.base_dir = Path(f'states/{self.state_name}')
        self.data_dir = self.base_dir / 'data'
        self.config_file = config_file or self.base_dir / f'{self.state_name}_config.json'
        self.recordings = []
        
    def load_config(self):
        """Load state configuration with URLs and metadata"""
        if not self.config_file.exists():
            print(f"❌ Config file not found: {self.config_file}")
            print(f"\nPlease create {self.config_file} with recording data.")
            print("\nExample format:")
            print("""
{
  "recordings": [
    {
      "id": "alabama-1",
      "audio_url": "https://www.dialectsarchive.com/wp-content/uploads/2012/08/alabama1.mp3?_=1",
      "page_url": "https://www.dialectsarchive.com/alabama-1",
      "metadata": {
        "age": 21,
        "gender": "male",
        "location": "Adamsville",
        "ethnicity": "Caucasian"
      }
    }
  ]
}
            """)
            return False
        
        with open(self.config_file, 'r') as f:
            config = json.load(f)
            self.recordings = config.get('recordings', [])
        
        print(f"✓ Loaded {len(self.recordings)} recordings for {self.state_name}")
        return True
    
    def download_file(self, url, destination, recording_id):
        """Download a file from URL to destination"""
        try:
            print(f"Downloading {recording_id}: {url}")
            
            # Add headers to mimic browser
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                }
            )
            
            urllib.request.urlretrieve(url, destination)
            
            # Check file size
            size = Path(destination).stat().st_size
            if size < 10000:
                print(f"⚠ Warning: File may be too small ({size} bytes)")
                return False
            
            size_mb = size / (1024 * 1024)
            print(f"✓ Downloaded: {size_mb:.2f} MB")
            return True
            
        except Exception as e:
            print(f"✗ Failed to download {recording_id}: {e}")
            return False
    
    def create_csv(self, recording, csv_path):
        """Create CSV metadata file for recording"""
        metadata = recording.get('metadata', {})
        
        fieldnames = ['Dialect_ID', 'Page_URL', 'Audio_URL', 'Age', 'Gender', 
                      'Location', 'Ethnicity', 'Birth_Year', 'Notes']
        
        with open(csv_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerow({
                'Dialect_ID': recording['id'],
                'Page_URL': recording.get('page_url', 'N/A'),
                'Audio_URL': recording['audio_url'],
                'Age': metadata.get('age', 'N/A'),
                'Gender': metadata.get('gender', 'N/A'),
                'Location': metadata.get('location', 'N/A'),
                'Ethnicity': metadata.get('ethnicity', 'N/A'),
                'Birth_Year': metadata.get('birth_year', 'N/A'),
                'Notes': metadata.get('notes', 'N/A'),
            })
        print(f"✓ Created CSV: {csv_path.name}")
    
    def download_all(self):
        """Download all recordings for this state"""
        if not self.load_config():
            return False
        
        # Create directories
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"DOWNLOADING {self.state_name.upper()} DIALECT RECORDINGS")
        print(f"{'='*60}\n")
        
        success_count = 0
        failed_count = 0
        
        for recording in self.recordings:
            rec_id = recording['id']
            rec_dir = self.data_dir / rec_id
            rec_dir.mkdir(exist_ok=True)
            
            print(f"\n{'-'*60}")
            print(f"Processing: {rec_id}")
            print(f"{'-'*60}")
            
            # Create CSV metadata
            csv_path = rec_dir / f'{rec_id}.csv'
            self.create_csv(recording, csv_path)
            
            # Download audio
            mp3_path = rec_dir / f'{rec_id}.mp3'
            if mp3_path.exists():
                size = mp3_path.stat().st_size
                if size > 10000:
                    print(f"✓ Audio already exists: {mp3_path.name} ({size/1024:.1f} KB)")
                    success_count += 1
                    continue
            
            if self.download_file(recording['audio_url'], str(mp3_path), rec_id):
                success_count += 1
            else:
                failed_count += 1
        
        # Summary
        print(f"\n{'='*60}")
        print(f"DOWNLOAD SUMMARY")
        print(f"{'='*60}")
        print(f"Total recordings: {len(self.recordings)}")
        print(f"✓ Successful: {success_count}")
        print(f"✗ Failed: {failed_count}")
        
        if failed_count > 0:
            print(f"\n⚠ {failed_count} files failed to download.")
            print("Check URLs and try downloading manually via browser.")
        else:
            print(f"\n🎉 All recordings downloaded successfully!")
        
        print(f"\nData saved to: {self.data_dir}")
        print(f"Run validation: python3 scripts/check_audio.py {self.data_dir}")
        
        return failed_count == 0


def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Download IDEA dialect recordings for a U.S. state'
    )
    parser.add_argument(
        'state',
        help='State name (e.g., alabama, california, texas)'
    )
    parser.add_argument(
        '--config',
        help='Path to config JSON file (default: states/<state>/<state>_config.json)'
    )
    
    args = parser.parse_args()
    
    downloader = StateDownloader(args.state, args.config)
    downloader.download_all()


if __name__ == '__main__':
    main()

