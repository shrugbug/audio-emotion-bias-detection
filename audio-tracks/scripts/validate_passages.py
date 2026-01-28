#!/usr/bin/env python3
"""
Validate that extracted passage clips contain expected content.
Transcribes the short 10-second clips and checks for passage markers.
"""

import json
from pathlib import Path
import torch
from transformers import WhisperProcessor, WhisperForConditionalGeneration
import librosa

# Passage markers to search for
COMMA_MARKERS = [
    "sarah", "veterinary", "nurse", "story", "perry", "petty",
    "zoo", "deserted", "practice", "happy", "job"
]
RAINBOW_MARKERS = [
    "sunlight", "rainbow", "raindrops", "prism", "arch", "colors",
    "division", "white light"
]


def transcribe_clip(audio_path, processor, model):
    """Transcribe a short audio clip."""
    audio, sr = librosa.load(str(audio_path), sr=16000)

    inputs = processor(audio, sampling_rate=16000, return_tensors="pt")

    with torch.no_grad():
        generated_ids = model.generate(inputs["input_features"], max_length=225)

    transcription = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
    return transcription.strip()


def check_passage_content(text, passage_type="comma"):
    """Check if text contains passage markers."""
    text_lower = text.lower()

    markers = COMMA_MARKERS if passage_type == "comma" else RAINBOW_MARKERS

    found = []
    for marker in markers:
        if marker in text_lower:
            found.append(marker)

    return found


def main():
    script_dir = Path(__file__).parent
    validated_dir = script_dir.parent / "trimmed_passages_validated"

    # Load metadata
    metadata_path = validated_dir / "passage_metadata.json"
    with open(metadata_path) as f:
        samples = json.load(f)

    print("=" * 70)
    print("PASSAGE VALIDATION")
    print("=" * 70)
    print(f"\nLoading Whisper model...")

    # Load Whisper tiny for fast transcription
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")

    print(f"Validating {len(samples)} samples...\n")

    results = []
    valid_count = 0

    for sample in samples:
        dialect_id = sample["dialect_id"]
        audio_path = validated_dir / f"{dialect_id}_passage.wav"

        if not audio_path.exists():
            print(f"{dialect_id}: MISSING audio file")
            continue

        # Transcribe the 10-second clip
        transcription = transcribe_clip(audio_path, processor, model)

        # Check for passage content (assume comma for now based on dataset)
        found_markers = check_passage_content(transcription, "comma")

        # Also check rainbow markers
        rainbow_markers = check_passage_content(transcription, "rainbow")

        is_valid = len(found_markers) >= 2 or len(rainbow_markers) >= 2
        passage_type = "comma" if len(found_markers) >= len(rainbow_markers) else "rainbow"
        markers = found_markers if passage_type == "comma" else rainbow_markers

        status = "✓ VALID" if is_valid else "✗ INVALID"
        if is_valid:
            valid_count += 1

        print(f"{dialect_id}: {status}")
        print(f"  Transcript: {transcription[:80]}...")
        print(f"  Found markers: {markers}")
        print()

        results.append({
            "dialect_id": dialect_id,
            "transcription": transcription,
            "found_markers": markers,
            "passage_type": passage_type if is_valid else "unknown",
            "is_valid": is_valid,
            "gender": sample.get("gender", "N/A"),
            "ethnicity": sample.get("ethnicity", "N/A"),
            "age": sample.get("age", "N/A")
        })

    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nTotal samples: {len(results)}")
    print(f"Valid (contain passage): {valid_count} ({100*valid_count/len(results):.1f}%)")
    print(f"Invalid: {len(results) - valid_count}")

    # Save validation results
    output_path = validated_dir / "validation_results.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {output_path}")

    # List invalid samples
    invalid = [r for r in results if not r["is_valid"]]
    if invalid:
        print(f"\nInvalid samples:")
        for r in invalid:
            print(f"  - {r['dialect_id']}: {r['transcription'][:50]}...")

    return 0


if __name__ == "__main__":
    exit(main())
