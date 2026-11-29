#!/usr/bin/env python3
"""Jasmine TTS: SYSPIN Hindi female data prep on Kaggle CPU only.

No GPU is requested by this kernel. It downloads ONE parquet shard at a time,
converts it to 22.05 kHz / mono / PCM16 WAV, cleans it, deletes the shard
immediately, and prints disk usage. Completed shards are recorded in state.json
so a timed-out/failed run resumes from the next shard.

Kaggle API token is read from Kaggle Secrets (UserSecretsClient), never injected
into this script by CI.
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

WORK = Path("/kaggle/working")
OUT = WORK / "syspin_prepared"
HF_DIR = WORK / "hf_parquet"
RAW = OUT / "wav"
STATE = OUT / "prep_state_v3.json"
TRIM_DB = 60
TARGET_SR = 22050
REPO_ID = "somu9/iisc_mono_hindi_female"
DATASET_REF = "yakrajkc/jasmine-syspin-hindi-female-cpu"
TARGET_LUFS = -20.0
MIN_SEC, MAX_SEC = 1.0, 60.0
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
    for dist, module in (
        ("numpy", None), ("scipy", None), ("librosa", None), ("soundfile", None),
        ("pyloudnorm", "pyln"), ("num2words", None),
        ("indic-nlp-library", "indicnlp"), ("pandas", None),
        ("pyarrow", "pyarrow"), ("datasets", None), ("huggingface_hub", None),
        ("coqui-tts", "TTS"),
    ):
        ensure_pkg(dist, module)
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


def get_audio_bytes(a):
    """HF Audio struct may carry bytes, a path, or an HTTP src."""
    if isinstance(a, dict):
        raw = a.get("bytes")
        if raw:
            return bytes(raw), "embedded_bytes"
        path = a.get("path") or a.get("src")
        if isinstance(path, list) and path:
            path = path[0].get("src") if isinstance(path[0], dict) else path[0]
        if isinstance(path, str) and path.startswith("http"):
            import urllib.request

            with urllib.request.urlopen(path, timeout=60) as r:
                return r.read(), "http_src"
        if isinstance(path, str) and path:
            p = Path(path)
            if p.exists():
                return p.read_bytes(), "local_path"
    elif isinstance(a, (bytes, bytearray)):
        return bytes(a), "raw_bytes"
    return None, "no_audio_bytes"


def decode_wav(raw):
    """soundfile first, librosa/ffmpeg fallback for exotic codecs."""
    import librosa
    import soundfile as sf

    try:
        y, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        return y, sr, "soundfile"
    except Exception:
        y, sr = librosa.load(io.BytesIO(raw), sr=None, mono=False)
        if getattr(y, "ndim", 1) > 1:
            y = y.mean(axis=0)
        return y, sr, "librosa_fallback"


def process_one(row, normalizer):
    import librosa
    import numpy as np
    import pyloudnorm as pyln

    raw, origin = get_audio_bytes(row.get("audio") or {})
    if not raw:
        return None, "no_audio_bytes", 0.0, origin
    try:
        y, sr, decoder = decode_wav(raw)
    except Exception:
        return None, "decode_failed", 0.0, origin
    if y.ndim > 1:
        y = y.mean(axis=1)

    # Trim and measure at the NATIVE sample rate. pyloudnorm's default filters
    # extend to ~15 kHz and fail at 22050 Hz (Nyquist 11025 Hz).
    yt, _ = librosa.effects.trim(y, top_db=TRIM_DB)
    pad = int(0.05 * sr)
    if pad:
        yt = np.pad(yt, (pad, pad))
    dur = len(yt) / sr
    if dur < MIN_SEC:
        return None, "too_short", dur, decoder
    if dur > MAX_SEC:
        return None, "too_long", dur, decoder

    try:
        loud = pyln.Meter(sr).integrated_loudness(yt.reshape(1, -1))
        if not np.isfinite(loud):
            raise ValueError("non-finite loudness")
        yt = yt * (10 ** ((TARGET_LUFS - loud) / 20.0))
    except Exception:
        # RMS fallback keeps usable speech when the BS.1770 filter is invalid.
        rms = float(np.sqrt(np.mean(yt ** 2)))
        if not np.isfinite(rms) or rms <= 1e-8:
            return None, "loudness_nan", dur, decoder
        yt = yt * (10 ** (TARGET_LUFS / 20.0)) / rms
    peak = float(np.max(np.abs(yt))) if len(yt) else 0.0
    if peak > 0.95:
        yt = yt * (0.95 / peak)

    if sr != TARGET_SR:
        try:
            yt = librosa.resample(yt, orig_sr=sr, target_sr=TARGET_SR, res_type="soxr_hq")
        except Exception:
            yt = librosa.resample(yt, orig_sr=sr, target_sr=TARGET_SR, res_type="kaiser_best")

    text = normalize_text(row.get("text"), normalizer)
    if len(text) < 2:
        return None, "empty_transcript", dur, decoder
    return (yt.astype(np.float32), text), None, dur, decoder


def disk_usage(label):
    total, used, free = shutil.disk_usage("/kaggle/working")
    gb = 1024 ** 3
    say(f"DISK {label} total={total/gb:.2f}GiB used={used/gb:.2f}GiB free={free/gb:.2f}GiB")


def load_state():
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"done": [], "rows_train": 0, "rows_test": 0, "rejected": {}, "seconds": 0.0,
            "dom_clips": {}, "dom_seconds": {}, "tools": []}


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, STATE)


def main():
    preflight()

    import pandas as pd  # noqa: F401  (parquet reader dependency)
    import pyarrow.parquet as pq
    import soundfile as sf
    from huggingface_hub import hf_hub_download, list_repo_files

    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    HF_DIR.mkdir(parents=True, exist_ok=True)
    normalizer = build_normalizer()

    state = load_state()
    done = set(state["done"])
    rejected = Counter(state.get("rejected", {}))
    dom_clips = Counter(state.get("dom_clips", {}))
    dom_seconds = defaultdict(float, state.get("dom_seconds", {}))
    total_seconds = float(state.get("seconds", 0.0))
    row_offsets = {"train": int(state.get("rows_train", 0)), "test": int(state.get("rows_test", 0))}
    t0 = time.time()

    say(f"HF mirror: {REPO_ID} (CC BY 4.0, IISc Bangalore / SYSPIN_S1.0)")
    if done:
        say(f"RESUME: {len(done)} shard(s) already completed, skipping them")
    else:
        say("RESUME: fresh run (no completed shards)")
    disk_usage("start")

    files = list_repo_files(REPO_ID, repo_type="dataset")
    train_files = sorted(f for f in files if re.fullmatch(r"data/train-\d+-of-\d+\.parquet", f))
    test_files = sorted(f for f in files if re.fullmatch(r"data/test-\d+-of-\d+\.parquet", f))
    say(f"shards: train={len(train_files)} test={len(test_files)}")

    reason_sample = {}
    sidecar = OUT / "texts.jsonl"
    sidecar_fh = open(sidecar, "a", encoding="utf-8")
    for split, shards in (("train", train_files), ("test", test_files)):
        for idx, fname in enumerate(shards, 1):
            if fname in done:
                say(f"[{split} shard {idx}/{len(shards)}] SKIP (already done)")
                continue
            say(f"[{split} shard {idx}/{len(shards)}] downloading {fname}")
            local = Path(hf_hub_download(repo_id=REPO_ID, filename=fname, repo_type="dataset", local_dir=str(HF_DIR)))
            real = Path(os.path.realpath(local))
            try:
                pf = pq.ParquetFile(local)
                for batch in pf.iter_batches(batch_size=48, columns=["audio", "text", "domain"]):
                    for row in batch.to_pylist():
                        out, reason, dur, origin = process_one(row, normalizer)
                        if reason:
                            rejected[reason] += 1
                            reason_sample.setdefault(reason, {"text": str(row.get("text"))[:80], "origin": origin})
                            continue
                        y, text = out
                        stem = f"{split}_{row_offsets[split]:06d}"
                        row_offsets[split] += 1
                        sf.write(str(RAW / f"{stem}.wav"), y, TARGET_SR, subtype="PCM_16")
                        sidecar_fh.write(json.dumps({"stem": stem, "text": text}, ensure_ascii=False) + "\n")
                        sidecar_fh.flush()
                        domain = str(row.get("domain") or "UNKNOWN")
                        dom_clips[domain] += 1
                        dom_seconds[domain] += dur
                        total_seconds += dur
                done.add(fname)
            finally:
                # One shard at a time: delete immediately (follow symlink target too).
                for p in (local, real):
                    try:
                        if p.exists() and p.is_file():
                            p.unlink()
                    except Exception:
                        pass
                disk_usage(f"after {split} shard {idx}/{len(shards)}")
                state.update({
                    "done": sorted(done), "rows_train": row_offsets["train"], "rows_test": row_offsets["test"],
                    "rejected": dict(rejected), "seconds": total_seconds,
                    "dom_clips": dict(dom_clips), "dom_seconds": dict(dom_seconds),
                    "tools": [{"tool": t, "status": s, "version": v} for t, s, v in TOOL_STATUS],
                })
                save_state(state)
            say(
                f"[{split} shard {idx}/{len(shards)}] done: kept_total={sum(dom_clips.values())} "
                f"rejected={sum(rejected.values())} reasons={dict(rejected)} elapsed={int(time.time()-t0)}s"
            )
            if reason_sample:
                say(f"REJECT_SAMPLE {json.dumps(reason_sample, ensure_ascii=False)}")

    sidecar_fh.close()

    if total_seconds / 3600.0 < 50.0:
        say(f"STOP: only {total_seconds/3600.0:.3f} h prepared (< 50 h). Nothing published.")
        say(f"REJECTED {json.dumps(dict(rejected), sort_keys=True)}")
        raise SystemExit(2)

    # Deterministic 1.5% validation holdout from train; EVAL/test stays untouched.
    n_train = row_offsets["train"]
    wavs = sorted(RAW.glob("train_*.wav"))
    sidecar = OUT / "texts.jsonl"
    if not sidecar.exists():
        say("STOP: texts sidecar missing (unexpected state)")
        raise SystemExit(3)

    texts = {}
    for line in sidecar.open(encoding="utf-8"):
        try:
            d = json.loads(line)
            texts[d["stem"]] = d["text"]
        except Exception:
            pass
    rows_train = []
    for w in wavs:
        stem = w.stem
        if stem in texts:
            rows_train.append((w.name, texts[stem]))
    rows_test = []
    for w in sorted(RAW.glob("test_*.wav")):
        if w.stem in texts:
            rows_test.append((w.name, texts[w.stem]))

    n_val = max(1, int(round(len(rows_train) * VAL_FRAC)))
    stride = max(1, len(rows_train) // n_val)
    val_idx = set(range(0, len(rows_train), stride)[:n_val])
    train_rows = [r for i, r in enumerate(rows_train) if i not in val_idx]
    val_rows = [r for i, r in enumerate(rows_train) if i in val_idx]

    def write_meta(path, rows):
        with open(path, "w", encoding="utf-8") as fh:
            for name, text in rows:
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

    with open(OUT / "dataset-metadata.json", "w", encoding="utf-8") as fh:
        json.dump(
            {
                "id": DATASET_REF,
                "title": "Jasmine SYSPIN Hindi Female CPU Prepared",
                "licenses": [{"name": "CC BY 4.0"}],
                "description": "SYSPIN_S1.0, IISc Bangalore, CC BY 4.0. Prepared Hindi female TTS clips from somu9/iisc_mono_hindi_female.",
            },
            fh,
            indent=2,
            ensure_ascii=False,
        )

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

    # Kaggle Secrets first; private mounted dataset fallback. Never injected by CI.
    token = ""
    try:
        from kaggle_secrets import UserSecretsClient

        token = UserSecretsClient().get_secret("KAGGLE_API_TOKEN") or ""
        if token:
            say("SECRET KAGGLE_API_TOKEN read via UserSecretsClient")
    except Exception as exc:
        say(f"SECRET KAGGLE_API_TOKEN unavailable: {type(exc).__name__}: {str(exc)[:200]}")
    if not token:
        p = Path("/kaggle/input/jasmine-runtime-secrets/kaggle_key.txt")
        if p.exists():
            token = p.read_text(encoding="utf-8").strip()
            say("SECRET KAGGLE_API_TOKEN read from private mounted dataset")
    if not token:
        say("DATASET_PUBLISH SKIPPED: Kaggle Secret KAGGLE_API_TOKEN missing")
        return
    try:
        os.environ["KAGGLE_API_TOKEN"] = token
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()
        owner, slug = DATASET_REF.split("/")
        existing = api.dataset_list(user=owner, search=slug)
        if any(d.ref == DATASET_REF for d in (existing or [])):
            api.dataset_create_version(folder=str(OUT), version_notes=f"scratch-VITS prep {now()}", dir_mode="tarbo", quiet=False)
            say(f"DATASET_PUBLISH updated {DATASET_REF}")
        else:
            api.dataset_create_new(folder=str(OUT), dir_mode="tarbo", public=False, quiet=False)
            say(f"DATASET_PUBLISH created {DATASET_REF} (private)")
    except Exception as exc:
        say(f"DATASET_PUBLISH FAILED: {type(exc).__name__}: {str(exc)[:400]}")
        say("Kernel output still contains the prepared folder; workflow will handle publish.")


if __name__ == "__main__":
    main()
