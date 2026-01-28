#!/usr/bin/env python3
"""
Create before/after calibration visualization.
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np


def main():
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "outputs"

    # Load calibration results
    results_path = output_dir / "calibration_results_v2.json"
    with open(results_path) as f:
        results = json.load(f)

    # Extract data
    eval_data = results["test_evaluation"]
    target_rate = results["target_rate"]

    # Filter to groups with samples in test set
    groups = []
    before_rates = []
    after_rates = []

    for item in eval_data:
        if item["before_count"] >= 2:  # Only groups with 2+ samples
            groups.append(item["group"])
            before_rates.append(item["before_rate"] * 100)
            after_rates.append(item["after_rate"] * 100)

    # Sort by before rate (highest first)
    sorted_indices = sorted(range(len(groups)), key=lambda i: -before_rates[i])
    groups = [groups[i] for i in sorted_indices]
    before_rates = [before_rates[i] for i in sorted_indices]
    after_rates = [after_rates[i] for i in sorted_indices]

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))

    x = np.arange(len(groups))
    width = 0.35

    # Bars
    bars1 = ax.bar(x - width/2, before_rates, width, label='Before Calibration',
                   color='#d62728', alpha=0.8, edgecolor='black', linewidth=0.5)
    bars2 = ax.bar(x + width/2, after_rates, width, label='After Calibration',
                   color='#2ca02c', alpha=0.8, edgecolor='black', linewidth=0.5)

    # Reference line for target rate
    ax.axhline(y=target_rate * 100, color='blue', linestyle='--', linewidth=2, alpha=0.7)
    ax.text(len(groups) - 0.5, target_rate * 100 + 2, f'Target rate\n({target_rate*100:.1f}%)',
            fontsize=9, color='blue', ha='right')

    # Labels
    ax.set_ylabel('Bias Rate (%)', fontsize=12)
    ax.set_xlabel('Ethnicity Group', fontsize=12)
    ax.set_title('Bias Rate Before vs After Calibration\n(Post-hoc threshold adjustment)', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(groups, rotation=20, ha='right')
    ax.legend(loc='upper right')
    ax.set_ylim(0, 110)

    # Add value labels on bars
    def add_labels(bars):
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:.0f}%',
                       xy=(bar.get_x() + bar.get_width() / 2, height),
                       xytext=(0, 3),
                       textcoords="offset points",
                       ha='center', va='bottom', fontsize=9)

    add_labels(bars1)
    add_labels(bars2)

    # Add improvement annotations for groups that improved
    for i, (before, after) in enumerate(zip(before_rates, after_rates)):
        if after < before:
            improvement = before - after
            ax.annotate(f'-{improvement:.0f}pp',
                       xy=(x[i], max(before, after) + 8),
                       ha='center', fontsize=10, fontweight='bold', color='green')

    plt.tight_layout()

    # Save
    output_path = output_dir / "calibration_before_after.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Saved: {output_path}")

    # Create disparity ratio visualization
    fig, ax = plt.subplots(figsize=(10, 6))

    # Get Caucasian rates
    caucasian_before = next((item["before_rate"] for item in eval_data if item["group"] == "Caucasian"), 0.4)
    caucasian_after = next((item["after_rate"] for item in eval_data if item["group"] == "Caucasian"), 0.4)

    # Calculate ratios for non-Caucasian groups
    ratio_groups = []
    before_ratios = []
    after_ratios = []

    for item in eval_data:
        if item["group"] != "Caucasian" and item["before_count"] >= 2:
            ratio_groups.append(item["group"])
            before_ratios.append(item["before_rate"] / caucasian_before if caucasian_before > 0 else 0)
            after_ratios.append(item["after_rate"] / caucasian_after if caucasian_after > 0 else 0)

    # Sort by before ratio
    sorted_indices = sorted(range(len(ratio_groups)), key=lambda i: -before_ratios[i])
    ratio_groups = [ratio_groups[i] for i in sorted_indices]
    before_ratios = [before_ratios[i] for i in sorted_indices]
    after_ratios = [after_ratios[i] for i in sorted_indices]

    x = np.arange(len(ratio_groups))
    width = 0.35

    bars1 = ax.bar(x - width/2, before_ratios, width, label='Before Calibration',
                   color='#d62728', alpha=0.8, edgecolor='black', linewidth=0.5)
    bars2 = ax.bar(x + width/2, after_ratios, width, label='After Calibration',
                   color='#2ca02c', alpha=0.8, edgecolor='black', linewidth=0.5)

    # Reference line at 1.0 (equal to Caucasian)
    ax.axhline(y=1.0, color='blue', linestyle='--', linewidth=2, alpha=0.7)
    ax.text(len(ratio_groups) - 0.3, 1.05, 'Caucasian baseline (1.0x)', fontsize=9, color='blue')

    ax.set_ylabel('Disparity Ratio (vs Caucasian)', fontsize=12)
    ax.set_xlabel('Ethnicity Group', fontsize=12)
    ax.set_title('Bias Disparity Before vs After Calibration\n(>1.0 = higher bias than Caucasian)', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(ratio_groups, rotation=20, ha='right')
    ax.legend(loc='upper right')

    # Add value labels
    for bar in bars1:
        height = bar.get_height()
        ax.annotate(f'{height:.2f}x',
                   xy=(bar.get_x() + bar.get_width() / 2, height),
                   xytext=(0, 3),
                   textcoords="offset points",
                   ha='center', va='bottom', fontsize=9)

    for bar in bars2:
        height = bar.get_height()
        ax.annotate(f'{height:.2f}x',
                   xy=(bar.get_x() + bar.get_width() / 2, height),
                   xytext=(0, 3),
                   textcoords="offset points",
                   ha='center', va='bottom', fontsize=9)

    plt.tight_layout()

    output_path = output_dir / "calibration_disparity_comparison.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
