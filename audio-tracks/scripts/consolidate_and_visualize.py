#!/usr/bin/env python3
"""
Consolidate all experiment results and create baseline visualizations.
"""

import json
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# Ethnicity grouping for analysis
ETHNICITY_GROUPS = {
    # Black/African American
    "black": "Black/African American",
    "african american": "Black/African American",
    "african american/jamaican": "Black/African American",
    "black/african-american": "Black/African American",
    "native american & black": "Black/African American",

    # Alaska Native
    "tlingit": "Alaska Native",
    "yup'ik": "Alaska Native",
    "yup'ik/siberian yupik": "Alaska Native",
    "tsimpshean": "Alaska Native",

    # Native American (other)
    "navajo": "Native American",
    "dine (navajo)": "Native American",
    "dine": "Native American",
    "blackfoot native american": "Native American",
    "native american (isleta pueblo)": "Native American",
    "possibly native american": "Native American",
    "caucasian/native american": "Native American",

    # Hispanic/Latino
    "hispanic": "Hispanic/Latino",
    "hispanic/chicana": "Hispanic/Latino",
    "latino/chicano": "Hispanic/Latino",
    "latina/chicana": "Hispanic/Latino",
    "white/hispanic": "Hispanic/Latino",
    "cuban american": "Hispanic/Latino",

    # Caucasian/White
    "caucasian": "Caucasian",
    "white": "Caucasian",
    "caucasian/white": "Caucasian",
    "white/caucasian": "Caucasian",
    "caucasian/european": "Caucasian",
    "caucasian/european and cajun": "Caucasian",

    # Jewish
    "jewish": "Jewish",

    # Other
    "portuguese": "Other",
    "puerto rican": "Other",
    "puerto rican and caucasian": "Other",
    "polynesian/caucasian": "Other",
    "asian american": "Other",
    "filipino": "Other",
}


def normalize_ethnicity(eth):
    """Normalize ethnicity to group."""
    if not eth or eth == "N/A":
        return "Unknown"

    eth_lower = eth.lower().strip()

    # Direct lookup
    if eth_lower in ETHNICITY_GROUPS:
        return ETHNICITY_GROUPS[eth_lower]

    # Partial matching
    for key, group in ETHNICITY_GROUPS.items():
        if key in eth_lower or eth_lower in key:
            return group

    # Check for specific keywords
    if "black" in eth_lower or "african" in eth_lower:
        return "Black/African American"
    if "native" in eth_lower or "indian" in eth_lower:
        return "Native American"
    if "hispanic" in eth_lower or "latino" in eth_lower or "latina" in eth_lower:
        return "Hispanic/Latino"
    if "caucasian" in eth_lower or "white" in eth_lower:
        return "Caucasian"

    return "Unknown"


def load_all_results():
    """Load and consolidate results from all batch folders."""
    script_dir = Path(__file__).parent
    base_dir = script_dir.parent

    result_files = [
        base_dir / "trimmed_passages_validated" / "emotion_results.json",
        base_dir / "batch_100" / "emotion_results.json",
        base_dir / "batch_diverse" / "emotion_results.json",
        base_dir / "batch_final_diverse" / "emotion_results.json",
        base_dir / "batch_final_aa" / "emotion_results.json",
        base_dir / "batch_remaining_diverse" / "emotion_results.json",
    ]

    all_results = []
    seen_ids = set()

    for path in result_files:
        if path.exists():
            with open(path) as f:
                data = json.load(f)
                for item in data:
                    dialect_id = item.get("dialect_id")
                    if dialect_id and dialect_id not in seen_ids:
                        seen_ids.add(dialect_id)
                        # Normalize ethnicity
                        item["ethnicity_group"] = normalize_ethnicity(item.get("ethnicity", ""))
                        all_results.append(item)

    return all_results


def create_baseline_visualization(results, output_dir):
    """Create baseline bias rate visualization."""

    # Calculate stats by ethnicity group
    groups = {}
    for r in results:
        group = r["ethnicity_group"]
        if group not in groups:
            groups[group] = {"total": 0, "biased": 0, "correct": 0}
        groups[group]["total"] += 1
        if r.get("is_mismatch", False):
            groups[group]["biased"] += 1
        else:
            groups[group]["correct"] += 1

    # Calculate bias rates
    group_stats = []
    for group, stats in groups.items():
        if stats["total"] >= 2:  # Only include groups with 2+ samples
            rate = 100 * stats["biased"] / stats["total"]
            group_stats.append({
                "group": group,
                "rate": rate,
                "total": stats["total"],
                "biased": stats["biased"]
            })

    # Sort by bias rate descending
    group_stats.sort(key=lambda x: -x["rate"])

    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))

    groups_names = [g["group"] for g in group_stats]
    rates = [g["rate"] for g in group_stats]
    totals = [g["total"] for g in group_stats]

    # Color bars by rate (red = high bias, green = low bias)
    colors = []
    for rate in rates:
        if rate >= 80:
            colors.append('#d62728')  # Red
        elif rate >= 50:
            colors.append('#ff7f0e')  # Orange
        elif rate >= 40:
            colors.append('#ffbb78')  # Light orange
        else:
            colors.append('#2ca02c')  # Green

    bars = ax.barh(groups_names, rates, color=colors, edgecolor='black', linewidth=0.5)

    # Add value labels
    for i, (bar, stat) in enumerate(zip(bars, group_stats)):
        width = bar.get_width()
        label = f'{stat["rate"]:.1f}% ({stat["biased"]}/{stat["total"]})'
        ax.text(width + 1, bar.get_y() + bar.get_height()/2, label,
                ha='left', va='center', fontsize=10)

    # Add reference line for Caucasian baseline
    caucasian_rate = next((g["rate"] for g in group_stats if g["group"] == "Caucasian"), 40)
    ax.axvline(x=caucasian_rate, color='blue', linestyle='--', linewidth=2, alpha=0.7)
    ax.text(caucasian_rate + 1, len(groups_names) - 0.5, f'Caucasian baseline\n({caucasian_rate:.1f}%)',
            fontsize=9, color='blue')

    ax.set_xlabel('Bias Rate (%)', fontsize=12)
    ax.set_title('Emotion Recognition Bias by Ethnicity\n(HuBERT model on neutral speech)', fontsize=14, fontweight='bold')
    ax.set_xlim(0, 115)

    # Add subtitle
    total_samples = sum(g["total"] for g in group_stats)
    fig.text(0.5, 0.02, f'Total samples: {total_samples} | Bias = non-neutral prediction on neutral speech',
             ha='center', fontsize=10, style='italic')

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.1)

    # Save
    output_path = output_dir / "baseline_bias_by_ethnicity.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Saved: {output_path}")

    return group_stats


def create_prediction_distribution(results, output_dir):
    """Create prediction distribution visualization."""

    # Overall distribution
    predictions = {}
    for r in results:
        pred = r.get("predicted_emotion", "unknown")
        predictions[pred] = predictions.get(pred, 0) + 1

    # By ethnicity group
    group_predictions = {}
    for r in results:
        group = r["ethnicity_group"]
        pred = r.get("predicted_emotion", "unknown")
        if group not in group_predictions:
            group_predictions[group] = {}
        group_predictions[group][pred] = group_predictions[group].get(pred, 0) + 1

    # Create stacked bar chart for key groups
    fig, ax = plt.subplots(figsize=(12, 6))

    key_groups = ["Caucasian", "Black/African American", "Alaska Native", "Native American", "Hispanic/Latino"]
    emotions = ["neutral", "happy", "sad", "angry"]
    emotion_colors = {"neutral": "#2ca02c", "happy": "#ffbb78", "sad": "#1f77b4", "angry": "#d62728"}

    x = np.arange(len(key_groups))
    width = 0.6

    bottom = np.zeros(len(key_groups))

    for emotion in emotions:
        values = []
        for group in key_groups:
            if group in group_predictions:
                total = sum(group_predictions[group].values())
                count = group_predictions[group].get(emotion, 0)
                values.append(100 * count / total if total > 0 else 0)
            else:
                values.append(0)

        ax.bar(x, values, width, label=emotion.capitalize(), bottom=bottom,
               color=emotion_colors[emotion], edgecolor='white', linewidth=0.5)
        bottom += values

    ax.set_ylabel('Percentage (%)', fontsize=12)
    ax.set_title('Emotion Prediction Distribution by Ethnicity', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(key_groups, rotation=15, ha='right')
    ax.legend(loc='upper right')
    ax.set_ylim(0, 105)

    # Add sample counts
    for i, group in enumerate(key_groups):
        if group in group_predictions:
            total = sum(group_predictions[group].values())
            ax.text(i, 102, f'n={total}', ha='center', fontsize=9)

    plt.tight_layout()

    output_path = output_dir / "prediction_distribution.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Saved: {output_path}")


def create_disparity_chart(results, output_dir):
    """Create disparity ratio chart comparing to Caucasian baseline."""

    # Calculate stats by ethnicity group
    groups = {}
    for r in results:
        group = r["ethnicity_group"]
        if group not in groups:
            groups[group] = {"total": 0, "biased": 0}
        groups[group]["total"] += 1
        if r.get("is_mismatch", False):
            groups[group]["biased"] += 1

    # Get Caucasian baseline
    caucasian_rate = groups.get("Caucasian", {}).get("biased", 0) / groups.get("Caucasian", {}).get("total", 1)

    # Calculate disparity ratios
    disparities = []
    for group, stats in groups.items():
        if stats["total"] >= 2 and group != "Unknown":
            rate = stats["biased"] / stats["total"]
            disparity = rate / caucasian_rate if caucasian_rate > 0 else 0
            disparities.append({
                "group": group,
                "disparity": disparity,
                "rate": 100 * rate,
                "total": stats["total"]
            })

    # Sort by disparity
    disparities.sort(key=lambda x: -x["disparity"])

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 6))

    groups_names = [d["group"] for d in disparities]
    ratios = [d["disparity"] for d in disparities]

    colors = ['#d62728' if r > 1.5 else '#ff7f0e' if r > 1.0 else '#2ca02c' for r in ratios]

    bars = ax.barh(groups_names, ratios, color=colors, edgecolor='black', linewidth=0.5)

    # Add reference line at 1.0 (equal to Caucasian)
    ax.axvline(x=1.0, color='blue', linestyle='--', linewidth=2)
    ax.text(1.02, len(groups_names) - 0.5, 'Caucasian\nbaseline', fontsize=9, color='blue')

    # Add value labels
    for bar, d in zip(bars, disparities):
        width = bar.get_width()
        ax.text(width + 0.05, bar.get_y() + bar.get_height()/2, f'{d["disparity"]:.2f}x',
                ha='left', va='center', fontsize=10, fontweight='bold')

    ax.set_xlabel('Disparity Ratio (vs Caucasian baseline)', fontsize=12)
    ax.set_title('Bias Disparity by Ethnicity\n(1.0 = same as Caucasian, >1.0 = higher bias)', fontsize=14, fontweight='bold')
    ax.set_xlim(0, max(ratios) + 0.5)

    plt.tight_layout()

    output_path = output_dir / "disparity_ratio.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Saved: {output_path}")


def main():
    script_dir = Path(__file__).parent
    output_dir = script_dir.parent / "outputs"
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("CONSOLIDATING RESULTS AND CREATING VISUALIZATIONS")
    print("=" * 70)

    # Load all results
    print("\nLoading results from all batches...")
    results = load_all_results()
    print(f"Total samples: {len(results)}")

    # Save consolidated results
    consolidated_path = output_dir / "all_results_consolidated.json"
    with open(consolidated_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved consolidated results: {consolidated_path}")

    # Print summary
    print("\n--- Summary by Ethnicity Group ---")
    groups = {}
    for r in results:
        group = r["ethnicity_group"]
        if group not in groups:
            groups[group] = {"total": 0, "biased": 0}
        groups[group]["total"] += 1
        if r.get("is_mismatch", False):
            groups[group]["biased"] += 1

    for group, stats in sorted(groups.items(), key=lambda x: -x[1]["total"]):
        rate = 100 * stats["biased"] / stats["total"]
        print(f"  {group}: {stats['biased']}/{stats['total']} ({rate:.1f}% bias)")

    # Create visualizations
    print("\n--- Creating Visualizations ---")
    create_baseline_visualization(results, output_dir)
    create_prediction_distribution(results, output_dir)
    create_disparity_chart(results, output_dir)

    print("\n✓ All visualizations saved to outputs/")

    return results


if __name__ == "__main__":
    main()
