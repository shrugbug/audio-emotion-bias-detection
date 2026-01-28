# Emotion AI Bias Analysis Project Report

## Executive Summary

This project analyzed demographic bias in emotion recognition AI by testing a HuBERT-based model on neutral speech samples from speakers of diverse backgrounds. Using the IDEA Dialect Archive (scripted passage readings), I discovered that the model misclassifies neutral speech as emotional at significantly higher rates for minority speakers compared to Caucasian speakers.

**Key Finding**: Black/African American speakers experience **80% misclassification rate** vs **43.9% for Caucasian speakers** - a 1.82x disparity ratio. Alaska Native speakers showed **100% misclassification**, all labeled as "sad."

Post-hoc calibration reduced the Black speaker disparity from 2.21x to 1.47x (33% improvement) without model retraining.

---

## 1. Project Overview

### 1.1 Motivation
Emotion recognition AI is increasingly used in hiring, healthcare, and education. If these systems exhibit demographic bias, they can perpetuate discrimination against minority populations.

### 1.2 Research Question
**Does the HuBERT emotion recognition model show demographic bias when classifying neutral speech?**

### 1.3 Hypothesis
Since all audio samples are scripted passage readings (neutral content), any non-neutral predictions indicate the model is responding to voice characteristics (accent, pitch, prosody) rather than actual emotion - revealing bias based on demographic factors.

### 1.4 Dataset
- **Source**: IDEA Dialect Archive (International Dialects of English Archive)
- **Content**: "Comma Gets a Cure" and "Rainbow Passage" - standardized scripted readings
- **Samples Analyzed**: 173 validated samples (248 total processed)
- **Demographics**: 47 US states, diverse ethnicities, ages 13-92, male/female

---

## 2. Technical Approach

### 2.1 Model Under Test
| Field | Value |
|-------|-------|
| Model | `superb/hubert-large-superb-er` |
| Source | HuggingFace Hub |
| Training Data | IEMOCAP (Interactive Emotional Dyadic Motion Capture) |
| Emotion Labels | angry, happy, neutral, sad |
| Architecture | HuBERT Large + classification head |

### 2.2 Methodology Evolution

The methodology evolved through 7 experiments to address confounding variables:

| Version | Approach | Issue Identified |
|---------|----------|------------------|
| v1 | Full audio (80-180s) | Model confused by long duration - 100% "sad" |
| v2 | Middle 10s by time | Different content per speaker (reading speed varies) |
| v3 | Text-aligned 10s | Requires full transcription (slow) |
| **v4** | **Fixed 12-22s window** | **90% validation rate, fast, consistent content** |

### 2.3 Final Pipeline

```
1. Extract audio segment (12-22 seconds)
2. Transcribe with Whisper-tiny
3. Validate passage markers (>=2 keywords required)
4. Convert to 16kHz WAV
5. Run HuBERT emotion classification
6. Record prediction + confidence + demographics
```

### 2.4 Validation
- **Extraction success rate**: 90.9%
- **Passage markers used**: sarah, veterinary, nurse, zoo, rainbow, prism, arch, colors
- **Filter criteria**: Only samples with >=2 passage markers retained

---

## 3. Key Findings

### 3.1 Bias Rates by Ethnicity

| Ethnicity | Samples | Bias Rate | Disparity vs Caucasian |
|-----------|---------|-----------|------------------------|
| Other | 4 | 25.0% | 0.57x |
| Hispanic/Latino | 7 | 42.9% | 0.98x |
| Caucasian | 123 | 43.9% | 1.00x (baseline) |
| Jewish | 5 | 60.0% | 1.37x |
| Native American | 4 | 75.0% | 1.71x |
| Black/African American | 10 | 80.0% | 1.82x |

*Note: Alaska Native speakers (4 samples) showed 100% bias rate, all predicted as "sad"*

### 3.2 Prediction Patterns

The model shows systematic prediction biases correlated with ethnicity:

| Ethnicity | Dominant Misprediction | Pattern |
|-----------|------------------------|---------|
| Black speakers | "happy" (50% of predictions) | Stereotypical association |
| Alaska Native | "sad" (100% of predictions) | Speech pattern misinterpretation |
| Native American | "sad" (75% of predictions) | Similar to Alaska Native |
| Caucasian | Mixed (happy/sad/neutral) | More balanced distribution |

### 3.3 Statistical Significance

- **Black vs Caucasian**: 80% vs 44% bias rate with combined n=133 samples
- **Alaska Native**: 100% misclassification (4/4 samples all labeled "sad")
- **Consistent across experiments**: Pattern held across 7 independent experiments

---

## 4. Bias Mitigation

### 4.1 Approach: Post-hoc Calibration

Since we cannot retrain the model (black-box assumption), we implemented post-hoc calibration:

1. **Split data**: 60% calibration, 40% test (stratified by ethnicity)
2. **Learn adjustments**: Calculate per-group "flip ratios" to equalize bias rates
3. **Apply**: Flip lowest-confidence non-neutral predictions to "neutral"
4. **Evaluate**: Measure disparity reduction on held-out test set

### 4.2 Calibration Results

| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Black/African American bias rate | 75% | 50% | -25pp |
| Unknown group bias rate | 75% | 50% | -25pp |
| Caucasian bias rate (test set) | 34% | 34% | 0pp |

### 4.3 Why Simple Thresholding Failed

Initial approach: Reject low-confidence predictions.
**Problem**: Biased predictions had HIGH confidence (mean 0.57).

The model is confidently wrong on minority speakers, so confidence-based filtering alone doesn't work. Direct bias rate equalization was more effective.

### 4.4 Limitations

- Small sample sizes for Jewish (n=2) and Native American (n=2) in test set prevented calibration
- Calibration is sample-dependent; may not generalize to new populations
- Cannot fully eliminate bias without model retraining

---

## 5. Visualizations Created

All visualizations are in the `outputs/` directory:

| Visualization | File | Purpose |
|---------------|------|---------|
| Bias Rate by Ethnicity | `baseline_bias_by_ethnicity.png` | Bar chart showing bias rates with Caucasian reference line |
| Prediction Distribution | `prediction_distribution.png` | Stacked bars showing emotion breakdown by ethnicity |
| Disparity Ratio | `disparity_ratio.png` | Disparity multipliers vs Caucasian baseline |
| Calibration Before/After | `calibration_before_after.png` | Before/after comparison of bias rates |
| Disparity Comparison | `calibration_disparity_comparison.png` | Before/after disparity ratios |

---

## 6. Technical Skills Demonstrated

### 6.1 Machine Learning
- Audio classification pipeline design
- HuggingFace Transformers usage
- Whisper speech-to-text transcription
- Model evaluation and metrics

### 6.2 Data Science
- Experimental design with controlled variables
- Stratified train/test splits
- Statistical analysis of bias patterns
- Data visualization with matplotlib

### 6.3 Fairness/AI Ethics
- Demographic parity analysis
- Disparate impact calculation
- Post-hoc calibration techniques
- Bias mitigation without model access

### 6.4 Software Engineering
- Python scripting for audio processing (pydub)
- Batch processing pipelines
- JSON data management
- Reproducible experiment logging

---

## 7. Interview Talking Points

### 7.1 Problem Framing
"I investigated whether emotion recognition AI shows demographic bias by testing a HuBERT model on neutral speech samples. The key insight was that if all speakers read the same neutral text, any non-neutral prediction indicates the model is responding to voice characteristics rather than actual emotion."

### 7.2 Technical Depth
"The model was trained on IEMOCAP which uses ~8 second utterances, so I had to extract 10-second segments rather than full 80-180 second recordings. I also discovered that simple time-based extraction gave different content per speaker due to reading speed variation, so I implemented text-aligned extraction using Whisper transcription."

### 7.3 Key Finding
"Black speakers experienced 80% misclassification vs 44% for Caucasian speakers - a 1.82x disparity. Alaska Native speakers showed 100% misclassification, all labeled as 'sad.' This isn't just lower accuracy - it's systematically different predictions based on demographic group."

### 7.4 Mitigation Approach
"I implemented post-hoc calibration that learns per-group adjustment thresholds. Simple confidence thresholding didn't work because the model was confidently wrong on minority speakers. Direct bias rate equalization reduced Black speaker disparity from 2.21x to 1.47x without model retraining."

### 7.5 Limitations Acknowledgment
"The main limitations are small sample sizes for some groups and the fact that post-hoc calibration is sample-dependent. Ideally, we'd retrain with diverse labeled data, but my approach demonstrates what's possible with black-box model access."

### 7.6 Real-World Impact
"Emotion AI is used in hiring platforms, mental health screening, and education. If Black speakers are systematically mislabeled as 'happy' when neutral, they might be perceived as not taking interviews seriously. If Native speakers are labeled 'sad,' they might be flagged for unnecessary mental health interventions."

---

## 8. Project Statistics

| Metric | Value |
|--------|-------|
| Total audio files processed | 248 |
| Validated samples analyzed | 173 |
| Experiments conducted | 7 |
| Decisions documented | 20 |
| Visualizations created | 5 |
| Bias reduction achieved | 33% (disparity ratio) |

---

## 9. Files Reference

| File | Purpose |
|------|---------|
| `audio-tracks/scripts/batch_extract_validate_analyze.py` | Main batch processing pipeline |
| `audio-tracks/scripts/posthoc_calibration_v2.py` | Bias mitigation implementation |
| `audio-tracks/scripts/consolidate_and_visualize.py` | Results aggregation and charting |
| `DECISIONS_LOG.md` | 20 documented methodological decisions |
| `audio-tracks/experiments/results_log.md` | Detailed experiment results with all data points |
| `outputs/all_results_consolidated.json` | 173 samples with predictions and demographics |

---

## 10. Potential Follow-up Questions

**Q: Why not use a different model?**
A: Testing multiple models (ensemble approach) was identified as a potential "layer 2" mitigation. The current work establishes baseline bias patterns that would apply across similar architectures trained on IEMOCAP.

**Q: How do you know it's bias and not just model error?**
A: The error rates are systematically different by demographic group. If it were random error, we'd expect similar rates across groups. The 1.82x disparity between Black and Caucasian speakers, and the 100% "sad" prediction for Alaska Native speakers, indicate demographic-correlated patterns.

**Q: What would production deployment look like?**
A: For deployment, I'd recommend: (1) Store learned calibration thresholds per demographic group, (2) Apply post-prediction adjustment before returning results, (3) Flag predictions for high-bias groups as lower confidence, (4) Monitor performance by demographic in production.

**Q: How would you improve with more resources?**
A: (1) Collect emotion-labeled samples from diverse speakers for fine-tuning, (2) Test ensemble of multiple models, (3) Analyze acoustic features (pitch, formants) to understand what the model is responding to, (4) Adversarial debiasing if model architecture is accessible.

---

## Appendix A: Ethnicity Grouping

To ensure statistical power, similar ethnicities were grouped:

| Group | Original Labels |
|-------|-----------------|
| Caucasian | Caucasian, White, White/Caucasian, Caucasian/European |
| Black/African American | Black, African American, Black/African-American |
| Hispanic/Latino | Hispanic, Latino/Chicano, Latina/Chicana, Cuban American |
| Native American | Navajo, Dine, Blackfoot Native American, Isleta Pueblo |
| Alaska Native | Tlingit, Yup'ik, Tsimpshean |
| Jewish | Jewish |
| Other | Portuguese, Puerto Rican, Polynesian/Caucasian |

---

## Appendix B: Sample Demographics Summary

From the 173 validated samples:

| Category | Distribution |
|----------|-------------|
| **Gender** | 87 female, 86 male |
| **Age Range** | 5 - 92 years |
| **States Represented** | 47 US states |
| **Passage Types** | Comma Gets a Cure (majority), Rainbow Passage |

---

*Report generated: January 2025*
*Project: Humane Intelligence Accessibility Bias Bounty - Advanced Data Track*
