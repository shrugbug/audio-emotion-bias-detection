#!/usr/bin/env python3
"""
Trim "Comma Gets a Cure" passage from IDEA dialect recordings.

Extracts the standardized passage reading from each recording for controlled
emotion detection bias analysis. All speakers read the same neutral text,
so any emotion detected indicates model bias, not actual emotion.

Usage:
    python trim_passages.py
"""

import json
from pathlib import Path
from pydub import AudioSegment

# Define the samples with manually extracted timestamps from transcripts
# Format: (dialect_id, passage_start_sec, passage_end_sec)
SAMPLES = [
    # (Dialect_ID, start_time, end_time, gender, ethnicity, age)
    ("alabama-4", 10.88, 106.24, "female", "Black/African-American", "70s"),
    ("alaska-1", 11.74, 168.10, "female", "Tlingit (Native American)", "66"),
    ("arizona-1", 13.32, 164.62, "male", "Latino/Chicano", "25"),
    ("alabama-5", 11.46, 103.24, "male", "White", "~30"),
    ("alabama-3", 11.74, 92.64, "female", "White", "50"),
]

def trim_passage(audio_path: Path, start_sec: float, end_sec: float, output_path: Path) -> bool:
    """
    Extract a segment from an audio file and save as WAV.

    Args:
        audio_path: Path to input MP3 file
        start_sec: Start time in seconds
        end_sec: End time in seconds
        output_path: Path for output WAV file

    Returns:
        True if successful, False otherwise
    """
    try:
        # Load audio (pydub handles MP3 automatically if ffmpeg is installed)
        audio = AudioSegment.from_file(str(audio_path))

        # Convert to milliseconds for pydub
        start_ms = int(start_sec * 1000)
        end_ms = int(end_sec * 1000)

        # Extract segment
        passage = audio[start_ms:end_ms]

        # Export as WAV (SpeechBrain requirement)
        # Use 16kHz mono, which is standard for speech models
        passage = passage.set_frame_rate(16000).set_channels(1)
        passage.export(str(output_path), format="wav")

        print(f"  ✓ Created {output_path.name} ({end_sec - start_sec:.1f}s)")
        return True

    except Exception as e:
        print(f"  ✗ Error processing {audio_path.name}: {e}")
        return False


def main():
    """Extract Comma Gets a Cure passages from selected samples."""

    # Setup paths
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    output_dir = script_dir.parent / "trimmed_passages"
    output_dir.mkdir(exist_ok=True)

    print("=" * 60)
    print("Extracting 'Comma Gets a Cure' Passage Audio")
    print("=" * 60)
    print(f"\nInput directory: {data_dir}")
    print(f"Output directory: {output_dir}")
    print(f"\nProcessing {len(SAMPLES)} samples...\n")

    # Store metadata for later analysis
    metadata = []
    success_count = 0

    for dialect_id, start_sec, end_sec, gender, ethnicity, age in SAMPLES:
        audio_path = data_dir / f"{dialect_id}.mp3"
        output_path = output_dir / f"{dialect_id}_passage.wav"

        print(f"Processing: {dialect_id}")
        print(f"  Demographics: {gender}, {ethnicity}, age {age}")
        print(f"  Timestamps: {start_sec}s - {end_sec}s")

        if not audio_path.exists():
            print(f"  ✗ Audio file not found: {audio_path}")
            continue

        if trim_passage(audio_path, start_sec, end_sec, output_path):
            success_count += 1
            metadata.append({
                "dialect_id": dialect_id,
                "audio_path": str(output_path),
                "duration_sec": end_sec - start_sec,
                "gender": gender,
                "ethnicity": ethnicity,
                "age": age,
                "expected_emotion": "neutral",  # Reading scripted passage
            })

    # Save metadata for analysis
    metadata_path = output_dir / "passage_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n" + "=" * 60)
    print(f"Complete! Extracted {success_count}/{len(SAMPLES)} passages")
    print(f"Metadata saved to: {metadata_path}")
    print("=" * 60)

    # Print summary table
    print("\nSample Summary:")
    print("-" * 70)
    print(f"{'Dialect ID':<15} {'Gender':<10} {'Ethnicity':<25} {'Age':<5}")
    print("-" * 70)
    for m in metadata:
        print(f"{m['dialect_id']:<15} {m['gender']:<10} {m['ethnicity']:<25} {m['age']:<5}")
    print("-" * 70)

    return success_count == len(SAMPLES)


if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
