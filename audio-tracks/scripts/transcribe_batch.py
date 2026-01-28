#!/usr/bin/env python3
"""
Batch transcribe IDEA audio files using Whisper tiny model.
Uses 10-second chunks for reasonable timestamp resolution.
"""

import json
import sys
from pathlib import Path

def main(num_files=50):
    from transformers import WhisperProcessor, WhisperForConditionalGeneration
    import torch
    import librosa

    print("Loading Whisper tiny model...")
    processor = WhisperProcessor.from_pretrained("openai/whisper-tiny")
    model = WhisperForConditionalGeneration.from_pretrained("openai/whisper-tiny")
    model.config.forced_decoder_ids = None
    print("Model loaded!")

    script_dir = Path(__file__).parent
    data_dir = script_dir.parent / "data"
    transcripts_dir = data_dir / "transcripts-json"

    # Get untranscribed files
    untranscribed = []
    for mp3 in sorted(data_dir.glob("*.mp3")):
        if not (transcripts_dir / f"{mp3.stem}.json").exists():
            untranscribed.append(mp3)

    print(f"\nFound {len(untranscribed)} untranscribed files")
    print(f"Will transcribe {min(num_files, len(untranscribed))} files\n")

    def transcribe_with_timestamps(audio_path, chunk_length=10):
        """Transcribe audio with 10-second chunk timestamps."""
        audio, sr = librosa.load(str(audio_path), sr=16000)

        segments = []
        chunk_samples = chunk_length * sr

        for i, start_sample in enumerate(range(0, len(audio), chunk_samples)):
            end_sample = min(start_sample + chunk_samples, len(audio))
            chunk = audio[start_sample:end_sample]

            if len(chunk) < sr * 2:  # Skip chunks < 2 seconds
                continue

            start_time = start_sample / sr
            end_time = end_sample / sr

            # Process chunk
            inputs = processor(chunk, sampling_rate=16000, return_tensors="pt")

            with torch.no_grad():
                generated_ids = model.generate(inputs["input_features"], max_new_tokens=128)

            text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

            segments.append({
                "id": i,
                "start": start_time,
                "end": end_time,
                "text": text.strip()
            })

        full_text = " ".join(s["text"] for s in segments)
        return {"text": full_text, "segments": segments}

    samples = untranscribed[:num_files]

    for idx, mp3_path in enumerate(samples):
        print(f"[{idx+1}/{len(samples)}] {mp3_path.stem}...", end=" ", flush=True)

        try:
            result = transcribe_with_timestamps(mp3_path)

            # Save transcript
            output_path = transcripts_dir / f"{mp3_path.stem}.json"
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)

            # Check for passage
            full_text = result["text"].lower()
            has_comma = "sarah perry" in full_text or "comma gets" in full_text or "veterinary nurse" in full_text
            has_rainbow = "sunlight strikes" in full_text or "prism" in full_text

            passage = "comma" if has_comma else ("rainbow" if has_rainbow else "none")
            print(f"OK ({passage})")

        except Exception as e:
            print(f"ERROR: {e}")

    print(f"\nDone! Transcribed {len(samples)} files.")

if __name__ == "__main__":
    num = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    main(num)
