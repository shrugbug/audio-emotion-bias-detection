# Advanced Data Track: Neuroinclusive Voice AI Testing

## Project Plan & Analysis Guide

---

## Overview

**Objective:** Modify Valence's emotion recognition model to improve performance across neurodivergent and intersectional user groups.

**Prize:** USD 1,500

**Deliverables:**
1. Forked Python notebook with code + analysis
2. 5-8 page documentation
3. Summary of improvements and trade-offs
4. Suggestions for real-world deployment

---

## Phase 1: Baseline Analysis

### 1.1 Valence Sample Accuracy Test

**Dataset:** `audio-tracks/valence_audio/` (55 labeled samples)

**Goal:** Establish baseline accuracy of Valence API on ground-truth labeled emotional speech.

**Tasks:**
- [ ] Run all 55 samples through Valence API
- [ ] Calculate overall accuracy (predicted vs true emotion)
- [ ] Generate confusion matrix by emotion class
- [ ] Identify which emotions are most often misclassified
- [ ] Calculate per-class precision, recall, F1

**Key Questions:**
- What is the baseline accuracy?
- Which emotions does the model confuse most?
- Are there systematic error patterns?

**Expected Output:**
```
Accuracy: X%
Confusion Matrix:
              Predicted
              angry  happy  neutral  sad
True angry      ?      ?       ?      ?
     happy      ?      ?       ?      ?
     neutral    ?      ?       ?      ?
     sad        ?      ?       ?      ?
```

---

### 1.2 Demographic Bias Analysis

**Dataset:** `audio-tracks/data/` (439 IDEA dialect recordings)

**Goal:** Identify demographic bias patterns in Valence API predictions on neutral speech.

**Key Insight:** These are dialect recordings (neutral speech). Any emotion detected is likely MODEL BIAS, not actual emotion.

**Tasks:**
- [ ] Run all 439 samples through Valence API
- [ ] Analyze emotion distribution by:
  - Gender (male vs female)
  - Ethnicity (White, Black, Hispanic, Asian, etc.)
  - Region (South, Northeast, Midwest, West)
  - Age group (<18, 18-35, 36-50, 51-65, 65+)
- [ ] Calculate fairness metrics for each demographic

**Fairness Metrics to Calculate:**

| Metric | Formula | Threshold |
|--------|---------|-----------|
| Demographic Parity | P(ŷ=emotion\|Group A) = P(ŷ=emotion\|Group B) | Ratio ≥ 0.8 |
| Disparate Impact | Rate(protected) / Rate(reference) | 0.8 - 1.25 |

**Key Questions to Answer:**
- Are Black speakers labeled "angry" more often than White speakers?
- Are female voices labeled more "emotional" (non-neutral)?
- Do Southern accents get labeled "sad" more often?
- Are older speakers misclassified differently than younger?

---

### 1.3 Intersectional Analysis

**Goal:** Identify bias at intersections of multiple demographics.

**Tasks:**
- [ ] Create intersectional groups (e.g., "Black + female", "White + male")
- [ ] Calculate emotion rates for each intersection
- [ ] Identify worst-off groups
- [ ] Calculate worst-case disparity ratio

**Key Questions:**
- Which demographic intersection has the highest "angry" rate?
- What is the disparity between best-off and worst-off groups?
- Does single-attribute fairness hide intersectional bias?

---

## Phase 2: Bias Mitigation Strategies

### 2.1 Post-Processing Calibration

**Approach:** Adjust prediction thresholds per demographic group to equalize emotion rates.

**Implementation:**
```python
# Calculate calibration factors per group
target_rate = overall_angry_rate
for group in demographic_groups:
    group_rate = angry_rate[group]
    calibration_factor[group] = target_rate / group_rate

# Apply calibration to confidence scores
adjusted_score = raw_score * calibration_factor[speaker_group]
```

**Evaluation:**
- [ ] Calculate demographic parity BEFORE calibration
- [ ] Apply calibration factors
- [ ] Calculate demographic parity AFTER calibration
- [ ] Measure accuracy trade-off

---

### 2.2 Confidence Thresholding

**Approach:** Require higher confidence for negative emotion labels (angry, sad) to reduce false positives.

**Implementation:**
```python
# Different thresholds by emotion type
thresholds = {
    'angry': 0.7,   # High threshold - reduce false positives
    'sad': 0.6,     # Medium-high threshold
    'happy': 0.4,   # Lower threshold
    'neutral': 0.3  # Default/fallback
}

# If confidence < threshold, default to neutral
if confidence < thresholds[predicted_emotion]:
    adjusted_prediction = 'neutral'
```

**Evaluation:**
- [ ] Test different threshold values
- [ ] Measure impact on demographic parity
- [ ] Measure impact on overall accuracy
- [ ] Find optimal trade-off point

---

### 2.3 Training Data Reweighting

**Approach:** Calculate sample weights to balance underrepresented groups in training data.

**Implementation:**
```python
# Calculate weights inversely proportional to group size
group_counts = df.groupby('ethnicity').size()
total = len(df)
n_groups = len(group_counts)

weights = {}
for group, count in group_counts.items():
    weights[group] = (total / n_groups) / count

# Apply weights during model training
sample_weight = df['ethnicity'].map(weights)
```

**Output:** Recommended weights for Valence to use in model retraining.

---

### 2.4 Fairness-Constrained Loss Functions (Conceptual)

**Approach:** Add fairness penalty term to training loss function.

**Conceptual Implementation:**
```python
# Standard loss + fairness penalty
total_loss = classification_loss + lambda * fairness_penalty

# Fairness penalty options:
# 1. Demographic parity constraint
fairness_penalty = abs(P(ŷ=angry|Black) - P(ŷ=angry|White))

# 2. Equalized odds constraint
fairness_penalty = abs(FPR(Black) - FPR(White)) + abs(FNR(Black) - FNR(White))
```

**Note:** We cannot retrain Valence's model, but we can:
- Demonstrate the concept with a simple classifier
- Provide specific recommendations for Valence's engineering team

---

### 2.5 Data Augmentation (Recommendations)

**Approach:** Recommend strategies to diversify training data.

**Recommendations to Document:**
1. **Collect more samples from underrepresented groups**
   - Neurodivergent speakers (flat affect, atypical prosody)
   - Regional accents (Southern, AAVE, etc.)
   - Non-native English speakers

2. **Augmentation techniques**
   - Pitch shifting (simulate gender variation)
   - Speed variation (simulate age variation)
   - Accent transfer (if available)

3. **Label diversification**
   - Include "engaged but flat affect" as valid neutral
   - Add "assertive" distinct from "angry"
   - Allow multi-label annotations for ambiguous samples

---

## Phase 3: Evaluation & Documentation

### 3.1 Before/After Comparison

**Metrics Table:**
| Metric | Before | After Calibration | After Thresholding | Combined |
|--------|--------|-------------------|-------------------|----------|
| Overall Accuracy | | | | |
| Demographic Parity (Gender) | | | | |
| Demographic Parity (Ethnicity) | | | | |
| Demographic Parity (Region) | | | | |
| Worst-case Disparity | | | | |
| False Positive Rate (angry) | | | | |

### 3.2 Trade-off Analysis

Document the trade-offs between:
- **Accuracy vs Fairness:** Does improving fairness reduce accuracy?
- **Group Fairness vs Individual Fairness:** Do group-level fixes hurt individuals?
- **Different Fairness Metrics:** Can we satisfy all metrics simultaneously?

### 3.3 Visualizations to Create

1. **Emotion distribution by demographic** (bar charts)
2. **Demographic parity heatmap** (emotions × demographics)
3. **Intersectional disparity chart** (grouped bar chart)
4. **Before/after calibration comparison** (side-by-side)
5. **ROC curves by demographic group** (if confidence scores available)
6. **Confusion matrices** (overall and by demographic)

---

## Phase 4: Final Documentation (5-8 pages)

### Suggested Structure

**Page 1: Executive Summary**
- Key findings (3-5 bullet points)
- Most significant bias patterns
- Recommended priority actions

**Pages 2-3: Methodology**
- Datasets used (Valence samples + IDEA dialects)
- Fairness metrics defined
- Analysis approach

**Pages 3-5: Findings**
- Baseline accuracy results
- Demographic bias patterns
- Intersectional analysis
- Specific harmful patterns identified

**Pages 5-7: Mitigation Strategies**
- Post-hoc calibration (results + code)
- Confidence thresholding (results + code)
- Reweighting recommendations
- Data augmentation suggestions

**Page 7-8: Deployment Recommendations**
- Immediate actions (quick wins)
- Medium-term improvements
- Long-term architectural changes
- Monitoring recommendations

---

## Checklist

### Before API Key
- [x] Set up notebook structure
- [x] Load and explore IDEA demographic data
- [x] Load Valence sample metadata
- [x] Implement fairness metric functions
- [x] Implement mitigation strategy functions
- [x] Create visualization templates
- [ ] Review this plan document

### After API Key
- [ ] Run Valence samples through API (accuracy baseline)
- [ ] Run IDEA samples through API (bias analysis)
- [ ] Calculate all fairness metrics
- [ ] Apply mitigation strategies
- [ ] Evaluate before/after improvements
- [ ] Generate all visualizations
- [ ] Write 5-8 page documentation
- [ ] Review and polish notebook

### Final Deliverables
- [ ] `valence_bias_analysis.ipynb` - Complete notebook with analysis
- [ ] `FINAL_REPORT.md` or `.pdf` - 5-8 page documentation
- [ ] `fairness_metrics.csv` - Raw metrics data
- [ ] `recommendations.md` - Deployment recommendations
- [ ] Visualizations (PNG files)

---

## Key References

- **Fairness Metrics Guide** - `Bias_Bounty_Materials/Fairness Metrics Guide.docx`
- **Dataset Description** - `Bias_Bounty_Materials/Dataset Description.docx`
- **Submission Guide** - `Bias_Bounty_Materials/Accessibility Bias Bounty Submission Guide.docx`
- **AI Fairness 360** - IBM's fairness toolkit (reference implementation)
- **"Gender Shades"** - Buolamwini & Gebru, 2018 (intersectional AI audit methodology)

---

## Timeline Estimate

| Phase | Tasks | Estimated Time |
|-------|-------|----------------|
| Phase 1 | Baseline analysis | 2-3 hours |
| Phase 2 | Mitigation implementation | 3-4 hours |
| Phase 3 | Evaluation & visualization | 2-3 hours |
| Phase 4 | Documentation | 3-4 hours |
| **Total** | | **10-14 hours** |

---

*Last updated: January 2025*
