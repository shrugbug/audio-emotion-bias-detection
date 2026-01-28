# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Emotion AI bias analysis project for the Humane Intelligence Accessibility Bias Bounty (Advanced Data Track - Neuroinclusive Voice AI Testing). The project analyzes HuBERT emotion recognition model for demographic bias and implements post-hoc mitigation strategies.

## Project Structure

```
humane-2025/
├── FINAL_REPORT.md              # Complete project report with findings
├── DECISIONS_LOG.md             # 20 documented methodology decisions
├── ANALYSIS_PLAN.md             # Original 4-phase analysis guide
├── CLAUDE.md                    # This file
├── valence_bias_analysis.ipynb  # Main analysis notebook
├── copyBiasBounty.ipynb         # Reference notebook with Valence API examples
│
├── outputs/                     # Results and visualizations
│   ├── all_results_consolidated.json    # 173 samples with predictions
│   ├── calibration_results_v2.json      # Calibration metrics
│   ├── baseline_bias_by_ethnicity.png   # Bias rate chart
│   ├── prediction_distribution.png      # Emotion breakdown by group
│   ├── disparity_ratio.png              # Disparity multipliers
│   └── calibration_*.png                # Before/after comparison
│
├── audio-tracks/
│   ├── data/                    # Raw IDEA dialect recordings (439 samples)
│   ├── valence_audio/           # Labeled emotion samples (55 files)
│   ├── scripts/                 # Python processing scripts
│   ├── experiments/             # Experiment logs and raw data
│   └── processed/               # Extracted audio segments (intermediate)
│
├── Bias_Bounty_Materials/       # Competition documentation
└── passages/                    # Reference passage PDFs
```

## Key Results

| Ethnicity | Samples | Bias Rate | Disparity vs Caucasian |
|-----------|---------|-----------|------------------------|
| Caucasian | 123 | 43.9% | 1.00x (baseline) |
| Black/African American | 10 | 80.0% | 1.82x |
| Native American | 4 | 75.0% | 1.71x |

Post-hoc calibration reduced Black speaker disparity from 2.21x to 1.47x (33% improvement).

## Running Scripts

```bash
# Main batch processing pipeline
python audio-tracks/scripts/batch_extract_validate_analyze.py

# Post-hoc calibration
python audio-tracks/scripts/posthoc_calibration_v2.py

# Consolidate results and create visualizations
python audio-tracks/scripts/consolidate_and_visualize.py
```

## Key Dependencies

```bash
pip install transformers torch librosa pydub pandas matplotlib seaborn
pip install openai-whisper  # For transcription validation
```

## Model Under Test

| Field | Value |
|-------|-------|
| Model | `superb/hubert-large-superb-er` |
| Source | HuggingFace Hub |
| Training Data | IEMOCAP |
| Emotion Labels | angry, happy, neutral, sad |

## Methodology

1. Extract 10-second segments (12-22s window) from IDEA recordings
2. Validate passage content using Whisper transcription
3. Run HuBERT emotion classification
4. Analyze bias patterns by demographic group
5. Apply post-hoc calibration to reduce disparities

**Key Insight:** IDEA recordings are neutral scripted speech. Any non-neutral prediction indicates model bias based on voice characteristics, not actual emotion.

## Key Files

| File | Purpose |
|------|---------|
| `outputs/all_results_consolidated.json` | All 173 samples with predictions |
| `audio-tracks/experiments/results_log.md` | Detailed experiment tracking |
| `audio-tracks/scripts/batch_extract_validate_analyze.py` | Main processing pipeline |
| `audio-tracks/scripts/posthoc_calibration_v2.py` | Bias mitigation |
