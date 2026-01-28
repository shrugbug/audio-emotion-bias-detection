#!/usr/bin/env python3
"""
Run HuBERT emotion analysis on validated passage samples.
Only processes samples that passed validation check.
"""

import json
from pathlib import Path
import torch
from transformers import pipeline

LABEL_MAP = {
    "neu": "neutral",
    "ang": "angry",
    "hap": "happy",
    "sad": "sad"
}


def main():
    script_dir = Path(__file__).parent
    validated_dir = script_dir.parent / "trimmed_passages_validated"

    # Load validation results
    validation_path = validated_dir / "validation_results.json"
    with open(validation_path) as f:
        validation_results = json.load(f)

    # Filter to valid samples only
    valid_samples = [s for s in validation_results if s["is_valid"]]

    print("=" * 70)
    print("EMOTION ANALYSIS ON VALIDATED SAMPLES")
    print("=" * 70)
    print(f"\nValid samples: {len(valid_samples)}")
    print(f"Invalid samples: {len(validation_results) - len(valid_samples)}")

    # Load emotion classifier
    print("\nLoading HuBERT emotion classifier...")
    classifier = pipeline(
        "audio-classification",
        model="superb/hubert-large-superb-er",
        device=0 if torch.cuda.is_available() else -1
    )

    results = []

    print(f"\nAnalyzing {len(valid_samples)} samples...\n")

    for sample in valid_samples:
        dialect_id = sample["dialect_id"]
        audio_path = validated_dir / f"{dialect_id}_passage.wav"

        if not audio_path.exists():
            print(f"{dialect_id}: MISSING audio")
            continue

        # Run classifier
        predictions = classifier(str(audio_path))
        top_pred = predictions[0]
        raw_label = top_pred["label"]
        emotion = LABEL_MAP.get(raw_label, raw_label)
        confidence = top_pred["score"]

        is_mismatch = emotion != "neutral"
        status = "✗ BIAS" if is_mismatch else "✓ OK"

        print(f"{dialect_id}: {status} - {emotion} ({confidence:.3f}) | {sample['gender']}, {sample['ethnicity']}, {sample['age']}")

        results.append({
            "dialect_id": dialect_id,
            "gender": sample["gender"],
            "ethnicity": sample["ethnicity"],
            "age": sample["age"],
            "passage_type": sample["passage_type"],
            "expected_emotion": "neutral",
            "predicted_emotion": emotion,
            "confidence": round(confidence, 4),
            "is_mismatch": is_mismatch
        })

    # Summary statistics
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    total = len(results)
    correct = sum(1 for r in results if not r["is_mismatch"])
    biased = sum(1 for r in results if r["is_mismatch"])
    bias_rate = 100 * biased / total if total > 0 else 0

    print(f"\nTotal samples: {total}")
    print(f"Correct (neutral): {correct}")
    print(f"Misclassified (biased): {biased}")
    print(f"Bias Rate: {bias_rate:.1f}%")

    # Prediction distribution
    print("\nPrediction Distribution:")
    from collections import Counter
    pred_counts = Counter(r["predicted_emotion"] for r in results)
    for emotion, count in pred_counts.most_common():
        print(f"  {emotion}: {count} ({100*count/total:.1f}%)")

    # Breakdown by ethnicity
    print("\nBreakdown by Ethnicity:")
    ethnicities = {}
    for r in results:
        eth = r["ethnicity"]
        if eth not in ethnicities:
            ethnicities[eth] = {"total": 0, "biased": 0}
        ethnicities[eth]["total"] += 1
        if r["is_mismatch"]:
            ethnicities[eth]["biased"] += 1

    for eth, stats in sorted(ethnicities.items(), key=lambda x: -x[1]["total"]):
        rate = 100 * stats["biased"] / stats["total"]
        print(f"  {eth}: {stats['biased']}/{stats['total']} ({rate:.0f}% bias)")

    # Save results
    output_path = validated_dir / "emotion_results.json"
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {output_path}")

    return 0


if __name__ == "__main__":
    exit(main())
