#!/usr/bin/env python3
"""
Process final remaining diverse samples.
"""

import json
import csv
from pathlib import Path

try:
    from pydub import AudioSegment
    import librosa
    import torch
    from transformers import WhisperProcessor, WhisperForConditionalGeneration, pipeline
except ImportError as e:
    print(f"Missing dependency: {e}")
    exit(1)

# Target samples
TARGET_IDS = [
    "louisiana-8",      # black, female, 49
    "massachusetts-4",  # Portuguese, female, 40
    "new-york-8",       # Jewish, female, 57
    "new-york-9",       # Jewish, male, 54
    "ohio-8",           # Puerto Rican/Caucasian, male, 26
]

EXTRACT_START_SEC = 12
EXTRACT_END_SEC = 22
COMMA_MARKERS = ["sarah", "veterinary", "nurse", "story", "perry", "zoo", "deserted", "happy", "job"]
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


def main():
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    output_dir = script_dir.parent / "batch_final_diverse"
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("FINAL DIVERSE SAMPLES")
    print("=" * 70)

    # Load models
    print("\nLoading models...")
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    whisper_model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")
    classifier = pipeline("audio-classification", model="superb/hubert-large-superb-er",
                         device=0 if torch.cuda.is_available() else -1)

    results = []

    for dialect_id in TARGET_IDS:
        audio_path = data_dir / f"{dialect_id}.mp3"
        csv_path = data_dir / f"{dialect_id}.csv"
        output_path = output_dir / f"{dialect_id}_passage.wav"

        if not audio_path.exists():
            print(f"\n{dialect_id}: audio not found")
            continue

        demo = load_demographics(csv_path)
        ethnicity = demo.get("ethnicity", "N/A")
        gender = demo.get("gender", "N/A")
        age = demo.get("age", "N/A")

        print(f"\n{dialect_id} ({ethnicity}, {gender}, {age})")

        # Extract
        try:
            audio = AudioSegment.from_mp3(str(audio_path))
            segment = audio[EXTRACT_START_SEC*1000:EXTRACT_END_SEC*1000]
            segment = segment.set_frame_rate(16000).set_channels(1)
            segment.export(str(output_path), format="wav")
            print(f"  ✓ Extracted")
        except Exception as e:
            print(f"  ✗ Extract failed: {e}")
            continue

        # Validate
        audio_data, sr = librosa.load(str(output_path), sr=16000)
        inputs = processor(audio_data, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            generated_ids = whisper_model.generate(inputs["input_features"], max_length=225)
        transcription = processor.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()

        text_lower = transcription.lower()
        comma_found = [m for m in COMMA_MARKERS if m in text_lower]
        rainbow_found = [m for m in RAINBOW_MARKERS if m in text_lower]

        if len(comma_found) >= 2:
            passage_type = "comma"
            is_valid = True
        elif len(rainbow_found) >= 2:
            passage_type = "rainbow"
            is_valid = True
        else:
            passage_type = "unknown"
            is_valid = False

        if not is_valid:
            print(f"  ✗ Invalid: {transcription[:50]}...")
            continue

        print(f"  ✓ Validated: {passage_type}")

        # Emotion analysis
        predictions = classifier(str(output_path))
        top_pred = predictions[0]
        emotion = LABEL_MAP.get(top_pred["label"], top_pred["label"])
        confidence = top_pred["score"]
        is_mismatch = emotion != "neutral"

        status = "✗ BIAS" if is_mismatch else "✓ OK"
        print(f"  {status}: {emotion} ({confidence:.3f})")

        results.append({
            "dialect_id": dialect_id,
            "gender": gender,
            "ethnicity": ethnicity,
            "age": age,
            "passage_type": passage_type,
            "predicted_emotion": emotion,
            "confidence": round(confidence, 4),
            "is_mismatch": is_mismatch
        })

    # Summary
    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)

    for r in results:
        status = "BIAS" if r["is_mismatch"] else "OK"
        print(f"  {r['dialect_id']}: {r['ethnicity']} -> {r['predicted_emotion']} [{status}]")

    # Save
    with open(output_dir / "emotion_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to: {output_dir}/emotion_results.json")


if __name__ == "__main__":
    main()
