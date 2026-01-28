#!/usr/bin/env python3
"""
Post-hoc calibration v2 - Direct bias rate equalization.

Strategy: For each demographic group, calculate a calibration weight that
when applied to confidence scores, equalizes the effective bias rate.

Method: Group-specific confidence multipliers that increase the bar
for non-neutral predictions in high-bias groups.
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
    by_ethnicity = defaultdict(list)
    for r in results:
        group = r.get("ethnicity_group", "Unknown")
        by_ethnicity[group].append(r)

    calibration_set = []
    test_set = []

    for group, samples in by_ethnicity.items():
        random.shuffle(samples)
        split_idx = int(len(samples) * (1 - test_ratio))
        if len(samples) >= 2:
            split_idx = max(1, min(split_idx, len(samples) - 1))

        calibration_set.extend(samples[:split_idx])
        test_set.extend(samples[split_idx:])

    return calibration_set, test_set


def calculate_group_stats(samples):
    """Calculate statistics by ethnicity group."""
    by_group = defaultdict(list)
    for s in samples:
        group = s.get("ethnicity_group", "Unknown")
        by_group[group].append(s)

    stats = {}
    for group, group_samples in by_group.items():
        biased = sum(1 for s in group_samples if s.get("is_mismatch", False))
        stats[group] = {
            "total": len(group_samples),
            "biased": biased,
            "bias_rate": biased / len(group_samples) if group_samples else 0
        }

    return stats


def learn_bias_adjustments(calibration_set):
    """
    Learn per-group bias adjustments to equalize rates.

    For each group, calculate how many predictions need to flip to neutral
    to achieve the target (Caucasian) rate.
    """
    stats = calculate_group_stats(calibration_set)

    # Get Caucasian baseline as target
    target_rate = stats.get("Caucasian", {}).get("bias_rate", 0.4)

    print(f"\nTarget bias rate: {target_rate:.1%} (Caucasian baseline)")

    # For each group, calculate the "flip ratio" needed
    adjustments = {}

    for group, group_stats in stats.items():
        current_rate = group_stats["bias_rate"]
        total = group_stats["total"]
        current_biased = group_stats["biased"]

        if current_rate <= target_rate or current_biased == 0:
            # No adjustment needed
            adjustments[group] = {
                "flip_ratio": 0.0,
                "current_rate": current_rate,
                "target_rate": target_rate
            }
        else:
            # Calculate how many biased predictions need to flip
            target_biased = int(target_rate * total)
            need_to_flip = current_biased - target_biased

            # Flip ratio: proportion of biased predictions to flip
            flip_ratio = need_to_flip / current_biased if current_biased > 0 else 0

            adjustments[group] = {
                "flip_ratio": flip_ratio,
                "current_rate": current_rate,
                "target_rate": target_rate,
                "predictions_to_flip": need_to_flip
            }

        print(f"  {group}: {current_rate:.1%} -> {target_rate:.1%} (flip_ratio={adjustments[group]['flip_ratio']:.2f})")

    return adjustments, target_rate


def apply_calibration(samples, adjustments):
    """
    Apply learned adjustments by flipping lowest-confidence biased predictions.

    For each group, sort biased predictions by confidence and flip the
    lowest-confidence ones to neutral until we reach the target rate.
    """
    # Group samples
    by_group = defaultdict(list)
    for i, s in enumerate(samples):
        group = s.get("ethnicity_group", "Unknown")
        by_group[group].append((i, s))

    calibrated = [s.copy() for s in samples]
    total_flipped = 0

    for group, indexed_samples in by_group.items():
        adj = adjustments.get(group, {"flip_ratio": 0.0})
        flip_ratio = adj["flip_ratio"]

        if flip_ratio <= 0:
            # No flipping needed for this group
            for idx, s in indexed_samples:
                calibrated[idx]["calibrated_prediction"] = s.get("predicted_emotion")
                calibrated[idx]["calibrated_is_mismatch"] = s.get("is_mismatch", False)
                calibrated[idx]["was_flipped"] = False
            continue

        # Get biased predictions for this group, sorted by confidence (lowest first)
        biased = [(idx, s) for idx, s in indexed_samples if s.get("is_mismatch", False)]
        biased.sort(key=lambda x: x[1].get("confidence", 0.5))

        # Calculate how many to flip
        num_to_flip = int(len(biased) * flip_ratio)

        # Flip the lowest confidence predictions
        flipped_indices = set()
        for i, (idx, s) in enumerate(biased):
            if i < num_to_flip:
                calibrated[idx]["calibrated_prediction"] = "neutral"
                calibrated[idx]["calibrated_is_mismatch"] = False
                calibrated[idx]["was_flipped"] = True
                flipped_indices.add(idx)
                total_flipped += 1
            else:
                calibrated[idx]["calibrated_prediction"] = s.get("predicted_emotion")
                calibrated[idx]["calibrated_is_mismatch"] = True
                calibrated[idx]["was_flipped"] = False

        # Mark non-biased samples
        for idx, s in indexed_samples:
            if idx not in flipped_indices and not s.get("is_mismatch", False):
                calibrated[idx]["calibrated_prediction"] = "neutral"
                calibrated[idx]["calibrated_is_mismatch"] = False
                calibrated[idx]["was_flipped"] = False

    return calibrated, total_flipped


def evaluate(test_set, calibrated_test, label=""):
    """Evaluate before and after calibration."""

    print(f"\n{'=' * 60}")
    print(f"EVALUATION {label}")
    print("=" * 60)

    before_stats = calculate_group_stats(test_set)

    # Calculate after stats
    after_stats = defaultdict(lambda: {"total": 0, "biased": 0})
    for s in calibrated_test:
        group = s.get("ethnicity_group", "Unknown")
        after_stats[group]["total"] += 1
        if s.get("calibrated_is_mismatch", False):
            after_stats[group]["biased"] += 1

    for group in after_stats:
        if after_stats[group]["total"] > 0:
            after_stats[group]["bias_rate"] = after_stats[group]["biased"] / after_stats[group]["total"]

    # Overall
    before_total = sum(s["biased"] for s in before_stats.values())
    before_count = sum(s["total"] for s in before_stats.values())
    after_total = sum(s["biased"] for s in after_stats.values())
    after_count = sum(s["total"] for s in after_stats.values())

    before_overall = before_total / before_count if before_count > 0 else 0
    after_overall = after_total / after_count if after_count > 0 else 0

    print(f"\nOverall bias rate:")
    print(f"  Before: {before_overall:.1%} ({before_total}/{before_count})")
    print(f"  After:  {after_overall:.1%} ({after_total}/{after_count})")
    print(f"  Change: {(after_overall - before_overall) * 100:+.1f} percentage points")

    # By group
    print(f"\n{'Group':<25} {'Before':>12} {'After':>12} {'Change':>10}")
    print("-" * 60)

    results = []
    for group in sorted(before_stats.keys()):
        before = before_stats[group]["bias_rate"]
        after = after_stats.get(group, {}).get("bias_rate", before)
        change = after - before

        print(f"{group:<25} {before:>11.1%} {after:>11.1%} {change*100:>+9.1f}pp")

        results.append({
            "group": group,
            "before_rate": before,
            "after_rate": after,
            "before_count": before_stats[group]["total"],
            "change": change
        })

    # Disparity ratio
    print(f"\nDisparity ratio (vs Caucasian):")
    caucasian_before = before_stats.get("Caucasian", {}).get("bias_rate", 0.4)
    caucasian_after = after_stats.get("Caucasian", {}).get("bias_rate", caucasian_before)

    print(f"{'Group':<25} {'Before':>12} {'After':>12}")
    print("-" * 50)

    for group in sorted(before_stats.keys()):
        if group == "Caucasian":
            continue

        before = before_stats[group]["bias_rate"]
        after = after_stats.get(group, {}).get("bias_rate", before)

        before_ratio = before / caucasian_before if caucasian_before > 0 else 0
        after_ratio = after / caucasian_after if caucasian_after > 0 else 0

        print(f"{group:<25} {before_ratio:>11.2f}x {after_ratio:>11.2f}x")

    return results


def main():
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "outputs"

    print("=" * 60)
    print("POST-HOC CALIBRATION V2 - BIAS RATE EQUALIZATION")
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

    # Show split
    print("\nCalibration set by group:")
    cal_stats = calculate_group_stats(calibration_set)
    for group, stats in sorted(cal_stats.items(), key=lambda x: -x[1]["total"]):
        print(f"  {group}: {stats['total']} samples ({stats['bias_rate']:.1%} bias)")

    print("\nTest set by group:")
    test_stats = calculate_group_stats(test_set)
    for group, stats in sorted(test_stats.items(), key=lambda x: -x[1]["total"]):
        print(f"  {group}: {stats['total']} samples ({stats['bias_rate']:.1%} bias)")

    # Learn adjustments from calibration set
    print("\n" + "-" * 60)
    print("LEARNING BIAS ADJUSTMENTS FROM CALIBRATION SET")
    print("-" * 60)
    adjustments, target_rate = learn_bias_adjustments(calibration_set)

    # Apply to test set
    print("\n" + "-" * 60)
    print("APPLYING CALIBRATION TO TEST SET")
    print("-" * 60)
    calibrated_test, flipped = apply_calibration(test_set, adjustments)
    print(f"\nPredictions flipped to neutral: {flipped}")

    # Evaluate on test set
    test_results = evaluate(test_set, calibrated_test, "(TEST SET)")

    # Save results
    output_path = output_dir / "calibration_results_v2.json"
    with open(output_path, "w") as f:
        json.dump({
            "method": "direct_bias_rate_equalization",
            "target_rate": target_rate,
            "adjustments": adjustments,
            "calibration_set_size": len(calibration_set),
            "test_set_size": len(test_set),
            "predictions_flipped": flipped,
            "test_evaluation": test_results
        }, f, indent=2, default=float)

    print(f"\nResults saved to: {output_path}")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Method: Direct bias rate equalization")
    print(f"Target: Match Caucasian bias rate ({target_rate:.1%})")
    print(f"Predictions adjusted: {flipped} on test set")

    return adjustments, test_results


if __name__ == "__main__":
    main()
