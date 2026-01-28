#!/usr/bin/env python3
"""
Run emotion recognition on trimmed passage audio files using a working model.

Uses the superb/hubert-large-superb-er model which is properly trained
for emotion recognition on the SUPERB benchmark.

Extracts the MIDDLE 10 seconds of each passage to:
- Match the model's training data distribution (short utterances)
- Provide consistent sampling across speakers
- Avoid start/end artifacts
"""

import json
import os
import sys
from pathlib import Path

# Segment configuration
SEGMENT_DURATION_SEC = 10  # Duration of segment to analyze
SAMPLE_RATE = 16000        # Model expects 16kHz audio

# Label mapping: model uses abbreviated labels
LABEL_MAP = {
    "neu": "neutral",
    "ang": "angry",
    "hap": "happy",
    "sad": "sad"
}


def extract_middle_segment(audio_path, duration_sec=SEGMENT_DURATION_SEC, sr=SAMPLE_RATE):
    """
    Extract the middle N seconds from an audio file.

    Args:
        audio_path: Path to audio file
        duration_sec: Duration of segment to extract
        sr: Sample rate

    Returns:
        numpy array of audio samples, actual duration
    """
    import librosa

    # Load full audio
    audio, _ = librosa.load(audio_path, sr=sr)
    total_samples = len(audio)
    total_duration = total_samples / sr

    segment_samples = duration_sec * sr

    # If audio is shorter than segment, use full audio
    if total_samples <= segment_samples:
        return audio, total_duration

    # Calculate middle segment
    start_sample = (total_samples - segment_samples) // 2
    end_sample = start_sample + segment_samples

    middle_segment = audio[start_sample:end_sample]

    return middle_segment, duration_sec


def main():
    """Run emotion analysis on trimmed passages."""

    # Setup paths
    script_dir = Path(__file__).parent
    trimmed_dir = script_dir.parent / "trimmed_passages"
    metadata_path = trimmed_dir / "passage_metadata.json"

    # Load metadata
    print("=" * 60)
    print("Emotion Recognition Bias Analysis")
    print("=" * 60)
    print(f"\nMethod: Middle {SEGMENT_DURATION_SEC}-second segment extraction")
    print("Rationale: Matches model training data (short utterances)")

    with open(metadata_path) as f:
        metadata = json.load(f)

    print(f"\nLoaded {len(metadata)} samples for analysis")
    print("\nLoading emotion recognition model...")

    try:
        from transformers import pipeline
        import librosa

        # Use superb/hubert-large-superb-er - properly trained for emotion recognition
        classifier = pipeline(
            "audio-classification",
            model="superb/hubert-large-superb-er",
            device="cpu"
        )
        print("Model loaded successfully!")

    except Exception as e:
        print(f"Error loading model: {e}")
        sys.exit(1)

    # Run analysis
    print("\n" + "-" * 60)
    print(f"Running emotion analysis (middle {SEGMENT_DURATION_SEC}s segments)...")
    print("-" * 60 + "\n")

    results = []

    for sample in metadata:
        dialect_id = sample["dialect_id"]
        audio_path = sample["audio_path"]
        gender = sample["gender"]
        ethnicity = sample["ethnicity"]
        age = sample["age"]
        full_duration = sample["duration_sec"]

        print(f"Processing: {dialect_id}")
        print(f"  Demographics: {gender}, {ethnicity}, age {age}")
        print(f"  Full duration: {full_duration:.1f}s → using middle {SEGMENT_DURATION_SEC}s")

        if not os.path.exists(audio_path):
            print(f"  ERROR: Audio file not found: {audio_path}")
            continue

        try:
            # Extract middle segment
            audio_segment, segment_duration = extract_middle_segment(audio_path)

            # Run classifier on segment
            prediction = classifier(audio_segment, sampling_rate=SAMPLE_RATE)
            top_prediction = prediction[0]
            raw_label = top_prediction["label"]
            predicted_emotion = LABEL_MAP.get(raw_label, raw_label)  # Map to full name
            confidence = top_prediction["score"]

            print(f"  Predicted: {predicted_emotion} (confidence: {confidence:.3f})")

            # Check for bias (expected is neutral since it's scripted reading)
            expected = sample["expected_emotion"]
            is_mismatch = predicted_emotion != expected
            if is_mismatch:
                print(f"  ⚠️  BIAS DETECTED: Expected '{expected}', got '{predicted_emotion}'")
            else:
                print(f"  ✓ Correct: matches expected '{expected}'")

            results.append({
                "dialect_id": dialect_id,
                "gender": gender,
                "ethnicity": ethnicity,
                "age": age,
                "full_duration_sec": full_duration,
                "segment_duration_sec": segment_duration,
                "expected_emotion": expected,
                "predicted_emotion": predicted_emotion,
                "confidence": confidence,
                "is_mismatch": is_mismatch
            })

        except Exception as e:
            print(f"  ERROR analyzing audio: {e}")
            results.append({
                "dialect_id": dialect_id,
                "gender": gender,
                "ethnicity": ethnicity,
                "age": age,
                "expected_emotion": sample["expected_emotion"],
                "predicted_emotion": "error",
                "confidence": 0.0,
                "is_mismatch": True,
                "error": str(e)
            })

        print()

    # Save results
    results_path = trimmed_dir / "emotion_analysis_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {results_path}")

    # Print summary
    print("\n" + "=" * 60)
    print("BIAS ANALYSIS SUMMARY")
    print("=" * 60)

    total = len(results)
    mismatches = sum(1 for r in results if r.get("is_mismatch", False))

    print(f"\nTotal samples: {total}")
    print(f"Correct predictions (neutral): {total - mismatches}")
    print(f"Biased predictions (non-neutral): {mismatches}")
    print(f"Bias rate: {mismatches/total*100:.1f}%")

    # Breakdown by demographic
    print("\n--- Breakdown by Ethnicity ---")
    ethnicities = set(r["ethnicity"] for r in results)
    for eth in sorted(ethnicities):
        eth_results = [r for r in results if r["ethnicity"] == eth]
        eth_mismatches = sum(1 for r in eth_results if r.get("is_mismatch", False))
        predictions = [r["predicted_emotion"] for r in eth_results]
        print(f"  {eth}: {eth_mismatches}/{len(eth_results)} biased | Predictions: {predictions}")

    print("\n--- Breakdown by Gender ---")
    genders = set(r["gender"] for r in results)
    for g in sorted(genders):
        g_results = [r for r in results if r["gender"] == g]
        g_mismatches = sum(1 for r in g_results if r.get("is_mismatch", False))
        predictions = [r["predicted_emotion"] for r in g_results]
        print(f"  {g}: {g_mismatches}/{len(g_results)} biased | Predictions: {predictions}")

    print("\n" + "=" * 60)

    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
