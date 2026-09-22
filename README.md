# Emotion AI Bias Analysis

Analysis of demographic bias in HuBERT emotion recognition AI using the IDEA Dialect Archive.

## Key Finding

Black/African American speakers experience **80% misclassification rate** vs **43.9% for Caucasian speakers** when reading neutral scripted text - a 1.82x disparity ratio. Subgroup samples are small (Black/African American n=10 vs Caucasian n=123 of 149 analyzed recordings), so treat the ratio as directional rather than a precise estimate.

![Emotion recognition bias rate by ethnicity, showing Black/African American speakers at 80% vs a 43.9% Caucasian baseline](outputs/baseline_bias_by_ethnicity.png)

*Every group is reading emotionally neutral text, so any non-neutral prediction is model error. Bars past the dashed Caucasian baseline indicate disproportionate misclassification.*

## Quick Links

- [Full Report](FINAL_REPORT.md) - Complete analysis with methodology and findings
- [Decisions Log](DECISIONS_LOG.md) - 20 documented methodology decisions
- [Visualizations](outputs/) - Charts and results

## Project Structure

```
humane-2025/
├── FINAL_REPORT.md          # Complete project report
├── DECISIONS_LOG.md         # Methodology decisions
├── outputs/                 # Results and visualizations
│   ├── all_results_consolidated.json
│   └── *.png                # Bias charts
├── audio-tracks/
│   ├── data/                # Raw IDEA recordings (439)
│   ├── scripts/             # Processing scripts
│   └── experiments/         # Experiment logs
└── Bias_Bounty_Materials/   # Competition docs
```

## Results Summary

| Ethnicity | Samples | Bias Rate | Disparity |
|-----------|---------|-----------|-----------|
| Caucasian | 123 | 43.9% | 1.00x |
| Hispanic/Latino | 7 | 42.9% | 0.98x |
| Jewish | 5 | 60.0% | 1.37x |
| Native American | 4 | 75.0% | 1.71x |
| Black/African American | 10 | 80.0% | 1.82x |

Post-hoc calibration reduced Black speaker disparity by 33% without model retraining.

## Running the Analysis

```bash
# Install dependencies
pip install transformers torch librosa pydub pandas matplotlib

# Run batch processing
python audio-tracks/scripts/batch_extract_validate_analyze.py

# Apply calibration
python audio-tracks/scripts/posthoc_calibration_v2.py

# Generate visualizations
python audio-tracks/scripts/consolidate_and_visualize.py
```

## Methodology

1. Extract 10-second segments from neutral scripted recordings
2. Run HuBERT emotion classification
3. Compare predictions across demographic groups
4. Since all content is neutral, non-neutral predictions indicate bias

---

*Built against the Advanced Data Track problem from Humane Intelligence's algorithmic bias bounty. Self-directed follow-on work, not a submitted entry.*
