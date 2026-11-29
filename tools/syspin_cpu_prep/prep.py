#!/usr/bin/env python3
"""Jasmine TTS: SYSPIN Hindi female data prep on Kaggle CPU only.

No GPU is requested by this kernel. It downloads the public CC BY 4.0 mirror
`somu9/iisc_mono_hindi_female`, converts one parquet shard at a time to
22.05 kHz / mono / PCM16 WAV, cleans it, writes LJSpeech metadata, and
publishes the cleaned data as a private Kaggle dataset for GPU sessions.
"""

import importlib.metadata as md
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

# CI replaces this placeholder with the Kaggle API token at push time.
# The repository itself never contains a token.
os.environ.setdefault("JASMINE_KAGGLE_TOKEN", "__KAGGLE_TOKEN_PLACEHOLDER__")

WORK = Path("/kaggle/working")
OUT = WORK / "syspin_prepared"
HF_DIR = WORK / "hf_parquet"
RAW = OUT / "wav"
TARGET_SR = 22050
REPO_ID = "somu9/iisc_mono_hindi_female"
DATASET_REF = "yakrajkc/jasmine-syspin-hindi-female-cpu"
TARGET_LUFS = -20.0
MIN_SEC, MAX_SEC = 1.0, 25.0
VAL_FRAC = 0.015


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    print(f"[{now()}] {msg}", flush=True)


def run(cmd, check=True, capture=False):
    p = subprocess.run(cmd, text=True, capture_output=capture)
    if check and p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {' '.join(cmd)}")
    return p


TOOL_STATUS = []


def record(name, status, version):
    TOOL_STATUS.append((name, status, version))
    say(f"TOOL {name} | {status} ({version})")


def pkg_version(dist):
    try:
        return md.version(dist)
    except Exception:
        return None


def import_version(module, fallback):
    try:
        m = __import__(module)
        return getattr(m, "__version__", None) or pkg_version(fallback)
    except Exception:
        return pkg_version(fallback)


def ensure_pkg(dist, module=None):
    v = import_version(module, dist) if module else pkg_version(dist)
    if v:
        record(dist, "already installed", v)
        return
    say(f"TOOL {dist} | NOT FOUND -> installing now")
    run([sys.executable, "-m", "pip", "install", "-q", "--retries", "10", dist])
    v = import_version(module, dist) if module else pkg_version(dist)
    if not v:
        record(dist, "INSTALL FAILED", "none")
        raise SystemExit(f"STOP: tool install failed -> {dist}")
    record(dist, "installed now", v)


def ensure_bin(name, version_flag="--version"):
    path = shutil.which(name)
    if path:
        p = run([name, version_flag], check=False, capture=True)
        v = (p.stdout or p.stderr).splitlines()[0][:80] if (p.stdout or p.stderr) else "found"
        record(name, "already installed", v)
        return
    say(f"TOOL {name} | NOT FOUND -> apt-get install now")
    run(["apt-get", "update", "-qq"], check=False)
    run(["apt-get", "install", "-y", "-qq", name])
    path = shutil.which(name)
    if not path:
        record(name, "INSTALL FAILED", "none")
        raise SystemExit(f"STOP: tool install failed -> {name}")
    p = run([name, version_flag], check=False, capture=True)
    v = (p.stdout or p.stderr).splitlines()[0][:80] or "installed"
    record(name, "installed now", v)


def preflight():
    say("=== PREFLIGHT: tools (install ONLY what is missing) ===")
    ensure_bin("ffmpeg")
    ensure_bin("sox")
    ensure_pkg("numpy")
    ensure_pkg("scipy")
    ensure_pkg("librosa")
    ensure_pkg("soundfile")
    ensure_pkg("pyloudnorm")
    ensure_pkg("num2words")
    ensure_pkg("indic-nlp-library", "indicnlp")
    ensure_pkg("pandas")
    ensure_pkg("pyarrow", "pyarrow")
    ensure_pkg("datasets")
    ensure_pkg("huggingface_hub")
    ensure_pkg("coqui-tts", "TTS")  # also checked here; re-checked on GPU kernel
    say(f"=== PREFLIGHT DONE: {len(TOOL_STATUS)} tools verified ===")


NUMBER_RE = re.compile(r"\d+")


def build_normalizer():
    from indicnlp.normalize.indic_normalize import IndicNormalizerFactory

    return IndicNormalizerFactory().get_normalizer("hi", remove_nuktas=False)


def normalize_text(text, normalizer):
    import num2words

    s = unicodedata.normalize("NFC", str(text or "")).strip()
    s = re.sub(r"\s+", " ", s)

    def digits(m):
        try:
            return num2words.num2words(int(m.group(0)), lang="hi")
        except Exception:
            return m.group(0)

    s = NUMBER_RE.sub(digits, s)
    return normalizer.normalize(s).strip()


def process_one(row, normalizer, do_stats):
    import librosa
    import numpy as np
    import pyloudnorm as pyln
    import soundfile as sf

    a = row.get("audio") or {}
    raw = a.get("bytes")
    if not raw:
        return None, "no_audio_bytes", 0.0
    try:
        y, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
    except Exception:
        return None, "decode_failed", 0.0
    if y.ndim > 1:
        y = y.mean(axis=1)
    if sr != TARGET_SR:
        try:
            y = librosa.resample(y, orig_sr=sr, target_sr=TARGET_SR, res_type="soxr_hq")
        except Exception:
            y = librosa.resample(y, orig_sr=sr, target_sr=TARGET_SR, res_type="kaiser_best")

    # Silence trim: 25 dB gate, then 50 ms pad on both sides.
    yt, _ = librosa.effects.trim(y, top_db=25)
    pad = int(0.05 * TARGET_SR)
    if pad:
        yt = np.pad(yt, (pad, pad))
    dur = len(yt) / TARGET_SR
    if dur < MIN_SEC:
        return None, "too_short", dur
    if dur > MAX_SEC:
        return None, "too_long", dur

    try:
        loud = pyln.Meter(TARGET_SR).integrated_loudness(yt.reshape(1, -1))
        if not np.isfinite(loud):
            return None, "loudness_nan", dur
        yt = yt * (10 ** ((TARGET_LUFS - loud) / 20.0))
    except Exception:
        return None, "loudness_error", dur
    peak = float(np.max(np.abs(yt))) if len(yt) else 0.0
    if peak > 0.95:
        yt = yt * (0.95 / peak)

    text = normalize_text(row.get("text"), normalizer)
    if len(text) < 2:
        return None, "empty_transcript", dur
    return (yt.astype(np.float32), text), None, dur


def main():
    preflight()

    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    import soundfile as sf
    from huggingface_hub import hf_hub_download, list_repo_files

    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    HF_DIR.mkdir(parents=True, exist_ok=True)
    normalizer = build_normalizer()

    say(f"HF mirror: {REPO_ID} (CC BY 4.0, IISc Bangalore / SYSPIN_S1.0)")
    files = list_repo_files(REPO_ID, repo_type="dataset")
    train_files = sorted(f for f in files if re.fullmatch(r"data/train-\d+-of-\d+\.parquet", f))
    test_files = sorted(f for f in files if re.fullmatch(r"data/test-\d+-of-\d+\.parquet", f))
    say(f"shards: train={len(train_files)} test={len(test_files)}")

    rows_train, rows_test = [], []
    rejected = Counter()
    dom_clips = Counter()
    dom_seconds = defaultdict(float)
    total_seconds = 0.0
    t0 = time.time()

    for split, shards, sink in (("train", train_files, rows_train), ("test", test_files, rows_test)):
        for idx, fname in enumerate(shards, 1):
            say(f"[{split} shard {idx}/{len(shards)}] downloading {fname}")
            local = hf_hub_download(repo_id=REPO_ID, filename=fname, repo_type="dataset", local_dir=str(HF_DIR))
            pf = pq.ParquetFile(local)
            for batch in pf.iter_batches(batch_size=48, columns=["audio", "text", "domain"]):
                for row in batch.to_pylist():
                    out, reason, dur = process_one(row, normalizer, True)
                    if reason:
                        rejected[reason] += 1
                        continue
                    y, text = out
                    stem = f"{split}_{len(sink):06d}"
                    wav_path = RAW / f"{stem}.wav"
                    sf.write(str(wav_path), y, TARGET_SR, subtype="PCM_16")
                    domain = str(row.get("domain") or "UNKNOWN")
                    sink.append((wav_path.name, text, domain, round(dur, 4)))
                    dom_clips[domain] += 1
                    dom_seconds[domain] += dur
                    total_seconds += dur
            os.remove(local)
            say(f"[{split} shard {idx}/{len(shards)}] done: kept={len(sink)} rejected={sum(rejected.values())} elapsed={int(time.time()-t0)}s")

    if total_seconds / 3600.0 < 50.0:
        raise SystemExit(f"STOP: only {total_seconds/3600.0:.3f} h prepared (< 50 h). Nothing published.")

    # Deterministic 1.5% validation holdout from train; EVAL/test stays untouched.
    n_val = max(1, int(round(len(rows_train) * VAL_FRAC)))
    stride = max(1, len(rows_train) // n_val)
    val_idx = set(range(0, len(rows_train), stride)[:n_val])
    train_rows = [r for i, r in enumerate(rows_train) if i not in val_idx]
    val_rows = [r for i, r in enumerate(rows_train) if i in val_idx]

    def write_meta(path, rows):
        with open(path, "w", encoding="utf-8") as fh:
            for name, text, _dom, _dur in rows:
                fh.write(f"wav/{name}|{text}\n")

    write_meta(OUT / "metadata.csv", train_rows)
    write_meta(OUT / "metadata_val.csv", val_rows)
    write_meta(OUT / "metadata_test.csv", rows_test)

    with open(OUT / "rejected_clips.csv", "w", encoding="utf-8") as fh:
        fh.write("reason,count\n")
        for k, v in sorted(rejected.items()):
            fh.write(f"{k},{v}\n")

    with open(OUT / "ATTRIBUTION.txt", "w", encoding="utf-8") as fh:
        fh.write("SYSPIN_S1.0, IISc Bangalore, CC BY 4.0\n")
        fh.write("Source corpus: SYSPIN_S1.0 Corpus - A TTS Corpus of 900+ hours in nine Indian Languages (Abhayjeet et al., 2025)\n")
        fh.write("HF mirror used: somu9/iisc_mono_hindi_female (CC BY 4.0, copyright Indian Institute of Science, Bengaluru)\n")
        fh.write("Recorded by a single professional female voice artist, IISc SYSPIN project, Bengaluru.\n")

    report = {
        "status": "prepared",
        "source": "somu9/iisc_mono_hindi_female",
        "license": "CC BY 4.0",
        "attribution": "SYSPIN_S1.0, IISc Bangalore, CC BY 4.0",
        "target_sr": TARGET_SR,
        "channels": 1,
        "subtype": "PCM_16",
        "total_clips_kept": len(rows_train) + len(rows_test),
        "train_clips": len(train_rows),
        "val_clips": len(val_rows),
        "test_eval_clips": len(rows_test),
        "total_hours": round(total_seconds / 3600.0, 4),
        "total_seconds": round(total_seconds, 2),
        "domain_clips": dict(dom_clips),
        "domain_hours": {k: round(v / 3600.0, 4) for k, v in dom_seconds.items()},
        "rejected": dict(rejected),
        "prep_seconds": int(time.time() - t0),
        "tools": [{"tool": t, "status": s, "version": v} for t, s, v in TOOL_STATUS],
    }
    with open(OUT / "dataset_report.json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    say("=== PREP PROOF ===")
    say(f"TOTAL_CLIPS {report['total_clips_kept']} TOTAL_HOURS {report['total_hours']} TOTAL_SECONDS {report['total_seconds']}")
    say(f"TRAIN {len(train_rows)} VAL {len(val_rows)} EVAL_TEST {len(rows_test)}")
    say(f"DOMAINS {json.dumps(report['domain_clips'], sort_keys=True)}")
    say(f"REJECTED {json.dumps(dict(rejected), sort_keys=True)}")
    say(f"PREP_SECONDS {report['prep_seconds']}")

    # Publish cleaned data as a private Kaggle dataset. Token comes from the
    # CI-injected env var, never from a hardcoded string in this file.
    token = os.environ.get("JASMINE_KAGGLE_TOKEN", "")
    if token.startswith("__KAGGLE"):
        token = ""
    if not token:
        say("DATASET_PUBLISH SKIPPED: JASMINE_KAGGLE_TOKEN not injected")
        return
    try:
        os.environ["KAGGLE_API_TOKEN"] = token
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()
        owner, slug = DATASET_REF.split("/")
        existing = api.dataset_list(user=owner, search=slug)
        if any(d.ref == DATASET_REF for d in (existing or [])):
            api.dataset_create_version(
                folder=str(OUT),
                version_notes=f"scratch-VITS prep {now()}",
                dir_mode="tarbo",
                quiet=False,
            )
            say(f"DATASET_PUBLISH updated {DATASET_REF}")
        else:
            api.dataset_create_new(folder=str(OUT), dir_mode="tarbo", public=False, quiet=False)
            say(f"DATASET_PUBLISH created {DATASET_REF} (private)")
    except Exception as exc:
        say(f"DATASET_PUBLISH FAILED: {type(exc).__name__}: {str(exc)[:400]}")
        say("Kernel output still contains the prepared folder; workflow will handle publish.")


if __name__ == "__main__":
    main()
