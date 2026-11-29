#!/usr/bin/env python3
"""Kaggle GPU runner for the real Jasmine Hindi female TTS fine-tune.

Same model, same dataset, same trainer as the public GitHub Actions workflow,
but executed on Kaggle's free T4 x2 accelerator. Outputs are published back to
the GitHub release with a -kaggle suffix so the CPU run and this run do not
overwrite each other.

Resilience: checkpoints are published to the GitHub release every 10 minutes
while training runs. If Kaggle stops the session, the next start resumes from
the newest published checkpoint instead of training from zero.
"""

import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

# Kaggle's image ships JAX built against NumPy 2.x. Transformers imports JAX
# eagerly, which crashes with `numpy.dtype size changed` once we pin NumPy 1.x
# for librosa/VITS. Disable TF/JAX and remove them before importing transformers.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_JAX", "0")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

REPO = "yakrajkc160-ui/Jasmine"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/tools/tts_trainer"
GH_API = f"https://api.github.com/repos/{REPO}"
RELEASE_TAG = "jasmine-tts-hindi-female"
VITS_COMMIT = "6f3f51f4d667f5c3eef89484d151ffd39d2c2b89"

WORK = Path("/kaggle/working")
OUT = WORK / "tools" / "tts_trainer" / "output"
ASSETS = WORK / "tools" / "tts_trainer" / "output_assets"
DATASET = WORK / "tools" / "tts_trainer" / "dataset_hindi_female"
TRAINER = WORK / "vits-finetune"
BASE_MODEL = WORK / "jasmine-base-hin-train"
LOG = OUT / "kaggle_training.log"
CHECKPOINT_ASSET = "jasmine-tts-hindi-female-kaggle.zip"
PROGRESS_JSON = WORK / "kaggle_live_progress.json"

BATCH_SIZE = int(os.environ.get("JASMINE_BATCH_SIZE", "8"))
SECONDS = int(os.environ.get("JASMINE_TRAIN_SECONDS", "18000"))
MAX_CLIPS = int(os.environ.get("JASMINE_MAX_CLIPS", "400"))
PUBLISH_EVERY = int(os.environ.get("JASMINE_PUBLISH_EVERY", "600"))

STOP_PROGRESS = threading.Event()
PUBLISHED_STEP = -1


def utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def say(msg):
    print(f"[{utcnow()}] {msg}", flush=True)


def run(cmd, cwd=None, check=True):
    say("RUN " + " ".join(str(c) for c in cmd))
    proc = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None)
    if check and proc.returncode != 0:
        raise SystemExit(f"command failed ({proc.returncode}): {' '.join(map(str, cmd))}")
    return proc.returncode


def pip_install():
    pkgs = [
        "transformers==4.38.2",
        "datasets==2.17.0",
        "accelerate==0.26.1",
        "numpy==1.26.4",
        "Cython<3",
        "six",
        "soundfile",
        "librosa",
        "pyarrow",
        "matplotlib==3.7.5",
        "tensorboard",
        "huggingface_hub==0.22.2",
        "safetensors",
        "requests",
    ]
    run([sys.executable, "-m", "pip", "install", "-q", "--retries", "10", *pkgs])
    # Remove JAX (built for NumPy 2.x) so transformers cannot import it.
    run(
        [sys.executable, "-m", "pip", "uninstall", "-y", "-q", "jax", "jaxlib"],
        check=False,
    )
    say("pip_install complete: numpy=1.26.4 jax_removed=true")


def preflight():
    """Fail fast with a clear message if any runtime dependency is missing."""
    mods = [
        "torch",
        "transformers",
        "datasets",
        "accelerate",
        "numpy",
        "six",
        "soundfile",
        "librosa",
        "pyarrow",
        "matplotlib",
        "safetensors",
        "requests",
    ]
    for name in mods:
        mod = importlib.import_module(name)
        say(f"PREFLIGHT {name}={getattr(mod, '__version__', 'ok')}")
    import torch

    say(
        "PREFLIGHT gpu="
        + torch.cuda.get_device_name(0)
        + f" vram_gb={torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f}"
        + f" gpu_count={torch.cuda.device_count()}"
    )


def github_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_release(headers):
    import requests

    r = requests.get(f"{GH_API}/releases/tags/{RELEASE_TAG}", headers=headers, timeout=60)
    r.raise_for_status()
    return r.json()


def asset_time(asset):
    try:
        return datetime.fromisoformat(asset["updated_at"].replace("Z", "+00:00"))
    except Exception:
        return datetime.min.replace(tzinfo=timezone.utc)


def download_checkpoint(headers, destination):
    import requests

    release = get_release(headers)
    candidates = [
        a
        for a in release.get("assets", [])
        if a["name"] in ("jasmine-tts-hindi-female.zip", CHECKPOINT_ASSET)
    ]
    if not candidates:
        raise SystemExit("no jasmine checkpoint asset in GitHub release; refusing to train from zero")
    asset = max(candidates, key=asset_time)
    say(
        f"checkpoint asset name={asset['name']} id={asset['id']} "
        f"size={asset['size']} updated={asset['updated_at']}"
    )
    r = requests.get(
        asset["url"],
        headers={**headers, "Accept": "application/octet-stream"},
        stream=True,
        timeout=1800,
    )
    r.raise_for_status()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with open(destination, "wb") as fh:
        for chunk in r.iter_content(1024 * 1024):
            if chunk:
                fh.write(chunk)
    with zipfile.ZipFile(destination) as zf:
        zf.extractall(OUT)
    ckpts = sorted(
        [p for p in OUT.glob("checkpoint-*") if p.is_dir()],
        key=lambda p: int(p.name.rsplit("-", 1)[-1]),
    )
    if not ckpts:
        raise SystemExit("checkpoint zip restored but no checkpoint-* directory found")
    print(
        f"CHECKPOINT_SOURCE checkpoint={ckpts[-1].name} "
        f"restored_from={asset['name']} kaggle_resume=true",
        flush=True,
    )
    return ckpts[-1]


def prepare_trainer():
    if not (TRAINER / ".git").exists():
        run(["git", "clone", "https://github.com/ylacombe/finetune-hf-vits.git", str(TRAINER)])
    run(["git", "checkout", VITS_COMMIT], cwd=TRAINER)
    plot = TRAINER / "utils" / "plot.py"
    text = plot.read_text()
    text = text.replace(
        "fig.canvas.tostring_rgb()",
        "np.asarray(fig.canvas.buffer_rgba())[..., :3].tobytes()",
    )
    if "tostring_rgb" in text:
        raise SystemExit("plot patch failed")
    plot.write_text(text)
    align = TRAINER / "monotonic_align"
    (align / "monotonic_align").mkdir(parents=True, exist_ok=True)
    run([sys.executable, "setup.py", "build_ext", "--inplace"], cwd=align)


def build_base_model():
    if not (BASE_MODEL / "config.json").exists():
        run(
            [
                sys.executable,
                "convert_original_discriminator_checkpoint.py",
                "--language_code",
                "hin",
                "--pytorch_dump_folder_path",
                str(BASE_MODEL),
            ],
            cwd=TRAINER,
        )
    if not (BASE_MODEL / "config.json").exists():
        raise SystemExit("base model conversion did not produce config.json")


def download_scripts():
    for name in ("train_real.py", "prepare_hindi_female.py"):
        target = WORK / name
        urllib.request.urlretrieve(f"{RAW}/{name}", str(target))
        say(f"downloaded {name} ({target.stat().st_size} bytes)")


def prepare_data():
    run(
        [
            sys.executable,
            str(WORK / "prepare_hindi_female.py"),
            "--max-clips",
            str(MAX_CLIPS),
            "--out",
            str(DATASET),
        ]
    )
    first = DATASET / "wavs" / "j_female_00000.wav"
    if not first.exists():
        raise SystemExit(f"dataset preflight failed: {first} missing")


def latest_ckpt():
    ckpts = [p for p in OUT.glob("checkpoint-*") if p.is_dir()]
    if not ckpts:
        return None
    return max(ckpts, key=lambda p: int(p.name.rsplit("-", 1)[-1]))


def stage_checkpoint(ckpt, zip_path, stage_dir):
    """Copy one checkpoint with tokenizer files into a standalone zip."""
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True)
    target = stage_dir / ckpt.name
    shutil.copytree(ckpt, target)
    for name in ("config.json", "special_tokens_map.json"):
        src = BASE_MODEL / name
        if src.exists():
            shutil.copy2(src, target / name)
    for src in BASE_MODEL.glob("tokenizer*"):
        shutil.copy2(src, target / src.name)
    if zip_path.exists():
        zip_path.unlink()
    shutil.make_archive(str(zip_path.with_suffix("")), "zip", str(stage_dir), ckpt.name)
    return zip_path


def upload_asset(name, path, headers, quiet=False):
    import requests

    if not path.exists() or path.stat().st_size == 0:
        raise SystemExit(f"asset {name} missing or empty")
    release = get_release(headers)
    for asset in release.get("assets", []):
        if asset["name"] == name:
            resp = requests.delete(asset["url"], headers=headers, timeout=60)
            if not quiet:
                say(f"deleted old {name}: HTTP {resp.status_code}")
    upload_url = release["upload_url"].split("{")[0] + "?name=" + quote(name)
    with open(path, "rb") as fh:
        resp = requests.post(
            upload_url,
            headers={**headers, "Content-Type": "application/octet-stream"},
            data=fh,
            timeout=3600,
        )
    if resp.status_code >= 300:
        raise SystemExit(f"upload {name} failed: HTTP {resp.status_code} {resp.text[:500]}")
    say(f"uploaded {name} ({path.stat().st_size} bytes)")


def progress_worker(headers):
    """Publish newest checkpoint every 10 minutes so a killed session loses <=10 min."""
    global PUBLISHED_STEP
    last_publish = time.time()
    last_beat = 0.0
    while not STOP_PROGRESS.is_set():
        now = time.time()
        ckpt = latest_ckpt()
        step = int(ckpt.name.rsplit("-", 1)[-1]) if ckpt else -1
        if now - last_beat >= 120:
            print(
                f"[KAGGLE_HEARTBEAT utc={utcnow()} step={step} "
                f"published_step={PUBLISHED_STEP} gpu_session_alive=true",
                flush=True,
            )
            last_beat = now
        if ckpt and step > PUBLISHED_STEP and now - last_publish >= PUBLISH_EVERY:
            try:
                zip_path = stage_checkpoint(
                    ckpt, WORK / "kaggle_progress.zip", WORK / "kaggle_progress_stage"
                )
                upload_asset(CHECKPOINT_ASSET, zip_path, headers, quiet=True)
                PUBLISHED_STEP = step
                last_publish = time.time()
                PROGRESS_JSON.write_text(
                    json.dumps(
                        {
                            "utc": utcnow(),
                            "checkpoint": ckpt.name,
                            "step": step,
                            "asset": CHECKPOINT_ASSET,
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                upload_asset("kaggle_live_progress.json", PROGRESS_JSON, headers, quiet=True)
                print(
                    f"[KAGGLE_PROGRESS utc={utcnow()} published checkpoint={ckpt.name} "
                    f"step={step} resume_safe=true]",
                    flush=True,
                )
            except Exception as exc:
                print(
                    f"[KAGGLE_PROGRESS_ERROR {type(exc).__name__}: {exc}]",
                    flush=True,
                )
                last_publish = time.time()
        STOP_PROGRESS.wait(30)


def train():
    ASSETS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        str(WORK / "train_real.py"),
        "--vits-dir",
        str(TRAINER),
        "--dataset-dir",
        str(DATASET),
        "--base-model",
        str(BASE_MODEL),
        "--output-dir",
        str(OUT),
        "--sample-path",
        str(ASSETS / "sample.wav"),
        "--seconds",
        str(SECONDS),
        "--batch-size",
        str(BATCH_SIZE),
        "--learning-rate",
        "2e-5",
        "--resume",
    ]
    say("TRAIN " + " ".join(str(c) for c in cmd))
    with open(LOG, "w", encoding="utf-8") as log:
        proc = subprocess.Popen(
            [str(c) for c in cmd],
            cwd=str(WORK),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        for line in proc.stdout:
            log.write(line)
            log.flush()
            print(line, end="", flush=True)
        rc = proc.wait()
    if rc not in (0, 124):
        raise SystemExit(f"trainer failed with exit code {rc}")
    say(f"trainer exit={rc}")


def stage_and_zip():
    latest = latest_ckpt()
    if not latest:
        raise SystemExit("no checkpoint saved")
    zip_path = stage_checkpoint(
        latest, ASSETS / CHECKPOINT_ASSET, WORK / "kaggle_final_stage"
    )
    say(f"staged {latest} -> {zip_path} ({zip_path.stat().st_size} bytes)")
    return latest, zip_path


def write_proof(latest):
    proof = WORK / "kaggle_proof.txt"
    lines = []
    if LOG.exists():
        keep = re.compile(
            r"CHECKPOINT_SOURCE|KAGGLE_PROGRESS|KAGGLE_HEARTBEAT|Resuming from checkpoint|"
            r"state load:|first missing keys|first unexpected keys|budget \d+s reached|"
            r"step_loss|loss_gen|total loss|refusing to fake"
        )
        text = LOG.read_text(errors="replace").splitlines()
        lines.extend(x for x in text if keep.search(x))
        lines.append("--- last 120 lines ---")
        lines.extend(text[-120:])
    proof.write_text("\n".join(lines) + "\n", encoding="utf-8")
    say(f"proof written: {proof}")
    return proof


def main():
    os.chdir(WORK)
    token_path = Path("/kaggle/input/jasmine-gh-secret/gh_token.txt")
    if token_path.exists():
        token = token_path.read_text().strip()
        say("GitHub token source: kaggle_secret_dataset")
    else:
        # Fallback injected at push time from the GitHub Actions secret. Kaggle
        # sometimes does not attach the private dataset to a queued script run.
        token = "__JASMINE_GH_TOKEN_FALLBACK__".strip()
        say("GitHub token source: injected_fallback (dataset not mounted)")
    if not token or token.startswith("__JASMINE_"):
        raise SystemExit("GitHub token is missing: neither secret dataset nor injected fallback is usable")
    headers = github_headers(token)

    import torch

    say(f"torch={torch.__version__} cuda_available={torch.cuda.is_available()}")
    if not torch.cuda.is_available():
        raise SystemExit("Kaggle kernel did not receive a GPU; refusing to run a fake CPU session")
    say("GPU=" + torch.cuda.get_device_name(0))
    say(
        f"gpu_count={torch.cuda.device_count()} batch_size={BATCH_SIZE} "
        f"seconds={SECONDS} publish_every={PUBLISH_EVERY}s"
    )

    pip_install()
    preflight()
    download_scripts()
    prepare_trainer()
    build_base_model()
    download_checkpoint(headers, WORK / "jasmine-tts-hindi-female.zip")
    prepare_data()

    watcher = threading.Thread(target=progress_worker, args=(headers,), daemon=True)
    watcher.start()
    try:
        train()
    finally:
        STOP_PROGRESS.set()
        watcher.join(timeout=60)

    latest, zip_path = stage_and_zip()
    proof = write_proof(latest)
    upload_asset(CHECKPOINT_ASSET, zip_path, headers)
    upload_asset("sample-kaggle.wav", ASSETS / "sample.wav", headers)
    upload_asset("training_report-kaggle.json", ASSETS / "training_report.json", headers)
    upload_asset("kaggle_proof.txt", proof, headers)
    say(f"DONE checkpoint={latest.name}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"KAGGLE_RUN_ERROR {type(exc).__name__}: {exc}", flush=True)
        raise
