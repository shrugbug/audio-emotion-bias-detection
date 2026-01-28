#!/usr/bin/env python3
"""
Audio Check Script for Alabama Dialect Recordings
Validates downloaded audio files: existence, size, format, and integrity
"""

import os
import csv
import wave
import struct
from pathlib import Path
from collections import defaultdict

# Define expected recordings
EXPECTED_RECORDINGS = [
    'alabama-1', 'alabama-2', 'alabama-3', 'alabama-4', 'alabama-5',
    'alabama-6', 'alabama-7', 'alabama-8', 'alabama-9', 'alabama-10',
    'alabama-11', 'alabama-12', 'alabama-13', 'alabama-14'
]

class AudioChecker:
    def __init__(self, base_dir='states/alabama/data'):
        self.base_dir = Path(base_dir)
        self.results = defaultdict(dict)
        self.passed = []
        self.warnings = []
        self.errors = []
        
    def check_file_exists(self, recording_id):
        """Check if audio file exists"""
        mp3_path = self.base_dir / recording_id / f'{recording_id}.mp3'
        csv_path = self.base_dir / recording_id / f'{recording_id}.csv'
        
        self.results[recording_id]['mp3_exists'] = mp3_path.exists()
        self.results[recording_id]['csv_exists'] = csv_path.exists()
        self.results[recording_id]['mp3_path'] = str(mp3_path)
        self.results[recording_id]['csv_path'] = str(csv_path)
        
        return mp3_path.exists()
    
    def check_file_size(self, recording_id):
        """Check if file size is reasonable (>10KB)"""
        mp3_path = self.base_dir / recording_id / f'{recording_id}.mp3'
        
        if not mp3_path.exists():
            return False, 0
        
        size = mp3_path.stat().st_size
        self.results[recording_id]['size_bytes'] = size
        self.results[recording_id]['size_kb'] = round(size / 1024, 2)
        
        # Audio files should be at least 10KB
        is_valid = size > 10000
        return is_valid, size
    
    def check_mp3_header(self, recording_id):
        """Check if file has valid MP3 header"""
        mp3_path = self.base_dir / recording_id / f'{recording_id}.mp3'
        
        if not mp3_path.exists():
            return False
        
        try:
            with open(mp3_path, 'rb') as f:
                # Read first 3 bytes to check for MP3 header
                header = f.read(3)
                
                # Check for ID3 tag (ID3v2)
                if header == b'ID3':
                    self.results[recording_id]['format'] = 'MP3 (ID3)'
                    return True
                
                # Check for MP3 frame sync (0xFF 0xFB or similar)
                if header[0:2] == b'\xff\xfb' or header[0:2] == b'\xff\xf3':
                    self.results[recording_id]['format'] = 'MP3 (Frame)'
                    return True
                
                # Check for RIFF header (might be misnamed WAV)
                if header[0:3] == b'RIF':
                    self.results[recording_id]['format'] = 'RIFF/WAV'
                    return True
                    
                self.results[recording_id]['format'] = f'Unknown ({header.hex()})'
                return False
                
        except Exception as e:
            self.results[recording_id]['format'] = f'Error: {e}'
            return False
    
    def check_csv_metadata(self, recording_id):
        """Check CSV file and extract metadata"""
        csv_path = self.base_dir / recording_id / f'{recording_id}.csv'
        
        if not csv_path.exists():
            return False
        
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                row = next(reader)
                
                self.results[recording_id]['metadata'] = {
                    'gender': row.get('Gender', 'N/A'),
                    'ethnicity': row.get('Ethnicity', 'N/A'),
                    'location': row.get('Location', 'N/A'),
                    'age': row.get('Age', 'N/A')
                }
                return True
                
        except Exception as e:
            self.results[recording_id]['metadata_error'] = str(e)
            return False
    
    def check_recording(self, recording_id):
        """Perform all checks for a recording"""
        print(f"\n{'='*60}")
        print(f"Checking: {recording_id}")
        print('='*60)
        
        # Check existence
        exists = self.check_file_exists(recording_id)
        if not exists:
            error_msg = f"{recording_id}: Audio file missing"
            self.errors.append(error_msg)
            print(f"✗ MISSING: {recording_id}.mp3")
            return False
        
        print(f"✓ File exists: {recording_id}.mp3")
        
        # Check size
        size_valid, size = self.check_file_size(recording_id)
        if not size_valid:
            error_msg = f"{recording_id}: File too small ({size} bytes)"
            self.errors.append(error_msg)
            print(f"✗ File too small: {size} bytes")
            return False
        
        print(f"✓ File size OK: {self.results[recording_id]['size_kb']} KB")
        
        # Check format
        format_valid = self.check_mp3_header(recording_id)
        format_type = self.results[recording_id].get('format', 'Unknown')
        
        if not format_valid:
            warning_msg = f"{recording_id}: Invalid or unknown format ({format_type})"
            self.warnings.append(warning_msg)
            print(f"⚠ Format issue: {format_type}")
        else:
            print(f"✓ Format valid: {format_type}")
        
        # Check CSV metadata
        csv_valid = self.check_csv_metadata(recording_id)
        if csv_valid:
            metadata = self.results[recording_id]['metadata']
            print(f"✓ Metadata: {metadata['gender']}, {metadata['ethnicity']}, {metadata['location']}")
        else:
            warning_msg = f"{recording_id}: CSV metadata issue"
            self.warnings.append(warning_msg)
            print(f"⚠ CSV metadata issue")
        
        # Overall status
        if format_valid and size_valid:
            self.passed.append(recording_id)
            print(f"\n✓ {recording_id}: PASSED")
            return True
        else:
            print(f"\n⚠ {recording_id}: PASSED WITH WARNINGS")
            return True
    
    def run_all_checks(self):
        """Run checks on all expected recordings"""
        print("\n" + "="*60)
        print("ALABAMA DIALECT ARCHIVE - AUDIO FILE CHECKER")
        print("="*60)
        
        for recording_id in EXPECTED_RECORDINGS:
            self.check_recording(recording_id)
        
        self.print_summary()
    
    def print_summary(self):
        """Print summary report"""
        print("\n" + "="*60)
        print("SUMMARY REPORT")
        print("="*60)
        
        total = len(EXPECTED_RECORDINGS)
        print(f"\nTotal recordings expected: {total}")
        print(f"✓ Passed: {len(self.passed)}")
        print(f"⚠ Warnings: {len(self.warnings)}")
        print(f"✗ Errors: {len(self.errors)}")
        
        if self.warnings:
            print("\n⚠ WARNINGS:")
            for warning in self.warnings:
                print(f"  - {warning}")
        
        if self.errors:
            print("\n✗ ERRORS:")
            for error in self.errors:
                print(f"  - {error}")
        
        if not self.errors and not self.warnings:
            print("\n🎉 ALL CHECKS PASSED!")
        elif not self.errors:
            print("\n✓ All files present, but some warnings")
        
        # Statistics
        total_size = sum(self.results[rid].get('size_bytes', 0) for rid in EXPECTED_RECORDINGS)
        print(f"\nTotal size: {round(total_size / (1024*1024), 2)} MB")
        
        # File list
        print("\n" + "-"*60)
        print("FILE DETAILS:")
        print("-"*60)
        print(f"{'Recording ID':<15} {'Size (KB)':<12} {'Format':<20}")
        print("-"*60)
        
        for recording_id in EXPECTED_RECORDINGS:
            size_kb = self.results[recording_id].get('size_kb', 0)
            format_type = self.results[recording_id].get('format', 'N/A')
            print(f"{recording_id:<15} {size_kb:<12} {format_type:<20}")
        
        print("="*60 + "\n")
    
    def save_report(self, output_file='audio_check_report.txt'):
        """Save report to file"""
        try:
            with open(output_file, 'w') as f:
                f.write("="*60 + "\n")
                f.write("ALABAMA DIALECT ARCHIVE - AUDIO CHECK REPORT\n")
                f.write("="*60 + "\n\n")
                
                f.write(f"Total recordings: {len(EXPECTED_RECORDINGS)}\n")
                f.write(f"Passed: {len(self.passed)}\n")
                f.write(f"Warnings: {len(self.warnings)}\n")
                f.write(f"Errors: {len(self.errors)}\n\n")
                
                f.write("-"*60 + "\n")
                f.write(f"{'Recording ID':<15} {'Size (KB)':<12} {'Format':<20}\n")
                f.write("-"*60 + "\n")
                
                for recording_id in EXPECTED_RECORDINGS:
                    size_kb = self.results[recording_id].get('size_kb', 0)
                    format_type = self.results[recording_id].get('format', 'N/A')
                    f.write(f"{recording_id:<15} {size_kb:<12} {format_type:<20}\n")
                
                f.write("\n")
                
                if self.errors:
                    f.write("\nERRORS:\n")
                    for error in self.errors:
                        f.write(f"  - {error}\n")
                
                if self.warnings:
                    f.write("\nWARNINGS:\n")
                    for warning in self.warnings:
                        f.write(f"  - {warning}\n")
            
            print(f"Report saved to: {output_file}")
        except PermissionError:
            print(f"⚠ Could not save report to {output_file} (permission denied)")
            print("Report displayed above.")


def main():
    """Main function"""
    import sys
    
    # Accept directory as command line argument
    if len(sys.argv) > 1:
        data_dir = sys.argv[1]
        print(f"Checking audio files in: {data_dir}\n")
        checker = AudioChecker(data_dir)
    else:
        checker = AudioChecker()
    
    checker.run_all_checks()
    checker.save_report()


if __name__ == '__main__':
    main()

