#!/usr/bin/env python3
"""
Process remaining diverse samples.
"""

import json
from pathlib import Path

try:
    from pydub import AudioSegment
    import librosa
    import torch
    from transformers import WhisperProcessor, WhisperForConditionalGeneration, pipeline
except ImportError as e:
    print(f"Missing dependency: {e}")
    exit(1)

TARGET_SAMPLES = [
    {"id": "massachusetts-15", "ethnicity": "Asian American", "gender": "male", "age": "57"},
    {"id": "new-mexico-1", "ethnicity": "Hispanic", "gender": "female", "age": "70"},
    {"id": "new-mexico-2", "ethnicity": "Native American (Isleta Pueblo)", "gender": "female", "age": "66"},
    {"id": "new-mexico-3", "ethnicity": "Possibly Native American", "gender": "male", "age": "37"},
    {"id": "new-mexico-4", "ethnicity": "Native American (Isleta Pueblo)", "gender": "female", "age": "72"},
    {"id": "texas-11", "ethnicity": "Hispanic", "gender": "male", "age": "22"},
    {"id": "texas-21", "ethnicity": "Hispanic", "gender": "female", "age": "20"},
    {"id": "virginia-14", "ethnicity": "White/Hispanic", "gender": "female", "age": "33"},
]

EXTRACT_START_SEC = 12
EXTRACT_END_SEC = 22
COMMA_MARKERS = ["sarah", "veterinary", "nurse", "story", "perry", "zoo", "deserted", "happy", "job"]
RAINBOW_MARKERS = ["sunlight", "rainbow", "raindrops", "prism", "arch", "colors", "division", "white light"]
LABEL_MAP = {"neu": "neutral", "ang": "angry", "hap": "happy", "sad": "sad"}


def main():
    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    output_dir = script_dir.parent / "batch_remaining_diverse"
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("REMAINING DIVERSE SAMPLES (8)")
    print("=" * 70)

    print("\nLoading models...")
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    whisper_model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")
    classifier = pipeline("audio-classification", model="superb/hubert-large-superb-er",
                         device=0 if torch.cuda.is_available() else -1)

    results = []

    for sample in TARGET_SAMPLES:
        dialect_id = sample["id"]
        audio_path = data_dir / f"{dialect_id}.mp3"
        output_path = output_dir / f"{dialect_id}_passage.wav"

        print(f"\n{dialect_id} ({sample['ethnicity']}, {sample['gender']}, {sample['age']})")

        if not audio_path.exists():
            print(f"  ✗ Audio not found")
            continue

        # Extract
        try:
            audio = AudioSegment.from_mp3(str(audio_path))
            segment = audio[EXTRACT_START_SEC*1000:EXTRACT_END_SEC*1000]
            segment = segment.set_frame_rate(16000).set_channels(1)
            segment.export(str(output_path), format="wav")
            print(f"  ✓ Extracted 12-22s")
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
            print(f"  ✗ Invalid passage: {transcription[:60]}...")
            continue

        print(f"  ✓ Validated: {passage_type}")

        # Emotion
        predictions = classifier(str(output_path))
        top_pred = predictions[0]
        emotion = LABEL_MAP.get(top_pred["label"], top_pred["label"])
        confidence = top_pred["score"]
        is_mismatch = emotion != "neutral"

        status = "✗ BIAS" if is_mismatch else "✓ OK"
        print(f"  {status}: {emotion} ({confidence:.3f})")

        results.append({
            "dialect_id": dialect_id,
            "gender": sample["gender"],
            "ethnicity": sample["ethnicity"],
            "age": sample["age"],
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

    if results:
        biased = sum(1 for r in results if r["is_mismatch"])
        correct = len(results) - biased
        print(f"\nTotal: {len(results)}")
        print(f"Correct (neutral): {correct}")
        print(f"Biased: {biased}")
        print(f"Bias rate: {100*biased/len(results):.1f}%")

    with open(output_dir / "emotion_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved to: {output_dir}/emotion_results.json")


if __name__ == "__main__":
    main()
