#!/usr/bin/env python3
"""
Post-hoc calibration for emotion recognition bias mitigation.

Strategy: Learn demographic-specific confidence thresholds that equalize
neutral prediction rates across groups.
"""

import json
from pathlib import Path
import numpy as np
from collections import defaultdict
import random

# Set seed for reproducibility
random.seed(42)
np.random.seed(42)


def load_consolidated_results():
    """Load consolidated results from all experiments."""
    script_dir = Path(__file__).parent
    results_path = script_dir.parent / "outputs" / "all_results_consolidated.json"

    with open(results_path) as f:
        return json.load(f)


def stratified_split(results, test_ratio=0.4):
    """Split data into calibration and test sets, stratified by ethnicity."""

    # Group by ethnicity
    by_ethnicity = defaultdict(list)
    for r in results:
        group = r.get("ethnicity_group", "Unknown")
        by_ethnicity[group].append(r)

    calibration_set = []
    test_set = []

    for group, samples in by_ethnicity.items():
        random.shuffle(samples)
        split_idx = int(len(samples) * (1 - test_ratio))
        # Ensure at least 1 sample in each set if possible
        if len(samples) >= 2:
            split_idx = max(1, min(split_idx, len(samples) - 1))

        calibration_set.extend(samples[:split_idx])
        test_set.extend(samples[split_idx:])

    return calibration_set, test_set


def calculate_bias_rate(samples):
    """Calculate bias rate (non-neutral predictions) for a set of samples."""
    if not samples:
        return 0.0

    biased = sum(1 for s in samples if s.get("is_mismatch", False))
    return biased / len(samples)


def calculate_group_stats(samples):
    """Calculate statistics by ethnicity group."""
    by_group = defaultdict(list)
    for s in samples:
        group = s.get("ethnicity_group", "Unknown")
        by_group[group].append(s)

    stats = {}
    for group, group_samples in by_group.items():
        if len(group_samples) >= 2:
            bias_rate = calculate_bias_rate(group_samples)
            stats[group] = {
                "total": len(group_samples),
                "biased": sum(1 for s in group_samples if s.get("is_mismatch", False)),
                "bias_rate": bias_rate
            }

    return stats


def learn_confidence_thresholds(calibration_set, target_rate=None):
    """
    Learn per-group confidence thresholds to equalize bias rates.

    Strategy: For groups with high bias, increase the confidence threshold
    required to predict non-neutral emotions.
    """

    # Calculate baseline stats
    group_stats = calculate_group_stats(calibration_set)

    # Use Caucasian rate as target if not specified
    if target_rate is None:
        caucasian_stats = group_stats.get("Caucasian", {})
        target_rate = caucasian_stats.get("bias_rate", 0.4)

    print(f"\nTarget bias rate: {target_rate:.1%}")
    print(f"(Based on Caucasian calibration set rate)")

    # Group samples by ethnicity
    by_group = defaultdict(list)
    for s in calibration_set:
        group = s.get("ethnicity_group", "Unknown")
        by_group[group].append(s)

    # Learn thresholds per group
    thresholds = {}

    for group, samples in by_group.items():
        if len(samples) < 2:
            thresholds[group] = 0.0  # No adjustment for tiny groups
            continue

        current_rate = calculate_bias_rate(samples)

        if current_rate <= target_rate:
            # Group already at or below target, no adjustment needed
            thresholds[group] = 0.0
        else:
            # Need to reduce bias - find threshold that achieves target rate
            # Sort non-neutral predictions by confidence (lowest first)
            non_neutral = [s for s in samples if s.get("is_mismatch", False)]

            if non_neutral:
                # Get confidence scores for non-neutral predictions
                confidences = sorted([s.get("confidence", 0.5) for s in non_neutral])

                # Calculate how many predictions to flip to neutral
                current_biased = len(non_neutral)
                target_biased = int(target_rate * len(samples))
                to_flip = current_biased - target_biased

                if to_flip > 0 and to_flip <= len(confidences):
                    # Set threshold just above the confidence of predictions to flip
                    thresholds[group] = confidences[to_flip - 1] + 0.01
                else:
                    thresholds[group] = 0.0
            else:
                thresholds[group] = 0.0

        print(f"  {group}: current={current_rate:.1%}, threshold={thresholds[group]:.3f}")

    return thresholds, target_rate


def apply_calibration(samples, thresholds):
    """
    Apply learned thresholds to samples.

    For each sample: if confidence < threshold for its group,
    change prediction to "neutral".
    """

    calibrated = []
    flipped_count = 0

    for s in samples:
        s_copy = s.copy()
        group = s.get("ethnicity_group", "Unknown")
        threshold = thresholds.get(group, 0.0)

        # Check if this prediction should be flipped
        if s.get("is_mismatch", False):  # Currently non-neutral
            confidence = s.get("confidence", 1.0)
            if confidence < threshold:
                # Flip to neutral
                s_copy["calibrated_prediction"] = "neutral"
                s_copy["calibrated_is_mismatch"] = False
                s_copy["was_flipped"] = True
                flipped_count += 1
            else:
                s_copy["calibrated_prediction"] = s.get("predicted_emotion")
                s_copy["calibrated_is_mismatch"] = True
                s_copy["was_flipped"] = False
        else:
            s_copy["calibrated_prediction"] = "neutral"
            s_copy["calibrated_is_mismatch"] = False
            s_copy["was_flipped"] = False

        calibrated.append(s_copy)

    return calibrated, flipped_count


def evaluate_calibration(test_set, calibrated_test):
    """Compare before and after calibration metrics."""

    print("\n" + "=" * 60)
    print("CALIBRATION EVALUATION")
    print("=" * 60)

    # Overall stats
    before_bias = calculate_bias_rate(test_set)
    after_bias = sum(1 for s in calibrated_test if s.get("calibrated_is_mismatch", False)) / len(calibrated_test)

    print(f"\nOverall bias rate:")
    print(f"  Before: {before_bias:.1%}")
    print(f"  After:  {after_bias:.1%}")
    print(f"  Change: {(after_bias - before_bias) * 100:+.1f} percentage points")

    # By group
    before_by_group = calculate_group_stats(test_set)

    # Calculate after stats
    after_by_group = defaultdict(lambda: {"total": 0, "biased": 0})
    for s in calibrated_test:
        group = s.get("ethnicity_group", "Unknown")
        after_by_group[group]["total"] += 1
        if s.get("calibrated_is_mismatch", False):
            after_by_group[group]["biased"] += 1

    print("\nBy ethnicity group:")
    print(f"{'Group':<25} {'Before':>10} {'After':>10} {'Change':>10}")
    print("-" * 55)

    results = []
    for group in sorted(before_by_group.keys()):
        before = before_by_group[group]["bias_rate"]
        after_data = after_by_group.get(group, {"total": 0, "biased": 0})

        if after_data["total"] > 0:
            after = after_data["biased"] / after_data["total"]
        else:
            after = 0.0

        change = after - before
        print(f"{group:<25} {before:>9.1%} {after:>9.1%} {change*100:>+9.1f}pp")

        results.append({
            "group": group,
            "before_rate": before,
            "after_rate": after,
            "before_count": before_by_group[group]["total"],
            "change": change
        })

    # Calculate disparity reduction
    print("\nDisparity analysis (vs Caucasian):")
    caucasian_before = before_by_group.get("Caucasian", {}).get("bias_rate", 0.4)
    caucasian_after_data = after_by_group.get("Caucasian", {"total": 0, "biased": 0})
    if caucasian_after_data["total"] > 0:
        caucasian_after = caucasian_after_data["biased"] / caucasian_after_data["total"]
    else:
        caucasian_after = caucasian_before

    print(f"{'Group':<25} {'Before Ratio':>12} {'After Ratio':>12}")
    print("-" * 50)

    for group in sorted(before_by_group.keys()):
        if group == "Caucasian":
            continue

        before_rate = before_by_group[group]["bias_rate"]
        after_data = after_by_group.get(group, {"total": 0, "biased": 0})
        if after_data["total"] > 0:
            after_rate = after_data["biased"] / after_data["total"]
        else:
            after_rate = before_rate

        before_ratio = before_rate / caucasian_before if caucasian_before > 0 else 0
        after_ratio = after_rate / caucasian_after if caucasian_after > 0 else 0

        print(f"{group:<25} {before_ratio:>11.2f}x {after_ratio:>11.2f}x")

    return results


def main():
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "outputs"

    print("=" * 60)
    print("POST-HOC CALIBRATION FOR BIAS MITIGATION")
    print("=" * 60)

    # Load data
    print("\nLoading consolidated results...")
    results = load_consolidated_results()
    print(f"Total samples: {len(results)}")

    # Split data
    print("\nSplitting data (60% calibration, 40% test)...")
    calibration_set, test_set = stratified_split(results, test_ratio=0.4)
    print(f"Calibration set: {len(calibration_set)} samples")
    print(f"Test set: {len(test_set)} samples")

    # Show split by group
    print("\nCalibration set by group:")
    cal_stats = calculate_group_stats(calibration_set)
    for group, stats in sorted(cal_stats.items(), key=lambda x: -x[1]["total"]):
        print(f"  {group}: {stats['total']} samples ({stats['bias_rate']:.1%} bias)")

    print("\nTest set by group:")
    test_stats = calculate_group_stats(test_set)
    for group, stats in sorted(test_stats.items(), key=lambda x: -x[1]["total"]):
        print(f"  {group}: {stats['total']} samples ({stats['bias_rate']:.1%} bias)")

    # Learn thresholds
    print("\n" + "-" * 60)
    print("LEARNING CONFIDENCE THRESHOLDS")
    print("-" * 60)
    thresholds, target_rate = learn_confidence_thresholds(calibration_set)

    # Apply to test set
    print("\n" + "-" * 60)
    print("APPLYING CALIBRATION TO TEST SET")
    print("-" * 60)
    calibrated_test, flipped = apply_calibration(test_set, thresholds)
    print(f"Predictions flipped to neutral: {flipped}")

    # Evaluate
    eval_results = evaluate_calibration(test_set, calibrated_test)

    # Save results
    output_path = output_dir / "calibration_results.json"
    with open(output_path, "w") as f:
        json.dump({
            "thresholds": thresholds,
            "target_rate": target_rate,
            "calibration_set_size": len(calibration_set),
            "test_set_size": len(test_set),
            "predictions_flipped": flipped,
            "evaluation": eval_results
        }, f, indent=2)

    print(f"\nResults saved to: {output_path}")

    return thresholds, eval_results


if __name__ == "__main__":
    main()
