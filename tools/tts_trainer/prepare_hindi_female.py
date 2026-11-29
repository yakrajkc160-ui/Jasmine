#!/usr/bin/env python3
"""Download real female Hindi speech and build a local VITS/MMS training dataset.

Source: SPRINGLab/IndicTTS-Hindi (IIT Madras IndicTTS), CC BY 4.0.
Only female clips are kept, so the resulting Jasmine voice is a real Hindi female voice.
"""

import argparse
import io
import os
import re
import sys

import numpy as np
import soundfile as sf
from datasets import Audio, Dataset, load_dataset


DEFAULT_DATASET = "SPRINGLab/IndicTTS-Hindi"
SAMPLE_RATE = 22050


def clean_text(text: str) -> str:
    text = (text or "").replace("\u200d", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def write_wav(path: str, audio_bytes, array, src_sr: int, target_sr: int):
    """Write either raw encoded bytes or a decoded HF audio array to a WAV file.

    Returns (ok, duration_seconds). Streaming `datasets` decodes the Audio column
    into `array`, while parquet/local loads often expose `bytes`.
    """
    try:
        if array is not None:
            audio = np.asarray(array, dtype=np.float32)
            if audio.ndim == 2:
                audio = audio.mean(axis=1)
            if src_sr != target_sr:
                import librosa

                audio = librosa.resample(audio, orig_sr=src_sr, target_sr=target_sr)
        elif audio_bytes:
            with sf.SoundFile(io.BytesIO(audio_bytes)) as f:
                audio = f.read(dtype="float32", always_2d=True)
                src_sr = f.samplerate
            if audio.shape[1] > 1:
                audio = audio.mean(axis=1)
            else:
                audio = audio[:, 0]
            if src_sr != target_sr:
                import librosa

                audio = librosa.resample(audio, orig_sr=src_sr, target_sr=target_sr)
        else:
            return False, 0.0

        audio = np.asarray(audio, dtype=np.float32)
        if audio.size == 0 or not np.isfinite(audio).all():
            return False, 0.0
        peak = float(np.max(np.abs(audio)))
        if peak > 0:
            audio = audio / peak * 0.95
        duration = float(len(audio)) / target_sr
        sf.write(path, audio, target_sr, subtype="PCM_16")
        return True, duration
    except Exception as exc:  # noqa: BLE001 - one bad clip must not kill the run
        print(f"  ! skipped clip ({type(exc).__name__}): {exc}", file=sys.stderr)
        return False, 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--max-clips", type=int, default=400)
    parser.add_argument("--out", default="tools/tts_trainer/dataset_hindi_female")
    parser.add_argument("--min-duration", type=float, default=1.0)
    parser.add_argument("--max-duration", type=float, default=12.0)
    parser.add_argument("--sample-rate", type=int, default=SAMPLE_RATE)
    args = parser.parse_args()

    # Absolute paths are mandatory: the upstream trainer runs with cwd=$VITS_DIR,
    # so relative WAV paths stored in parquet simply do not resolve there.
    args.out = os.path.abspath(args.out)
    wav_dir = os.path.join(args.out, "wavs")
    os.makedirs(wav_dir, exist_ok=True)

    print(f"[data] streaming {args.dataset} (female clips only) ...", flush=True)
    stream = load_dataset(args.dataset, split="train", streaming=True)

    paths, texts, durations = [], [], []
    rejected = {"male": 0, "short_text": 0, "no_audio": 0, "bad_audio": 0, "duration": 0}
    rows_seen = 0
    for row in stream:
        if len(paths) >= args.max_clips:
            break
        rows_seen += 1
        gender = row.get("gender")
        # IndicTTS-Hindi class_label: 0 = female, 1 = male
        if gender not in (0, "0", "female"):
            rejected["male"] += 1
            continue
        text = clean_text(row.get("text", ""))
        if len(text) < 8:
            rejected["short_text"] += 1
            continue
        audio = row.get("audio") or {}
        src_sr = int(audio.get("sampling_rate") or args.sample_rate)
        array = audio.get("array")
        payload = audio.get("bytes")
        if array is None and not payload:
            rejected["no_audio"] += 1
            continue

        wav_path = os.path.join(wav_dir, f"j_female_{len(paths):05d}.wav")
        ok, duration = write_wav(wav_path, payload, array, src_sr, args.sample_rate)
        if not ok:
            rejected["bad_audio"] += 1
            continue
        if duration < args.min_duration or duration > args.max_duration:
            rejected["duration"] += 1
            if os.path.exists(wav_path):
                os.remove(wav_path)
            continue
        paths.append(wav_path)
        texts.append(text)
        durations.append(duration)
        if len(paths) % 25 == 0:
            print(f"[data] {len(paths)}/{args.max_clips} female clips ready", flush=True)
        if rows_seen % 500 == 0:
            print(f"[data] scanned {rows_seen} rows, kept {len(paths)}, rejected {rejected}", flush=True)

    print(f"[data] scan finished: {rows_seen} rows, kept {len(paths)}, rejected {rejected}", flush=True)

    if len(paths) < 20:
        raise SystemExit(
            f"Only {len(paths)} usable female clips found. Need at least 20 for real training."
        )

    with open(os.path.join(args.out, "metadata.csv"), "w", encoding="utf-8") as fh:
        fh.write("file_name|text\n")
        for p, t in zip(paths, texts):
            fh.write(f"{os.path.basename(p)}|{t}\n")

    ds = Dataset.from_dict({"audio": paths, "text": texts})
    ds = ds.cast_column("audio", Audio(sampling_rate=args.sample_rate))
    ds.to_parquet(os.path.join(args.out, "train-00000-of-00001.parquet"))

    report = {
        "dataset": args.dataset,
        "license": "CC BY 4.0 (SPRINGLab/IndicTTS-Hindi, IIT Madras IndicTTS)",
        "gender": "female",
        "clips": len(paths),
        "audio_hours": round(float(np.sum(durations)) / 3600.0, 3),
        "sample_rate": args.sample_rate,
    }
    with open(os.path.join(args.out, "dataset_report.json"), "w", encoding="utf-8") as fh:
        import json

        json.dump(report, fh, indent=2, ensure_ascii=False)

    print(f"[data] DONE: {len(paths)} clips, {report['audio_hours']} h -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
