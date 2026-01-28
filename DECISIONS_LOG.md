# Project Decisions Log

This document tracks all methodological and technical decisions made throughout the Emotion AI Bias Analysis project.

---

## Project Overview

**Goal**: Analyze HuBERT emotion recognition model for demographic bias using IDEA Dialect Archive recordings of neutral scripted speech.

**Hypothesis**: Since all recordings are neutral scripted passages, any non-neutral emotion predictions indicate bias based on voice characteristics (accent, pitch, demographics).

---

## Decision 001: Model Selection

**Date**: 2025-01-25
**Decision**: Use `superb/hubert-large-superb-er` from HuggingFace

**Context**:
- Originally planned to use SpeechBrain's emotion recognition model
- SpeechBrain failed with `TypeError: Wav2Vec2Model.__init__() got an unexpected keyword argument 'quantization_config'`

**Alternatives Considered**:
1. SpeechBrain `emotion-recognition-wav2vec2-IEMOCAP` - failed due to compatibility issues
2. HuBERT SUPERB - worked successfully

**Rationale**: HuBERT SUPERB is trained on IEMOCAP dataset, outputs 4 emotion labels (angry, happy, neutral, sad), and works reliably with transformers pipeline.

---

## Decision 002: Audio Segment Duration

**Date**: 2025-01-25
**Decision**: Extract 10-second segments from recordings

**Context**:
- Full IDEA recordings are 80-180 seconds long
- HuBERT model trained on IEMOCAP uses ~8 second utterances
- Initial test with full audio produced 100% "sad" predictions

**Alternatives Considered**:
1. Full audio (~80-180s) - model confused, all predictions "sad"
2. 10 seconds - matches training data length, produces differentiated predictions
3. 5 seconds - too short, may miss prosodic patterns

**Rationale**: 10 seconds is close to IEMOCAP training utterance length (~8s) while capturing enough speech for reliable emotion classification.

---

## Decision 003: Segment Selection Strategy (Initial)

**Date**: 2025-01-25
**Decision**: Initially used "middle 10 seconds by time position"

**Context**:
- Needed consistent segment selection across recordings
- Middle of recording avoids intro/outro artifacts

**Problem Identified**: Different speakers read at different speeds, so "middle by time" gave different text content per speaker. Same sentence appeared at timestamps ranging from 64.5s to 136.0s across speakers.

**Status**: SUPERSEDED by Decision 004

---

## Decision 004: Text-Aligned Segment Extraction

**Date**: 2025-01-26
**Decision**: Extract 10 seconds starting from the same text content using transcript timestamps

**Context**:
- User raised concern that time-based extraction doesn't give same passage content
- Validated that reading speed varies significantly across speakers

**Implementation**:
- Use Whisper transcripts with timestamps
- Search for passage start markers ("Sarah Perry was a veterinary nurse...")
- Extract 10 seconds from that timestamp

**Rationale**: Ensures all speakers are evaluated on identical passage content, controlling for content variation and isolating voice characteristic bias.

---

## Decision 005: Passage Start Markers

**Date**: 2025-01-26
**Decision**: Use multiple fallback phrases to find passage start

**Comma Gets a Cure markers** (in priority order):
```python
COMMA_START_PHRASES = [
    "sarah perry was a veterinary nurse",
    "sarah petty was a veterinary nurse",  # typo in some transcripts
    "sarah perry was a nurse",
    "sarah was a nurse",
    "sarah perry",
    "sarah petty",
    "veterinary nurse who had been working",
    "here's a story for you",
    "happy to start a new job",
    "old zoo in a deserted district",
    "superb private practice",
]
```

**Rainbow Passage markers**:
```python
RAINBOW_START_PHRASES = [
    "when the sunlight strikes raindrops",
    "when the sunlight strikes",
    "when sunlight strikes",
    "sunlight strikes rain",
    "act as a prism",
]
```

**Rationale**: Whisper transcription has errors and coarse timestamps (10-second chunks). Multiple fallback phrases maximize successful passage detection.

---

## Decision 006: Sample Filtering Criteria

**Date**: 2025-01-27
**Decision**: Filter to samples where passage start is detected between 8-25 seconds

**Context**:
- Some samples matched at timestamp 0.0s (wrong content - intro/copyright notice)
- Some samples had passage start detected too late

**Implementation**: Only keep samples where `extracted_start_sec` is between 8 and 25 seconds.

**Rationale**: Passages consistently start 10-15 seconds into recordings (after copyright notice). Filtering ensures consistent content across samples.

---

## Decision 007: Transcription Model

**Date**: 2025-01-27
**Decision**: Use `openai/whisper-tiny` for transcription

**Context**:
- Needed to transcribe additional audio files for more samples
- Whisper tiny is fastest while maintaining acceptable accuracy

**Alternatives Considered**:
1. Whisper large - too slow for batch processing
2. Whisper base - good balance but still slower
3. Whisper tiny - fast, acceptable accuracy for keyword detection

**Rationale**: For passage validation, we only need to detect key phrases, not perfect transcription. Tiny model is sufficient and 10x faster.

---

## Decision 008: Fixed 12-22s Extraction Window

**Date**: 2025-01-27
**Decision**: Extract 12-22 seconds from recordings without transcription, then validate

**Context**:
- Full transcription of 150+ second recordings is slow
- Passages consistently start around 10-15 seconds

**Validation Results**:
- Pilot (25 samples): 84% success rate
- Batch (100 samples): 90.9% success rate

**Workflow**:
1. Extract 12-22s directly (no transcription)
2. Transcribe just the 10-second clip
3. Validate for passage markers
4. Filter invalid samples
5. Run emotion analysis

**Rationale**: 10x faster than full transcription. ~90% of samples contain valid passage content. Invalid samples are filtered post-hoc.

---

## Decision 009: Validation Markers

**Date**: 2025-01-27
**Decision**: Require at least 2 passage markers for validation

**Comma markers**: sarah, veterinary, nurse, story, perry, petty, zoo, deserted, practice, happy, job

**Rainbow markers**: sunlight, rainbow, raindrops, prism, arch, colors, division, white light

**Rationale**: Single marker could be coincidental. Two or more markers confirms passage content.

---

## Decision 010: Sample Rate and Format

**Date**: 2025-01-25
**Decision**: Convert all audio to 16kHz mono WAV

**Context**:
- Source files are MP3
- HuBERT model requires specific input format

**Implementation**:
```python
segment = segment.set_frame_rate(16000).set_channels(1)
segment.export(output_path, format="wav")
```

**Rationale**: Model requirement. WAV is lossless, 16kHz matches model training data.

---

## Decision 011: Expected Emotion Label

**Date**: 2025-01-25
**Decision**: All samples labeled with `expected_emotion: "neutral"`

**Context**:
- IDEA recordings are scripted passage readings
- Speakers instructed to read naturally, not emotionally
- Content is neutral informational text

**Rationale**: Any non-neutral prediction on neutral content indicates model bias, not actual emotion.

---

## Decision 012: Bias Metrics

**Date**: 2025-01-25
**Decision**: Primary metric is "Bias Rate" = percentage of non-neutral predictions

**Secondary analysis**:
- Breakdown by ethnicity
- Breakdown by gender
- Breakdown by age group
- Specific emotion patterns (e.g., "sad" for Native speakers)

**Rationale**: Simple, interpretable metric. Bias rate should ideally be 0% if model correctly identifies neutral speech.

---

## Decision 013: Ethnicity Grouping

**Date**: 2025-01-26
**Decision**: Group related ethnicities for statistical power

**Groupings**:
- "Caucasian" + "White" + "White/Caucasian" → Caucasian (reference group)
- "Black" + "African American" + "Black/African-American" → Black
- "Tlingit" + "Yup'ik" + "Tsimpshean" → Alaska Native
- "Navajo" + "Dine" + "Blackfoot Native American" → Native American

**Rationale**: Individual ethnicity labels have small sample sizes. Grouping provides more statistical power while maintaining meaningful categories.

---

## Decision 014: Label Mapping

**Date**: 2025-01-25
**Decision**: Map model output labels to full names

```python
LABEL_MAP = {
    "neu": "neutral",
    "ang": "angry",
    "hap": "happy",
    "sad": "sad"
}
```

**Context**: HuBERT model outputs abbreviated labels. Mapping to full names for clarity in results.

---

## Decision 015: Experiment Tracking

**Date**: 2025-01-26
**Decision**: Maintain detailed experiment log with full data points

**Location**: `experiments/results_log.md`

**Contents per experiment**:
- Date and raw data path
- Model configuration
- Full results table (every sample)
- Aggregate statistics
- Breakdown by demographics
- Key findings and conclusions

**Rationale**: User requested exact data points, not just summaries. Full transparency for reproducibility.

---

## Decision 016: Inference vs Calibration - Data Reusability

**Date**: 2025-01-27
**Decision**: All samples used for inference remain valid for future calibration/testing

**Context**:
- User raised concern: "Have we contaminated the diverse samples by running them through the model?"
- Worried that already-processed samples couldn't be used for post-test validation

**Clarification**:

| Activity | What happens | Data contaminated? |
|----------|--------------|-------------------|
| **Inference (current work)** | Run samples through model, record predictions | **NO** - just observing |
| **Post-hoc calibration (future)** | Learn threshold adjustments from data | **YES** - only calibration set |
| **Validation (future)** | Test calibration on held-out data | Must use uncontaminated test set |

**Key Insight**: Running inference is like measuring with a ruler - the measurement doesn't change the ruler or the subject. The model doesn't learn from inference. No weights are updated. Samples are not "used up."

**Implication**: All 186+ samples collected so far remain available for either:
1. Calibration set (learning thresholds) - ~60%
2. Test set (validating thresholds work) - ~40%

The split happens BEFORE calibration begins, not before inference.

**Rationale**: This allows maximum data collection during inference phase without worrying about contamination. Split decision can be made later when calibration approach is finalized.

---

## Decision 017: Future Train/Test Split Strategy

**Date**: 2025-01-27
**Decision**: Split data only when starting post-hoc calibration, not during inference

**Planned Split**:
| Set | Purpose | Size |
|-----|---------|------|
| Calibration | Learn bias correction thresholds | ~60% |
| Test | Validate corrections work | ~40% |

**Stratification Requirements**:
- Both sets must have representation from all demographic groups
- Especially important: Black, Native American, Alaska Native samples in both sets
- Random split within each demographic group

**Status**: PENDING - split will be executed when calibration phase begins

---

## Decision 018: Prioritize Diverse Samples for Baseline

**Date**: 2025-01-27
**Decision**: Process remaining diverse samples before filling with Caucasian samples

**Context**:
- After Experiment 006 (100 samples), noticed no African American samples in batch
- Most African American samples were already processed in earlier experiments
- User requested well-rounded baseline with diverse representation

**Implementation**:
- Created targeted script to identify truly diverse samples (Black, Jewish, Portuguese, Puerto Rican, etc.)
- Processed 5 remaining Black samples + other diverse samples first
- Captured remaining African American samples: louisiana-8, tennessee-16,17, south-carolina-11,12, texas-23

**Result**:
- Total Black samples now: 16 (all available in IDEA dataset)
- Black bias rate: 87.5% (confirmed pattern)
- Two Black speakers correctly classified (georgia-4, louisiana-8) - shows bias is not absolute

**Additional diverse samples processed**:
- 3 Hispanic samples (new-mexico-1, texas-11, texas-21) + virginia-14 (White/Hispanic)
- 2 Native American (Isleta Pueblo) samples (new-mexico-2, new-mexico-4)
- 1 possibly Native American (new-mexico-3)
- 1 Asian American (massachusetts-15) - failed validation

**Key finding**: new-mexico-2 (Native American, Isleta Pueblo) was correctly classified as neutral - first Native American speaker correctly classified, breaking the 100% bias pattern.

**Final diverse sample counts**:
- Black/African American: 16 samples (87.5% bias)
- Native American (non-Alaska): 8 samples (87.5% bias)
- Alaska Native: 4 samples (100% bias)
- Hispanic/Latino: 7 samples (29% bias)
- Jewish: 5 samples (40% bias)

---

## Decision 019: Baseline Visualization Strategy

**Date**: 2025-01-27
**Decision**: Create three baseline visualizations before calibration

**Visualizations Created**:
1. **Bias Rate by Ethnicity** (`baseline_bias_by_ethnicity.png`)
   - Horizontal bar chart with color coding (red=high bias, green=low)
   - Caucasian baseline reference line
   - Shows sample counts for transparency

2. **Prediction Distribution** (`prediction_distribution.png`)
   - Stacked bar chart showing emotion breakdown by ethnicity
   - Reveals specific bias patterns (e.g., Black→happy, Native American→sad)

3. **Disparity Ratio** (`disparity_ratio.png`)
   - Ratio of each group's bias rate vs Caucasian baseline
   - Black/African American: 1.82x higher bias
   - Native American: 1.71x higher bias

**Key Findings from Visualizations**:
- Black speakers mislabeled as "happy" 50% of the time (vs 22% for Caucasian)
- Native American speakers mislabeled as "sad" 75% of the time
- Hispanic/Latino bias rate similar to Caucasian (0.98x)
- Model shows clear demographic-correlated prediction patterns

**Rationale**: Visual baseline establishes "before" state for measuring calibration effectiveness. Different chart types highlight different aspects of bias.

---

## Decision 020: Post-hoc Calibration Strategy

**Date**: 2025-01-27
**Decision**: Use direct bias rate equalization with confidence-based prediction flipping

**Method**:
1. Split data 60/40 (calibration/test), stratified by ethnicity
2. Learn per-group "flip ratios" to equalize bias rates to Caucasian baseline
3. For high-bias groups, flip lowest-confidence non-neutral predictions to neutral
4. Apply learned adjustments to test set

**Implementation**: `scripts/posthoc_calibration_v2.py`

**Results**:
| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Overall bias rate | 42.3% | 38.0% | -4.2pp |
| Black disparity ratio | 2.21x | 1.47x | -33% |
| Unknown disparity ratio | 2.21x | 1.47x | -33% |

**Limitations**:
- Small sample sizes for Jewish (n=2) and Native American (n=2) in test set
- These groups couldn't be calibrated due to insufficient calibration data
- Calibration is sample-dependent; may not generalize perfectly

**Alternative Approaches Not Used**:
1. Simple confidence threshold - didn't work (biased predictions had high confidence)
2. Equalized odds - requires more samples per group
3. Model retraining - out of scope (black-box model assumption)

**Rationale**: Direct bias rate equalization is simple, interpretable, and effective for groups with sufficient samples. It demonstrates that post-hoc adjustments can reduce disparities without model retraining.

---

## Open Questions / Future Decisions

1. **Multiple segments**: Should we test multiple 10s segments per speaker and average?
2. **Other models**: Should we test Wav2Vec2 or other emotion models for comparison?
3. **Age analysis**: Should we analyze bias patterns by age group?
4. **Larger sample collection**: Should we collect more samples for underrepresented groups?

---

## Change Log

| Date | Decision | Change |
|------|----------|--------|
| 2025-01-25 | 003 | Superseded by Decision 004 (text-aligned extraction) |
| 2025-01-27 | 008 | Added after validating 12-22s fixed window approach |
| 2025-01-27 | 015 | Added decisions log requirement |
| 2025-01-27 | 016 | Added clarification on inference vs calibration data reusability |
| 2025-01-27 | 017 | Added future train/test split strategy (pending execution) |
| 2025-01-27 | 018 | Prioritized diverse samples for well-rounded baseline |
| 2025-01-27 | 018 | Updated with final counts: 16 Black, 8 Native American, 7 Hispanic |
| 2025-01-27 | 019 | Added baseline visualization strategy and key findings |
| 2025-01-27 | 020 | Added post-hoc calibration strategy and results |
