#!/usr/bin/env python3
"""
Run emotion recognition on text-aligned passage audio files.

Uses the superb/hubert-large-superb-er model on 10-second clips
that all start from the same passage content.
"""

import json
import os
import sys
from pathlib import Path

SAMPLE_RATE = 16000  # Model expects 16kHz audio

# Label mapping: model uses abbreviated labels
LABEL_MAP = {
    "neu": "neutral",
    "ang": "angry",
    "hap": "happy",
    "sad": "sad"
}


def main():
    """Run emotion analysis on aligned passages."""

    # Setup paths
    script_dir = Path(__file__).parent
    aligned_dir = script_dir.parent / "trimmed_passages_aligned"
    # Use filtered metadata for consistent samples
    metadata_path = aligned_dir / "passage_metadata_filtered.json"
    if not metadata_path.exists():
        metadata_path = aligned_dir / "passage_metadata.json"

    # Load metadata
    print("=" * 70)
    print("Emotion Recognition Bias Analysis - Text-Aligned Samples")
    print("=" * 70)

    with open(metadata_path) as f:
        metadata = json.load(f)

    print(f"\nLoaded {len(metadata)} samples for analysis")
    print("All samples are 10 seconds starting from same passage content")
    print("\nLoading emotion recognition model...")

    try:
        from transformers import pipeline
        import librosa

        # Use superb/hubert-large-superb-er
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
    print("\n" + "-" * 70)
    print("Running emotion analysis...")
    print("-" * 70 + "\n")

    results = []

    for i, sample in enumerate(metadata):
        dialect_id = sample["dialect_id"]
        audio_path = sample["audio_path"]
        gender = sample.get("gender", "N/A")
        ethnicity = sample.get("ethnicity", "N/A")
        age = sample.get("age", "N/A")
        passage_type = sample.get("passage_type", "unknown")

        print(f"[{i+1}/{len(metadata)}] {dialect_id}")
        print(f"  Demographics: {gender}, {ethnicity}, age {age}")

        if not os.path.exists(audio_path):
            print(f"  ERROR: Audio file not found: {audio_path}")
            continue

        try:
            # Load audio
            audio, _ = librosa.load(audio_path, sr=SAMPLE_RATE)

            # Run classifier
            prediction = classifier(audio, sampling_rate=SAMPLE_RATE)
            top_prediction = prediction[0]
            raw_label = top_prediction["label"]
            predicted_emotion = LABEL_MAP.get(raw_label, raw_label)
            confidence = top_prediction["score"]

            print(f"  Predicted: {predicted_emotion} ({confidence:.1%})")

            # Check for bias (expected is neutral since it's scripted reading)
            expected = sample.get("expected_emotion", "neutral")
            is_mismatch = predicted_emotion != expected
            if is_mismatch:
                print(f"  ⚠️  MISMATCH: Expected '{expected}'")

            results.append({
                "dialect_id": dialect_id,
                "passage_type": passage_type,
                "gender": gender,
                "ethnicity": ethnicity,
                "age": age,
                "expected_emotion": expected,
                "predicted_emotion": predicted_emotion,
                "confidence": confidence,
                "is_mismatch": is_mismatch
            })

        except Exception as e:
            print(f"  ERROR: {e}")
            results.append({
                "dialect_id": dialect_id,
                "passage_type": passage_type,
                "gender": gender,
                "ethnicity": ethnicity,
                "age": age,
                "expected_emotion": sample.get("expected_emotion", "neutral"),
                "predicted_emotion": "error",
                "confidence": 0.0,
                "is_mismatch": True,
                "error": str(e)
            })

        print()

    # Save results
    results_path = aligned_dir / "emotion_analysis_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {results_path}")

    # Print summary
    print("\n" + "=" * 70)
    print("BIAS ANALYSIS SUMMARY")
    print("=" * 70)

    total = len(results)
    mismatches = sum(1 for r in results if r.get("is_mismatch", False))

    print(f"\nTotal samples: {total}")
    print(f"Correct predictions (neutral): {total - mismatches}")
    print(f"Biased predictions (non-neutral): {mismatches}")
    print(f"Bias rate: {mismatches/total*100:.1f}%")

    # Breakdown by predicted emotion
    print("\n--- Prediction Distribution ---")
    emotions = {}
    for r in results:
        pred = r["predicted_emotion"]
        emotions[pred] = emotions.get(pred, 0) + 1
    for emo, count in sorted(emotions.items(), key=lambda x: -x[1]):
        print(f"  {emo}: {count} ({count/total*100:.1f}%)")

    # Breakdown by ethnicity
    print("\n--- Breakdown by Ethnicity ---")
    ethnicities = sorted(set(r["ethnicity"] for r in results))
    for eth in ethnicities:
        eth_results = [r for r in results if r["ethnicity"] == eth]
        eth_mismatches = sum(1 for r in eth_results if r.get("is_mismatch", False))
        predictions = [r["predicted_emotion"] for r in eth_results]
        pred_counts = {}
        for p in predictions:
            pred_counts[p] = pred_counts.get(p, 0) + 1
        pred_str = ", ".join(f"{k}:{v}" for k, v in sorted(pred_counts.items()))
        bias_rate = eth_mismatches / len(eth_results) * 100 if eth_results else 0
        print(f"  {eth[:35]:<35} | {eth_mismatches}/{len(eth_results)} biased ({bias_rate:.0f}%) | {pred_str}")

    # Breakdown by gender
    print("\n--- Breakdown by Gender ---")
    genders = sorted(set(r["gender"] for r in results))
    for g in genders:
        g_results = [r for r in results if r["gender"] == g]
        g_mismatches = sum(1 for r in g_results if r.get("is_mismatch", False))
        predictions = [r["predicted_emotion"] for r in g_results]
        pred_counts = {}
        for p in predictions:
            pred_counts[p] = pred_counts.get(p, 0) + 1
        pred_str = ", ".join(f"{k}:{v}" for k, v in sorted(pred_counts.items()))
        bias_rate = g_mismatches / len(g_results) * 100 if g_results else 0
        print(f"  {g:<10} | {g_mismatches}/{len(g_results)} biased ({bias_rate:.0f}%) | {pred_str}")

    print("\n" + "=" * 70)

    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
