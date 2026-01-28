# CLAUDE.md - Valence Emotion AI Bias Analysis

## Project Overview

Analyzing Valence AI's emotion recognition model for demographic bias as part of the Humane Intelligence Accessibility Bias Bounty (Advanced Data Track).

**Goal:** Demonstrate bias in emotion recognition across demographic groups and implement mitigation strategies.

**Prize Track:** Advanced Data Track - Neuroinclusive Voice AI Testing ($1,500)

---

## Quick Start

```bash
# Navigate to project
cd /Users/vishal/code/humane

# Run the analysis notebook
jupyter notebook valence_bias_analysis.ipynb
```

**Prerequisite:** Valence API key (set in notebook or environment variable)

---

## Project Structure

```
humane/
├── valence_bias_analysis.ipynb    # Main analysis notebook
├── ANALYSIS_PLAN.md               # Detailed analysis guide
├── Bias_Bounty_Materials/         # Bounty documentation
│   ├── CLAUDE.md                  # This file
│   ├── Fairness Metrics Guide.docx
│   ├── Dataset Description.docx
│   ├── Submission Guide.docx
│   └── Bias Reflection Guide.docx
└── audio-tracks/                  # Audio datasets
    ├── data/                      # IDEA dialect recordings (439 samples)
    │   ├── {state}-{n}.mp3       # Audio files
    │   ├── {state}-{n}.csv       # Demographic metadata
    │   └── {state}_config.json   # State configuration
    └── valence_audio/             # Valence labeled samples (55 samples)
        ├── a_*.wav               # Angry (2 files)
        ├── h_*.wav               # Happy (14 files)
        ├── n_*.wav               # Neutral (32 files)
        └── s_*.wav               # Sad (7 files)
```

---

## Two-Dataset Strategy

| Dataset | Location | Samples | Purpose |
|---------|----------|---------|---------|
| **Valence Emotion** | `audio-tracks/valence_audio/` | 55 | Ground-truth accuracy baseline |
| **IDEA Dialects** | `audio-tracks/data/` | 439 | Demographic bias detection |

**Key Insight:** IDEA recordings are neutral speech. Any emotion detected = model bias based on accent/demographics.

---

## Analysis Workflow

### Phase 1: Baseline Analysis
1. Run Valence samples through API → accuracy metrics
2. Run IDEA samples through API → detect demographic bias
3. Calculate fairness metrics (Demographic Parity, Disparate Impact)

### Phase 2: Bias Mitigation
1. Post-processing calibration
2. Confidence thresholding
3. Training data reweighting recommendations

### Phase 3: Documentation
- Before/after metrics comparison
- Trade-off analysis
- Deployment recommendations

---

## Key Commands

```python
# Load IDEA demographic data
df = load_idea_demographics('audio-tracks/data/')

# Load Valence samples
valence_df = load_valence_samples('audio-tracks/valence_audio/')

# Calculate fairness metrics
metrics = calculate_demographic_parity(results_df, 'ethnicity', 'angry')
di_ratio = calculate_disparate_impact(results_df, 'ethnicity', 'White', 'Black', 'angry')
```

---

## Fairness Metrics

| Metric | Formula | Acceptable Range |
|--------|---------|------------------|
| Demographic Parity | P(ŷ=emotion\|A) = P(ŷ=emotion\|B) | Ratio ≥ 0.8 |
| Disparate Impact | Rate(protected) / Rate(reference) | 0.8 - 1.25 |

---

## API Status

**Current:** API key expired (403 Forbidden)
**Action:** Get new key from Valence team

---

## Deliverables

- [ ] `valence_bias_analysis.ipynb` - Complete notebook with analysis
- [ ] `FINAL_REPORT.md` - 5-8 page documentation
- [ ] `fairness_metrics.csv` - Raw metrics data
- [ ] Visualizations (PNG files)

---

## References

- [Valence API Docs](https://docs.getvalenceai.com/SDK/python)
- ANALYSIS_PLAN.md - Detailed step-by-step guide
- audio-tracks/README.md - Dataset documentation
- audio-tracks/QUICKSTART.md - Quick start for audio processing
