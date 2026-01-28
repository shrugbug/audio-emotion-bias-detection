#!/usr/bin/env python3
"""
Trim passage audio using text-aligned timestamps.

Extracts exactly 10 seconds starting from the first word of the passage
to ensure all samples contain the same content section.

For Comma Gets a Cure: starts at "Sarah was a nurse..."
For Rainbow Passage: starts at "When the sunlight strikes raindrops..."
"""

import json
import os
from pathlib import Path

# Try to import audio libraries
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    print("Warning: pydub not available, will skip audio extraction")

SEGMENT_DURATION_MS = 10000  # 10 seconds in milliseconds

# Phrases that mark the START of each passage (after copyright notice)
# Order matters - more specific first
# Include phrases that appear early in the passage for coarse-timestamp transcripts
COMMA_START_PHRASES = [
    "sarah perry was a veterinary nurse",
    "sarah petty was a veterinary nurse",  # typo in some transcripts
    "sarah perry was a nurse",
    "sarah was a nurse",
    "sarah perry",  # fallback
    "sarah petty",  # fallback
    "veterinary nurse who had been working",  # for coarse chunks
    "here's a story for you",  # intro phrase
    "happy to start a new job",  # early passage
    "old zoo in a deserted district",  # early passage
    "superb private practice",  # early passage
]
RAINBOW_START_PHRASES = [
    "when the sunlight strikes raindrops",
    "when the sunlight strikes",
    "when sunlight strikes",
    "sunlight strikes rain",  # for coarse chunks
    "act as a prism",  # early passage
]


def find_passage_start(transcript_path, passage_type="comma"):
    """
    Find the timestamp where the passage actually starts (after copyright).

    Returns: start_time in seconds, or None if not found
    """
    with open(transcript_path) as f:
        data = json.load(f)

    segments = data.get("segments", [])

    if passage_type == "comma":
        start_phrases = COMMA_START_PHRASES
    else:
        start_phrases = RAINBOW_START_PHRASES

    for seg in segments:
        text = seg.get("text", "").lower().strip()
        for phrase in start_phrases:
            if phrase in text:
                return seg.get("start", None)

    return None


def find_passage_end(transcript_path, passage_type="comma"):
    """
    Find the timestamp where the passage ends.

    Returns: end_time in seconds, or None if not found
    """
    with open(transcript_path) as f:
        data = json.load(f)

    segments = data.get("segments", [])

    if passage_type == "comma":
        end_phrases = ["fair price for a cure", "fair price for the cure"]
    else:
        end_phrases = ["the rainbow is a division", "division of white light"]

    for seg in segments:
        text = seg.get("text", "").lower().strip()
        for phrase in end_phrases:
            if phrase in text:
                return seg.get("end", None)

    return None


def extract_audio_segment(audio_path, output_path, start_ms, duration_ms):
    """Extract a segment from audio file."""
    if not PYDUB_AVAILABLE:
        return False

    audio = AudioSegment.from_mp3(audio_path)

    # Extract segment
    end_ms = start_ms + duration_ms
    segment = audio[start_ms:end_ms]

    # Export as WAV (16kHz mono for model compatibility)
    segment = segment.set_frame_rate(16000).set_channels(1)
    segment.export(output_path, format="wav")

    return True


def main():
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    transcripts_dir = data_dir / "transcripts-json"
    output_dir = script_dir.parent / "trimmed_passages_aligned"

    # Load passage samples
    samples_path = script_dir.parent / "experiments" / "passage_samples.json"

    if not samples_path.exists():
        print(f"Error: {samples_path} not found. Run the passage finder first.")
        return 1

    with open(samples_path) as f:
        samples_data = json.load(f)

    comma_samples = samples_data.get("comma_samples", [])
    rainbow_samples = samples_data.get("rainbow_samples", [])

    print("=" * 70)
    print("Text-Aligned Passage Extraction")
    print("=" * 70)
    print(f"\nExtracting {SEGMENT_DURATION_MS/1000:.0f} seconds from passage start")
    print(f"Comma samples: {len(comma_samples)}")
    print(f"Rainbow samples: {len(rainbow_samples)}")

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    results = []

    # Process Comma samples
    print("\n" + "-" * 70)
    print("COMMA GETS A CURE PASSAGE")
    print("-" * 70)

    for sample in comma_samples:
        dialect_id = sample["dialect_id"]
        transcript_path = transcripts_dir / f"{dialect_id}.json"
        audio_path = data_dir / f"{dialect_id}.mp3"

        if not transcript_path.exists():
            print(f"{dialect_id}: transcript not found, skipping")
            continue

        if not audio_path.exists():
            print(f"{dialect_id}: audio not found, skipping")
            continue

        # Find passage boundaries
        start_sec = find_passage_start(transcript_path, "comma")
        end_sec = find_passage_end(transcript_path, "comma")

        if start_sec is None:
            print(f"{dialect_id}: could not find passage start, skipping")
            continue

        # Check if 10 seconds fits within passage
        segment_end_sec = start_sec + (SEGMENT_DURATION_MS / 1000)

        if end_sec and segment_end_sec > end_sec:
            print(f"{dialect_id}: WARNING - 10s segment would exceed passage end ({end_sec:.1f}s)")
            # Still extract, but note the issue

        print(f"{dialect_id}: passage starts at {start_sec:.2f}s, extracting {start_sec:.2f}s - {segment_end_sec:.2f}s")

        # Extract audio
        output_path = output_dir / f"{dialect_id}_passage.wav"
        start_ms = int(start_sec * 1000)

        if PYDUB_AVAILABLE:
            success = extract_audio_segment(audio_path, output_path, start_ms, SEGMENT_DURATION_MS)
            if success:
                print(f"  -> Saved: {output_path.name}")

        results.append({
            "dialect_id": dialect_id,
            "passage_type": "comma",
            "passage_start_sec": start_sec,
            "passage_end_sec": end_sec,
            "extracted_start_sec": start_sec,
            "extracted_end_sec": segment_end_sec,
            "duration_sec": SEGMENT_DURATION_MS / 1000,
            "audio_path": str(output_path),
            "gender": sample.get("gender", "N/A"),
            "ethnicity": sample.get("ethnicity", "N/A"),
            "age": sample.get("age", "N/A"),
            "expected_emotion": "neutral"
        })

    # Process Rainbow samples
    print("\n" + "-" * 70)
    print("RAINBOW PASSAGE")
    print("-" * 70)

    for sample in rainbow_samples:
        dialect_id = sample["dialect_id"]
        transcript_path = transcripts_dir / f"{dialect_id}.json"
        audio_path = data_dir / f"{dialect_id}.mp3"

        if not transcript_path.exists():
            print(f"{dialect_id}: transcript not found, skipping")
            continue

        if not audio_path.exists():
            print(f"{dialect_id}: audio not found, skipping")
            continue

        # Find passage boundaries
        start_sec = find_passage_start(transcript_path, "rainbow")
        end_sec = find_passage_end(transcript_path, "rainbow")

        if start_sec is None:
            print(f"{dialect_id}: could not find passage start, skipping")
            continue

        segment_end_sec = start_sec + (SEGMENT_DURATION_MS / 1000)

        if end_sec and segment_end_sec > end_sec:
            print(f"{dialect_id}: WARNING - 10s segment would exceed passage end ({end_sec:.1f}s)")

        print(f"{dialect_id}: passage starts at {start_sec:.2f}s, extracting {start_sec:.2f}s - {segment_end_sec:.2f}s")

        output_path = output_dir / f"{dialect_id}_passage.wav"
        start_ms = int(start_sec * 1000)

        if PYDUB_AVAILABLE:
            success = extract_audio_segment(audio_path, output_path, start_ms, SEGMENT_DURATION_MS)
            if success:
                print(f"  -> Saved: {output_path.name}")

        results.append({
            "dialect_id": dialect_id,
            "passage_type": "rainbow",
            "passage_start_sec": start_sec,
            "passage_end_sec": end_sec,
            "extracted_start_sec": start_sec,
            "extracted_end_sec": segment_end_sec,
            "duration_sec": SEGMENT_DURATION_MS / 1000,
            "audio_path": str(output_path),
            "gender": sample.get("gender", "N/A"),
            "ethnicity": sample.get("ethnicity", "N/A"),
            "age": sample.get("age", "N/A"),
            "expected_emotion": "neutral"
        })

    # Save metadata
    metadata_path = output_dir / "passage_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nTotal samples processed: {len(results)}")
    print(f"Metadata saved to: {metadata_path}")

    # Show any samples that might have issues
    issues = [r for r in results if r.get("passage_end_sec") and r["extracted_end_sec"] > r["passage_end_sec"]]
    if issues:
        print(f"\nWARNING: {len(issues)} samples may extend beyond passage end")
        for r in issues:
            print(f"  - {r['dialect_id']}: ends at {r['extracted_end_sec']:.1f}s but passage ends at {r['passage_end_sec']:.1f}s")

    return 0


if __name__ == "__main__":
    exit(main())
