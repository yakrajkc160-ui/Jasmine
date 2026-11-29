#!/usr/bin/env python3
"""Real MMS-VITS Hindi female fine-tune driver (no fake losses, no fake ONNX).

Runs the proven ylacombe/finetune-hf-vits trainer against the prepared female
Hindi dataset, honours a wall-clock budget, and renders a real WAV sample.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time

SAMPLE_TEXT = "नमस्ते, मैं जैस्मीन हूँ। आज आपकी क्या मदद कर सकती हूँ?"


def latest_checkpoint(output_dir: str):
    if not os.path.isdir(output_dir):
        return None
    candidates = [
        os.path.join(output_dir, d)
        for d in os.listdir(output_dir)
        if d.startswith("checkpoint-") and os.path.isdir(os.path.join(output_dir, d))
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: int(p.rsplit("-", 1)[-1]))


def build_config(args) -> dict:
    return {
        "project_name": "jasmine_hindi_female_voice",
        "push_to_hub": False,
        "hub_model_id": None,
        "report_to": [],
        "output_dir": args.output_dir,
        "overwrite_output_dir": not args.resume,
        "dataset_name": args.dataset_dir,
        "dataset_config_name": None,
        "audio_column_name": "audio",
        "text_column_name": "text",
        "train_split_name": "train",
        "eval_split_name": "train",
        "full_generation_sample_text": args.sample_text,
        "max_duration_in_seconds": 12.0,
        "min_duration_in_seconds": 1.0,
        "max_tokens_length": 450,
        "model_name_or_path": args.base_model,
        "preprocessing_num_workers": 4,
        "do_train": True,
        "do_eval": True,
        "eval_steps": 100,
        "per_device_eval_batch_size": args.batch_size,
        "max_eval_samples": 12,
        "num_train_epochs": 1000,
        "per_device_train_batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "adam_beta1": 0.8,
        "adam_beta2": 0.99,
        "warmup_ratio": 0.01,
        "group_by_length": False,
        "do_step_schedule_per_epoch": True,
        "weight_disc": 3,
        "weight_fmaps": 1,
        "weight_gen": 1,
        "weight_kl": 1.5,
        "weight_duration": 1,
        "weight_mel": 35,
        "save_steps": 25,
        "save_total_limit": 3,
        "logging_steps": 10,
        "fp16": False,
        "seed": 456,
        "resume_from_checkpoint": "latest" if args.resume else None,
        "dataloader_num_workers": 2,
    }


def run_training(args, config_path: str) -> int:
    cmd = [sys.executable, os.path.join(args.vits_dir, "run_vits_finetuning.py"), config_path]
    print("[train] " + " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, cwd=args.vits_dir, start_new_session=True)
    deadline = time.time() + args.seconds
    while proc.poll() is None:
        if time.time() >= deadline:
            print(f"[train] budget {args.seconds}s reached; stopping after last saved checkpoint", flush=True)
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=90)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
            return 124
        time.sleep(5)
    return proc.returncode


def render_sample(args) -> str:
    import soundfile as sf
    import torch
    from transformers import VitsConfig, VitsModel, VitsTokenizer

    source = latest_checkpoint(args.output_dir) or args.output_dir
    print(f"[sample] loading {source}", flush=True)
    tokenizer = VitsTokenizer.from_pretrained(args.base_model)

    # Trainer checkpoints contain weights but no config.json. Build the model
    # from the base config, then load the fine-tuned weights explicitly.
    #
    # IMPORTANT: ylacombe's trainer applies weight norm to the HiFi-GAN decoder
    # and to flow.conv_pre/conv_post before saving intermediate checkpoints.
    # Those tensors are stored as `weight_g`/`weight_v`. A plain VitsModel does
    # not have those parameters, so `strict=False` silently skipped the whole
    # trained vocoder and the sample sounded like an untrained robot. Recreate
    # the training-time parameter names, load, then remove weight norm again.
    config = VitsConfig.from_pretrained(args.base_model)
    model = VitsModel(config)
    model.decoder.apply_weight_norm()
    for flow in model.flow.flows:
        torch.nn.utils.weight_norm(flow.conv_pre)
        torch.nn.utils.weight_norm(flow.conv_post)
    weights = None
    for name in ("model.safetensors", "pytorch_model.bin"):
        candidate = os.path.join(source, name)
        if os.path.isfile(candidate):
            weights = candidate
            break
    if weights is None:
        raise SystemExit(f"no model weights found in {source}")
    if weights.endswith(".safetensors"):
        from safetensors.torch import load_file
        state = load_file(weights)
    else:
        state = torch.load(weights, map_location="cpu")
    load_result = model.load_state_dict(state, strict=False)
    missing = list(load_result.missing_keys)
    unexpected = list(load_result.unexpected_keys)
    print(
        f"[sample] state load: tensors={len(state)} missing={len(missing)} unexpected={len(unexpected)}",
        flush=True,
    )
    if missing:
        print(f"[sample] first missing keys: {missing[:8]}", flush=True)
    if unexpected:
        print(f"[sample] first unexpected keys: {unexpected[:8]}", flush=True)
    if missing or unexpected:
        raise SystemExit("checkpoint state dict does not match inference model; refusing to fake a sample")

    model.decoder.remove_weight_norm()
    for flow in model.flow.flows:
        torch.nn.utils.remove_weight_norm(flow.conv_pre)
        torch.nn.utils.remove_weight_norm(flow.conv_post)
    model.eval()
    inputs = tokenizer(args.sample_text, return_tensors="pt")
    with torch.no_grad():
        waveform = model(**inputs).waveform
    os.makedirs(os.path.dirname(args.sample_path), exist_ok=True)
    sf.write(args.sample_path, waveform[0].float().cpu().numpy(), model.config.sampling_rate)
    print(f"[sample] wrote {args.sample_path}", flush=True)
    return source


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--vits-dir", required=True)
    p.add_argument("--dataset-dir", required=True)
    p.add_argument("--base-model", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--sample-path", required=True)
    p.add_argument("--seconds", type=int, default=18000)
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--learning-rate", type=float, default=2e-5)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--sample-text", default=SAMPLE_TEXT)
    p.add_argument("--config-out", default=None)
    args = p.parse_args()

    # The upstream trainer runs with cwd=$VITS_DIR, so every path in its JSON
    # config must be absolute or it will look inside the cloned trainer repo.
    args.dataset_dir = os.path.abspath(args.dataset_dir)
    args.output_dir = os.path.abspath(args.output_dir)
    args.sample_path = os.path.abspath(args.sample_path)
    first_wav = os.path.join(args.dataset_dir, "wavs", "j_female_00000.wav")
    if not os.path.isfile(first_wav):
        raise SystemExit(f"preflight failed: {first_wav} missing")
    os.makedirs(args.output_dir, exist_ok=True)
    config = build_config(args)
    config_path = args.config_out or os.path.join(args.output_dir, "training_config.json")
    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2, ensure_ascii=False)

    code = run_training(args, config_path)
    checkpoint = latest_checkpoint(args.output_dir)
    if code not in (0, 124):
        raise SystemExit(f"trainer failed with exit code {code}")
    if not checkpoint and code != 0:
        raise SystemExit("training stopped before any checkpoint was saved")

    source = render_sample(args)
    report = {
        "status": "trained" if code == 0 else "checkpointed_budget_reached",
        "source_model": "facebook/mms-tts-hin",
        "base_checkpoint": args.base_model,
        "final_checkpoint": source,
        "dataset": args.dataset_dir,
        "sample": args.sample_path,
        "sample_text": args.sample_text,
        "seconds": args.seconds,
        "batch_size": args.batch_size,
        "learning_rate": args.learning_rate,
        "license": "CC BY-NC 4.0 (derived from Meta MMS; non-commercial)",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    report_path = os.path.join(os.path.dirname(args.sample_path), "training_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("## Real Hindi female TTS training\n\n")
            fh.write(f"- Status: **{report['status']}**\n")
            fh.write(f"- Checkpoint: `{source}`\n")
            fh.write(f"- Sample: `{args.sample_path}`\n")
    print(f"[train] DONE status={report['status']} checkpoint={source}", flush=True)


if __name__ == "__main__":
    main()
