"""Publish the already-prepared SYSPIN output as a private Kaggle dataset.

Mounts the completed prep kernel's output as input; no audio is reprocessed.
"""

import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say(msg):
    print(f"[{now()}] {msg}", flush=True)


SRC = Path("/kaggle/input/jasmine-syspin-cpu-data-prep/syspin_prepared")
DST = Path("/kaggle/working/publish_dataset")
DATASET_REF = "yakrajkc/jasmine-syspin-hindi-female-cpu"


def token():
    try:
        from kaggle_secrets import UserSecretsClient

        v = UserSecretsClient().get_secret("KAGGLE_API_TOKEN") or ""
        if v:
            say("SECRET KAGGLE_API_TOKEN read via UserSecretsClient")
            return v
    except Exception as exc:
        say(f"SECRET KAGGLE_API_TOKEN unavailable: {type(exc).__name__}")
    p = Path("/kaggle/input/jasmine-runtime-secrets/kaggle_key.txt")
    if p.exists():
        say("SECRET KAGGLE_API_TOKEN read from private mounted dataset")
        return p.read_text(encoding="utf-8").strip()
    return ""


def main():
    if not (SRC / "metadata.csv").exists():
        raise SystemExit(f"NO_PREPARED_DATA at {SRC}")
    shutil.rmtree(DST, ignore_errors=True)
    DST.mkdir(parents=True)
    count = 0
    for entry in SRC.iterdir():
        target = DST / entry.name
        if entry.is_dir():
            target.mkdir()
            for f in entry.iterdir():
                try:
                    os.link(f, target / f.name)
                except OSError:
                    shutil.copy2(f, target / f.name)
                count += 1
        elif entry.is_file():
            try:
                os.link(entry, target)
            except OSError:
                shutil.copy2(entry, target)
            count += 1
    say(f"PUBLISH_SOURCE {SRC} files={count}")
    with open(DST / "dataset-metadata.json", "w", encoding="utf-8") as fh:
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

    tok = token()
    if not tok:
        raise SystemExit("NO_KAGGLE_TOKEN")
    os.environ["KAGGLE_API_TOKEN"] = tok
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    owner, slug = DATASET_REF.split("/")
    existing = api.dataset_list(user=owner, search=slug)
    if any(d.ref == DATASET_REF for d in (existing or [])):
        api.dataset_create_version(folder=str(DST), version_notes=f"prepared v3 {now()}", dir_mode="tarbo", quiet=False)
        say(f"DATASET_PUBLISH updated {DATASET_REF}")
    else:
        api.dataset_create_new(folder=str(DST), dir_mode="tarbo", public=False, quiet=False)
        say(f"DATASET_PUBLISH created {DATASET_REF} (private)")
    say("PUBLISH_DONE")


if __name__ == "__main__":
    main()
