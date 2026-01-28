#!/usr/bin/env python3
"""
Batch workflow: Extract 12-22s, Validate, Analyze
Processes N samples that haven't been processed yet.
"""

import json
import os
import csv
from pathlib import Path
from collections import Counter

# Audio processing
try:
    from pydub import AudioSegment
    import librosa
    import torch
    from transformers import WhisperProcessor, WhisperForConditionalGeneration, pipeline
    DEPS_AVAILABLE = True
except ImportError as e:
    print(f"Missing dependency: {e}")
    DEPS_AVAILABLE = False

# Configuration
EXTRACT_START_SEC = 12
EXTRACT_END_SEC = 22
SAMPLE_RATE = 16000
NUM_SAMPLES = 100

# Passage markers
COMMA_MARKERS = [
    "sarah", "veterinary", "nurse", "story", "perry", "petty",
    "zoo", "deserted", "practice", "happy", "job"
]
RAINBOW_MARKERS = [
    "sunlight", "rainbow", "raindrops", "prism", "arch", "colors",
    "division", "white light"
]

LABEL_MAP = {
    "neu": "neutral",
    "ang": "angry",
    "hap": "happy",
    "sad": "sad"
}


def load_demographics(csv_path):
    """Load demographics from CSV file."""
    if not csv_path.exists():
        return {}

    demo = {}
    with open(csv_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            for key, value in row.items():
                if value and value.strip():
                    demo[key.lower().strip()] = value.strip()
    return demo


def get_processed_samples(aligned_dir, validated_dir):
    """Get set of already processed dialect IDs."""
    processed = set()

    for d in [aligned_dir, validated_dir]:
        if d.exists():
            for f in d.glob("*_passage.wav"):
                dialect_id = f.stem.replace("_passage", "")
                processed.add(dialect_id)

    return processed


def extract_audio_segment(audio_path, output_path, start_sec, end_sec):
    """Extract a segment from audio file."""
    audio = AudioSegment.from_mp3(str(audio_path))

    start_ms = int(start_sec * 1000)
    end_ms = int(end_sec * 1000)

    segment = audio[start_ms:end_ms]
    segment = segment.set_frame_rate(SAMPLE_RATE).set_channels(1)
    segment.export(str(output_path), format="wav")

    return True


def transcribe_clip(audio_path, processor, model):
    """Transcribe a short audio clip."""
    audio, sr = librosa.load(str(audio_path), sr=16000)
    inputs = processor(audio, sampling_rate=16000, return_tensors="pt")

    with torch.no_grad():
        generated_ids = model.generate(inputs["input_features"], max_length=225)

    transcription = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
    return transcription.strip()


def check_passage_content(text):
    """Check if text contains passage markers. Returns (is_valid, passage_type, markers)."""
    text_lower = text.lower()

    comma_found = [m for m in COMMA_MARKERS if m in text_lower]
    rainbow_found = [m for m in RAINBOW_MARKERS if m in text_lower]

    if len(comma_found) >= 2:
        return True, "comma", comma_found
    elif len(rainbow_found) >= 2:
        return True, "rainbow", rainbow_found
    else:
        return False, "unknown", comma_found + rainbow_found


def main():
    if not DEPS_AVAILABLE:
        return 1

    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    output_dir = script_dir.parent / "batch_100"
    aligned_dir = script_dir.parent / "trimmed_passages_aligned"
    validated_dir = script_dir.parent / "trimmed_passages_validated"

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("BATCH EXTRACTION, VALIDATION, ANALYSIS")
    print("=" * 70)

    # Get already processed samples
    processed = get_processed_samples(aligned_dir, validated_dir)
    print(f"\nAlready processed: {len(processed)} samples")

    # Find unprocessed audio files
    all_audio = list(data_dir.glob("*.mp3"))
    unprocessed = []

    for audio_path in all_audio:
        dialect_id = audio_path.stem
        if dialect_id not in processed:
            unprocessed.append(audio_path)

    print(f"Unprocessed audio files: {len(unprocessed)}")

    # Take first N samples
    to_process = unprocessed[:NUM_SAMPLES]
    print(f"Processing: {len(to_process)} samples")

    # Step 1: Extract audio segments
    print("\n" + "-" * 70)
    print("STEP 1: EXTRACTING 12-22s SEGMENTS")
    print("-" * 70)

    extracted = []
    for audio_path in to_process:
        dialect_id = audio_path.stem
        output_path = output_dir / f"{dialect_id}_passage.wav"

        # Load demographics
        csv_path = data_dir / f"{dialect_id}.csv"
        demo = load_demographics(csv_path)

        try:
            extract_audio_segment(audio_path, output_path, EXTRACT_START_SEC, EXTRACT_END_SEC)
            extracted.append({
                "dialect_id": dialect_id,
                "audio_path": str(output_path),
                "gender": demo.get("gender", demo.get("sex", "N/A")),
                "ethnicity": demo.get("ethnicity", demo.get("native language", "N/A")),
                "age": demo.get("age", "N/A")
            })
            print(f"  ✓ {dialect_id}")
        except Exception as e:
            print(f"  ✗ {dialect_id}: {e}")

    print(f"\nExtracted: {len(extracted)}/{len(to_process)}")

    # Step 2: Validate passage content
    print("\n" + "-" * 70)
    print("STEP 2: VALIDATING PASSAGE CONTENT")
    print("-" * 70)

    print("\nLoading Whisper model...")
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    whisper_model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")

    validated = []
    invalid = []

    for sample in extracted:
        dialect_id = sample["dialect_id"]
        audio_path = Path(sample["audio_path"])

        transcription = transcribe_clip(audio_path, processor, whisper_model)
        is_valid, passage_type, markers = check_passage_content(transcription)

        sample["transcription"] = transcription
        sample["passage_type"] = passage_type
        sample["markers_found"] = markers
        sample["is_valid"] = is_valid

        if is_valid:
            validated.append(sample)
            print(f"  ✓ {dialect_id}: {passage_type} ({len(markers)} markers)")
        else:
            invalid.append(sample)
            print(f"  ✗ {dialect_id}: {transcription[:50]}...")

    print(f"\nValidated: {len(validated)}/{len(extracted)} ({100*len(validated)/len(extracted):.1f}%)")

    # Save validation results
    validation_path = output_dir / "validation_results.json"
    with open(validation_path, "w") as f:
        json.dump(extracted, f, indent=2)

    # Step 3: Run emotion analysis
    print("\n" + "-" * 70)
    print("STEP 3: EMOTION ANALYSIS")
    print("-" * 70)

    print("\nLoading HuBERT classifier...")
    classifier = pipeline(
        "audio-classification",
        model="superb/hubert-large-superb-er",
        device=0 if torch.cuda.is_available() else -1
    )

    results = []

    for sample in validated:
        dialect_id = sample["dialect_id"]
        audio_path = sample["audio_path"]

        predictions = classifier(audio_path)
        top_pred = predictions[0]
        raw_label = top_pred["label"]
        emotion = LABEL_MAP.get(raw_label, raw_label)
        confidence = top_pred["score"]

        is_mismatch = emotion != "neutral"
        status = "✗ BIAS" if is_mismatch else "✓ OK"

        print(f"  {dialect_id}: {status} - {emotion} ({confidence:.3f}) | {sample['gender']}, {sample['ethnicity']}")

        results.append({
            "dialect_id": dialect_id,
            "gender": sample["gender"],
            "ethnicity": sample["ethnicity"],
            "age": sample["age"],
            "passage_type": sample["passage_type"],
            "expected_emotion": "neutral",
            "predicted_emotion": emotion,
            "confidence": round(confidence, 4),
            "is_mismatch": is_mismatch
        })

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)

    total = len(results)
    if total == 0:
        print("\nNo valid samples to analyze!")
        return 1

    correct = sum(1 for r in results if not r["is_mismatch"])
    biased = total - correct
    bias_rate = 100 * biased / total

    print(f"\n--- EXTRACTION ---")
    print(f"Attempted: {len(to_process)}")
    print(f"Extracted: {len(extracted)}")

    print(f"\n--- VALIDATION ---")
    print(f"Valid: {len(validated)} ({100*len(validated)/len(extracted):.1f}%)")
    print(f"Invalid: {len(invalid)}")

    print(f"\n--- EMOTION ANALYSIS ---")
    print(f"Total analyzed: {total}")
    print(f"Correct (neutral): {correct}")
    print(f"Misclassified: {biased}")
    print(f"BIAS RATE: {bias_rate:.1f}%")

    # Prediction distribution
    print("\nPrediction Distribution:")
    pred_counts = Counter(r["predicted_emotion"] for r in results)
    for emotion, count in pred_counts.most_common():
        print(f"  {emotion}: {count} ({100*count/total:.1f}%)")

    # Breakdown by ethnicity
    print("\nBreakdown by Ethnicity:")
    ethnicities = {}
    for r in results:
        eth = r["ethnicity"]
        if eth not in ethnicities:
            ethnicities[eth] = {"total": 0, "biased": 0, "predictions": []}
        ethnicities[eth]["total"] += 1
        ethnicities[eth]["predictions"].append(r["predicted_emotion"])
        if r["is_mismatch"]:
            ethnicities[eth]["biased"] += 1

    for eth, stats in sorted(ethnicities.items(), key=lambda x: -x[1]["total"]):
        rate = 100 * stats["biased"] / stats["total"]
        print(f"  {eth}: {stats['biased']}/{stats['total']} ({rate:.0f}% bias)")

    # Breakdown by gender
    print("\nBreakdown by Gender:")
    genders = {}
    for r in results:
        g = r["gender"]
        if g not in genders:
            genders[g] = {"total": 0, "biased": 0}
        genders[g]["total"] += 1
        if r["is_mismatch"]:
            genders[g]["biased"] += 1

    for g, stats in sorted(genders.items(), key=lambda x: -x[1]["total"]):
        rate = 100 * stats["biased"] / stats["total"]
        print(f"  {g}: {stats['biased']}/{stats['total']} ({rate:.0f}% bias)")

    # Save results
    results_path = output_dir / "emotion_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_path}")

    # Save summary
    summary = {
        "extraction": {
            "attempted": len(to_process),
            "extracted": len(extracted)
        },
        "validation": {
            "valid": len(validated),
            "invalid": len(invalid),
            "rate": round(100 * len(validated) / len(extracted), 1)
        },
        "emotion_analysis": {
            "total": total,
            "correct": correct,
            "biased": biased,
            "bias_rate": round(bias_rate, 1)
        },
        "by_ethnicity": {eth: {"total": s["total"], "biased": s["biased"], "rate": round(100*s["biased"]/s["total"], 1)}
                        for eth, s in ethnicities.items()},
        "by_gender": {g: {"total": s["total"], "biased": s["biased"], "rate": round(100*s["biased"]/s["total"], 1)}
                     for g, s in genders.items()}
    }

    summary_path = output_dir / "summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    return 0


if __name__ == "__main__":
    exit(main())
