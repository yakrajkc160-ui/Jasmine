#!/usr/bin/env python3
"""Jasmine scratch VITS trainer (Kaggle T4 x2).

No pretrained weights. Two GPUs via `python -m trainer.distribute`.
Rank 0 only publishes checkpoints every 10 minutes to a GitHub release.
"""

import importlib.metadata as md
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# GitHub token is read from Kaggle Secrets at runtime; never injected into code.
WORK = Path("/kaggle/working")
OUT = WORK / "run"
UPLOADS = WORK / "uploads"
SAMPLES = WORK / "samples"
DATA = Path(os.environ.get("JASMINE_DATA_DIR", "/kaggle/input/jasmine-syspin-hindi-female-cpu"))
TRAIN_SCRIPT = Path(os.environ.get("JASMINE_SCRIPT", "/kaggle/working/train_vits.py"))
REPO = "yakrajkc160-ui/Jasmine"
TAG = "jasmine-tts-scratch-vits"
UPLOAD_EVERY = 600


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    print(f"[{now()}] {msg}", flush=True)


TOOL_STATUS = []


def record(name, status, version):
    TOOL_STATUS.append({"tool": name, "status": status, "version": version})
    say(f"TOOL {name} | {status} ({version})")


def pv(dist):
    try:
        return md.version(dist)
    except Exception:
        return None


def ensure_pkg(dist, module=None):
    v = pv(dist)
    if module and not v:
        try:
            v = getattr(__import__(module), "__version__", None) or pv(dist)
        except Exception:
            v = None
    if v:
        record(dist, "already installed", v)
        return
    say(f"TOOL {dist} | NOT FOUND -> installing now")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--retries", "10", dist], check=True)
    v = pv(dist)
    if not v:
        record(dist, "INSTALL FAILED", "none")
        raise SystemExit(f"STOP: tool install failed -> {dist}")
    record(dist, "installed now", v)


def preflight():
    say("=== PREFLIGHT (GPU kernel; install only missing tools) ===")
    ensure_pkg("coqui-tts", "TTS")
    ensure_pkg("soundfile")
    if importlib.util.find_spec("trainer.distribute") is None:
        say("TOOL trainer.distribute | NOT FOUND -> installing now")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "trainer"], check=False)
    if importlib.util.find_spec("trainer.distribute"):
        record("trainer.distribute", "already installed" if pv("trainer") else "installed now", pv("trainer") or "module found")
    else:
        record("trainer.distribute", "INSTALL FAILED", "none")
        raise SystemExit("STOP: python -m trainer.distribute is unavailable")
    nv = shutil.which("nvidia-smi")
    if nv:
        p = subprocess.run([nv, "--version"], capture_output=True, text=True)
        v = re.search(r"[\d.]+", p.stdout or "").group(0)
        record("nvidia-smi", "already installed", v)
    else:
        record("nvidia-smi", "INSTALL FAILED", "none")
        raise SystemExit("STOP: nvidia-smi missing")
    say(f"=== PREFLIGHT DONE: {len(TOOL_STATUS)} tools ===")


def gpu_rows():
    p = subprocess.run(
        ["nvidia-smi", "--query-gpu=index,name,utilization.gpu,memory.used", "--format=csv,noheader"],
        capture_output=True,
        text=True,
    )
    rows = []
    for line in (p.stdout or "").strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) >= 4:
            try:
                mem = float(parts[3].split()[0])
            except Exception:
                mem = 0.0
            rows.append({"index": parts[0], "name": parts[1], "util": parts[2], "mem_mib": mem})
    return rows


def print_gpu(tag):
    rows = gpu_rows()
    for r in rows:
        say(f"GPU_PROOF {tag} gpu={r['index']} name={r['name']} util={r['util']} mem_mib={r['mem_mib']:.0f}")
    return rows


def read_token(secret_name, mounted_name):
    """Kaggle Secret first; private mounted dataset fallback (no source injection)."""
    try:
        from kaggle_secrets import UserSecretsClient

        v = UserSecretsClient().get_secret(secret_name) or ""
        if v:
            say(f"SECRET {secret_name} read via UserSecretsClient")
            return v
    except Exception as exc:
        say(f"SECRET {secret_name} unavailable: {type(exc).__name__}: {str(exc)[:160]}")
    p = Path("/kaggle/input/jasmine-runtime-secrets") / mounted_name
    if p.exists():
        say(f"SECRET {secret_name} read from private mounted dataset")
        return p.read_text(encoding="utf-8").strip()
    return ""


def gh_headers():
    tok = os.environ.get("JASMINE_GH_TOKEN", "") or read_token("JASMINE_GH_TOKEN", "gh_token.txt")
    if not tok or tok.startswith("__"):
        say("CHECKPOINT_UPLOAD disabled: no token available")
        return None
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}


def release_info(h):
    import requests

    r = requests.get(f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}", headers=h, timeout=30)
    if r.status_code == 200:
        return r.json()
    if r.status_code == 404:
        c = requests.post(
            f"https://api.github.com/repos/{REPO}/releases",
            headers=h,
            json={"tag_name": TAG, "name": TAG, "body": "Scratch VITS checkpoints from Jasmine TTS (CC BY 4.0 data)."},
            timeout=30,
        )
        if c.status_code in (200, 201):
            return c.json()
    say(f"GH_RELEASE unavailable: {r.status_code} {r.text[:150]}")
    return None


def resume_newest(h):
    import requests

    info = release_info(h)
    if not info:
        return "none"
    best = None
    for a in info.get("assets", []):
        m = re.fullmatch(r"checkpoint-(\d+)\.zip", a["name"])
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), a)
    if not best:
        return "none"
    step, asset = best
    target = WORK / "resume" / f"checkpoint-{step}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    say(f"RESUME downloading checkpoint-{step}.zip ({asset['size']} bytes)")
    with requests.get(asset["browser_download_url"], headers=h, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(target, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    with zipfile.ZipFile(target) as z:
        z.extractall(OUT)
    say(f"RESUME checkpoint-{step} extracted to {OUT}")
    return str(OUT)


def newest_checkpoint():
    dirs = [p for p in OUT.glob("checkpoint_*") if p.is_dir()]
    return max(dirs, key=lambda p: int(re.search(r"(\d+)$", p.name).group(1))) if dirs else None


def upload_checkpoint(h, ckpt):
    import requests

    step = int(re.search(r"(\d+)$", ckpt.name).group(1))
    info = release_info(h)
    if not info:
        return False
    UPLOADS.mkdir(parents=True, exist_ok=True)
    zip_path = UPLOADS / f"checkpoint-{step}.zip"
    if not zip_path.exists():
        shutil.make_archive(str(UPLOADS / f"checkpoint-{step}"), "zip", ckpt)
    name = zip_path.name
    for a in info.get("assets", []):
        if a["name"] == name:
            requests.delete(a["url"], headers=h, timeout=60)
    url = f"https://uploads.github.com/repos/{REPO}/releases/{info['id']}/assets?name={name}"
    with open(zip_path, "rb") as fh:
        r = requests.post(
            url,
            headers={**h, "Content-Type": "application/zip"},
            data=fh,
            timeout=1800,
        )
    ok = r.status_code in (200, 201)
    say(f"CHECKPOINT_UPLOAD {name} bytes={zip_path.stat().st_size} http={r.status_code} ok={ok}")
    return ok


def render_samples(ckpt, step):
    if step % 5000 != 0:
        return
    marker = SAMPLES / f".done-{step}"
    if marker.exists():
        return
    say(f"SAMPLE_TRIGGER step={step} checkpoint={ckpt.name}")
    p = subprocess.run(
        [sys.executable, str(WORK / "sample.py"), "--checkpoint", str(ckpt), "--out", str(SAMPLES / f"step-{step}")],
        capture_output=True,
        text=True,
        timeout=1200,
    )
    for line in (p.stdout or "").splitlines():
        say(line)
    if p.returncode != 0:
        say(f"SAMPLE_FAILED step={step}: {(p.stderr or '')[-400:]}")
    else:
        marker.touch()


def tail_log(path, n=12):
    try:
        lines = path.read_text(errors="replace").splitlines()
        return lines[-n:]
    except Exception:
        return []


def main():
    global DATA
    preflight()
    if not (DATA / "metadata.csv").exists():
        for p in Path("/kaggle/input").rglob("metadata.csv"):
            if (p.parent / "wav").is_dir() and (p.parent / "dataset_report.json").exists():
                DATA = p.parent
                say(f"DATA_DIR_FALLBACK {DATA}")
                break
    DATA.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("metadata.csv", "metadata_val.csv", "dataset_report.json", "ATTRIBUTION.txt"):
        if not (DATA / name).exists():
            raise SystemExit(f"STOP: mounted dataset missing {name} at {DATA}")
    report = json.loads((DATA / "dataset_report.json").read_text(encoding="utf-8"))
    say(
        f"DATA proof hours={report.get('total_hours')} clips={report.get('total_clips_kept')} "
        f"val={report.get('val_clips')} test={report.get('test_eval_clips')} sr={report.get('target_sr')}"
    )
    rows = print_gpu("before_training")
    if len(rows) < 2:
        raise SystemExit("STOP: fewer than 2 T4 GPUs visible")

    h = gh_headers()
    cont = resume_newest(h) if h else "none"
    say(f"RESUME_SOURCE {cont} | RESTORE_PATH none | SCRATCH weights only when resume=none")

    env = dict(os.environ)
    env.update(
        {
            "JASMINE_DATA_DIR": str(DATA),
            "JASMINE_OUT_DIR": str(OUT),
            "JASMINE_CONTINUE_PATH": "" if cont == "none" else cont,
            "JASMINE_BATCH": os.environ.get("JASMINE_BATCH", "16"),
            "CUDA_VISIBLE_DEVICES": "0,1",
            "PYTHONUNBUFFERED": "1",
        }
    )
    log_path = WORK / "train.log"
    lf = open(log_path, "ab")
    cmd = [
        sys.executable,
        "-m",
        "trainer.distribute",
        "--script",
        str(TRAIN_SCRIPT),
        "--gpus",
        "0,1",
    ]
    say(f"TRAIN_CMD {' '.join(cmd)}")
    proc = subprocess.Popen(cmd, env=env, stdout=lf, stderr=subprocess.STDOUT)
    say(f"TRAIN_PID {proc.pid}")

    time.sleep(120)
    rows = print_gpu("after_120s")
    active = [r for r in rows if r["mem_mib"] > 100]
    if len(active) < 2:
        say(f"GPU_PROOF FAILED: only {len(active)} GPU(s) have memory allocated")
        proc.terminate()
        raise SystemExit(2)
    say("GPU_PROOF PASS: both GPUs have allocated memory")

    last_upload = time.time()
    uploaded_steps = set()
    sampled_steps = set()
    while proc.poll() is None:
        time.sleep(60)
        for line in tail_log(log_path, 4):
            if "loss" in line.lower() or "step" in line.lower():
                say(f"TRAIN_LOG {line[:200]}")
        rows = print_gpu("heartbeat")
        ckpt = newest_checkpoint()
        if not ckpt:
            continue
        step = int(re.search(r"(\d+)$", ckpt.name).group(1))
        say(f"HEARTBEAT latest_checkpoint={ckpt.name} step={step}")
        if time.time() - last_upload >= UPLOAD_EVERY and step not in uploaded_steps:
            if upload_checkpoint(h, ckpt) if h else False:
                uploaded_steps.add(step)
                last_upload = time.time()
        if step % 5000 == 0 and step not in sampled_steps:
            sampled_steps.add(step)
            render_samples(ckpt, step)

    say(f"TRAIN_EXIT code={proc.returncode}")
    rows = print_gpu("final")
    ckpt = newest_checkpoint()
    if ckpt:
        render_samples(ckpt, int(re.search(r"(\d+)$", ckpt.name).group(1)))
        if h:
            upload_checkpoint(h, ckpt)
    say("=== TRAINING SESSION PROOF COMPLETE ===")
    sys.exit(proc.returncode or 0)


if __name__ == "__main__":
    main()
