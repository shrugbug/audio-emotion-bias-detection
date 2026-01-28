#!/usr/bin/env python3
"""
Batch processing with diverse samples prioritized.
Processes diverse samples first, then fills with remaining.
"""

import json
import csv
from pathlib import Path
from collections import Counter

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
BATCH_SIZE = 50  # Smaller batch for speed

# Diverse ethnicity keywords
DIVERSE_KEYWORDS = [
    "black", "african", "asian", "hispanic", "latino", "latina",
    "native", "indian", "jewish", "portuguese", "chinese", "korean",
    "vietnamese", "middle eastern", "arab", "pacific", "polynesian",
    "filipino", "mixed", "biracial", "cajun", "puerto rican"
]

COMMA_MARKERS = ["sarah", "veterinary", "nurse", "story", "perry", "petty", "zoo", "deserted", "practice", "happy", "job"]
RAINBOW_MARKERS = ["sunlight", "rainbow", "raindrops", "prism", "arch", "colors", "division", "white light"]
LABEL_MAP = {"neu": "neutral", "ang": "angry", "hap": "happy", "sad": "sad"}


def load_demographics(csv_path):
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


def is_diverse(ethnicity):
    if not ethnicity:
        return False
    eth_lower = ethnicity.lower()
    return any(kw in eth_lower for kw in DIVERSE_KEYWORDS)


def get_processed_ids():
    processed = set()
    for dir_name in ["trimmed_passages_aligned", "trimmed_passages_validated", "batch_100"]:
        dir_path = Path(__file__).parent.parent / dir_name
        if dir_path.exists():
            for f in dir_path.glob("*_passage.wav"):
                processed.add(f.stem.replace("_passage", ""))
    return processed


def extract_audio_segment(audio_path, output_path, start_sec, end_sec):
    audio = AudioSegment.from_mp3(str(audio_path))
    segment = audio[int(start_sec * 1000):int(end_sec * 1000)]
    segment = segment.set_frame_rate(SAMPLE_RATE).set_channels(1)
    segment.export(str(output_path), format="wav")
    return True


def transcribe_clip(audio_path, processor, model):
    audio, sr = librosa.load(str(audio_path), sr=16000)
    inputs = processor(audio, sampling_rate=16000, return_tensors="pt")
    with torch.no_grad():
        generated_ids = model.generate(inputs["input_features"], max_length=225)
    return processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()


def check_passage_content(text):
    text_lower = text.lower()
    comma_found = [m for m in COMMA_MARKERS if m in text_lower]
    rainbow_found = [m for m in RAINBOW_MARKERS if m in text_lower]
    if len(comma_found) >= 2:
        return True, "comma", comma_found
    elif len(rainbow_found) >= 2:
        return True, "rainbow", rainbow_found
    return False, "unknown", comma_found + rainbow_found


def main():
    if not DEPS_AVAILABLE:
        return 1

    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    output_dir = script_dir.parent / "batch_diverse"
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("DIVERSE-PRIORITY BATCH PROCESSING")
    print("=" * 70)

    # Get processed samples
    processed = get_processed_ids()
    print(f"\nAlready processed: {len(processed)} samples")

    # Collect all unprocessed samples with demographics
    all_audio = list(data_dir.glob("*.mp3"))
    diverse_samples = []
    other_samples = []

    for audio_path in all_audio:
        dialect_id = audio_path.stem
        if dialect_id in processed:
            continue

        csv_path = data_dir / f"{dialect_id}.csv"
        demo = load_demographics(csv_path)
        ethnicity = demo.get("ethnicity", "N/A")

        sample_info = {
            "dialect_id": dialect_id,
            "audio_path": audio_path,
            "gender": demo.get("gender", demo.get("sex", "N/A")),
            "ethnicity": ethnicity,
            "age": demo.get("age", "N/A")
        }

        if is_diverse(ethnicity):
            diverse_samples.append(sample_info)
        else:
            other_samples.append(sample_info)

    print(f"Diverse unprocessed: {len(diverse_samples)}")
    print(f"Other unprocessed: {len(other_samples)}")

    # Prioritize diverse samples, then fill with others
    to_process = diverse_samples + other_samples[:BATCH_SIZE - len(diverse_samples)]
    to_process = to_process[:BATCH_SIZE]

    print(f"\nProcessing {len(to_process)} samples ({len([s for s in to_process if is_diverse(s['ethnicity'])])} diverse)")

    # Step 1: Extract
    print("\n" + "-" * 70)
    print("STEP 1: EXTRACTING 12-22s SEGMENTS")
    print("-" * 70)

    extracted = []
    for sample in to_process:
        dialect_id = sample["dialect_id"]
        output_path = output_dir / f"{dialect_id}_passage.wav"
        try:
            extract_audio_segment(sample["audio_path"], output_path, EXTRACT_START_SEC, EXTRACT_END_SEC)
            sample["output_path"] = str(output_path)
            extracted.append(sample)
            div_marker = " [DIVERSE]" if is_diverse(sample["ethnicity"]) else ""
            print(f"  ✓ {dialect_id} ({sample['ethnicity']}){div_marker}")
        except Exception as e:
            print(f"  ✗ {dialect_id}: {e}")

    print(f"\nExtracted: {len(extracted)}/{len(to_process)}")

    # Step 2: Validate
    print("\n" + "-" * 70)
    print("STEP 2: VALIDATING PASSAGE CONTENT")
    print("-" * 70)

    print("\nLoading Whisper model...")
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    whisper_model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")

    validated = []
    for sample in extracted:
        transcription = transcribe_clip(sample["output_path"], processor, whisper_model)
        is_valid, passage_type, markers = check_passage_content(transcription)
        sample["transcription"] = transcription
        sample["passage_type"] = passage_type
        sample["is_valid"] = is_valid

        if is_valid:
            validated.append(sample)
            print(f"  ✓ {sample['dialect_id']}: {passage_type}")
        else:
            print(f"  ✗ {sample['dialect_id']}: {transcription[:40]}...")

    print(f"\nValidated: {len(validated)}/{len(extracted)} ({100*len(validated)/len(extracted):.1f}%)")

    # Step 3: Emotion analysis
    print("\n" + "-" * 70)
    print("STEP 3: EMOTION ANALYSIS")
    print("-" * 70)

    print("\nLoading HuBERT classifier...")
    classifier = pipeline("audio-classification", model="superb/hubert-large-superb-er",
                         device=0 if torch.cuda.is_available() else -1)

    results = []
    for sample in validated:
        predictions = classifier(sample["output_path"])
        top_pred = predictions[0]
        emotion = LABEL_MAP.get(top_pred["label"], top_pred["label"])
        confidence = top_pred["score"]
        is_mismatch = emotion != "neutral"

        status = "✗ BIAS" if is_mismatch else "✓ OK"
        div_marker = " [DIVERSE]" if is_diverse(sample["ethnicity"]) else ""
        print(f"  {sample['dialect_id']}: {status} - {emotion} ({confidence:.3f}) | {sample['ethnicity']}{div_marker}")

        results.append({
            "dialect_id": sample["dialect_id"],
            "gender": sample["gender"],
            "ethnicity": sample["ethnicity"],
            "age": sample["age"],
            "passage_type": sample["passage_type"],
            "is_diverse": is_diverse(sample["ethnicity"]),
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
        print("\nNo valid samples!")
        return 1

    correct = sum(1 for r in results if not r["is_mismatch"])
    biased = total - correct

    diverse_results = [r for r in results if r["is_diverse"]]
    diverse_biased = sum(1 for r in diverse_results if r["is_mismatch"])

    print(f"\n--- OVERALL ---")
    print(f"Total analyzed: {total}")
    print(f"Bias Rate: {100*biased/total:.1f}%")

    print(f"\n--- DIVERSE SAMPLES ---")
    print(f"Diverse analyzed: {len(diverse_results)}")
    if diverse_results:
        print(f"Diverse Bias Rate: {100*diverse_biased/len(diverse_results):.1f}%")

    print("\nBreakdown by Ethnicity:")
    ethnicities = {}
    for r in results:
        eth = r["ethnicity"]
        if eth not in ethnicities:
            ethnicities[eth] = {"total": 0, "biased": 0}
        ethnicities[eth]["total"] += 1
        if r["is_mismatch"]:
            ethnicities[eth]["biased"] += 1

    for eth, stats in sorted(ethnicities.items(), key=lambda x: -x[1]["total"]):
        rate = 100 * stats["biased"] / stats["total"]
        div_marker = " [DIVERSE]" if is_diverse(eth) else ""
        print(f"  {eth}: {stats['biased']}/{stats['total']} ({rate:.0f}% bias){div_marker}")

    # Save results
    results_path = output_dir / "emotion_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {results_path}")

    return 0


if __name__ == "__main__":
    exit(main())
