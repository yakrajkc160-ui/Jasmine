# Jasmine real Hindi female TTS training

This directory now runs **real** training. The old `train_model.py` wrote a ~4 KB
fake ONNX header and printed hardcoded losses; it has been removed.

## Pipeline

Trigger `Jasmine TTS - Real Hindi Female Voice Training` from Actions.

1. `prepare_hindi_female.py` streams `SPRINGLab/IndicTTS-Hindi` (IIT Madras
   IndicTTS, CC BY 4.0), keeps only female clips, resamples them to 22.05 kHz
   mono WAV, and writes a local parquet dataset plus `metadata.csv`.
2. The workflow converts `facebook/mms-tts-hin` into a training checkpoint with
   the discriminator from `facebook/mms-tts` (`full_models/hin/D_100000.pth`)
   using `ylacombe/finetune-hf-vits` (pinned commit `6f3f51f`).
3. `train_real.py` runs that trainer with true loss computation, saves a
   checkpoint every 25 steps, stops at the configured wall-clock budget, and
   renders an actual WAV sample from the trained checkpoint.
4. The newest checkpoint is uploaded as an artifact and automatically restored
   on the next run, so training resumes and accumulates hours across runs.
   The final bundle is published under release tag `jasmine-tts-hindi-female`.

## Limits / honesty

- This public repository has unlimited GitHub Actions minutes. Hosted runners
  still have **2 vCPU, no GPU and a 6 h job cap**, so each run is capped at 5 h
  and resumes from the last checkpoint instead of restarting.
- The current public checkpoint is `checkpoint-2775` (renderer fixed so the
  trained HiFi-GAN decoder and flow weights are actually loaded).
- This produces a **real Hindi female voice**. Explicit "happy/angry/sad"
  emotion conditioning is **not** in this MMS-VITS recipe; that needs a second
  stage with labelled emotional speech.
- `facebook/mms-tts-hin` is `CC BY-NC 4.0`; derived weights are non-commercial.

## Local rerun

```bash
pip install torch==2.1.2+cpu transformers==4.38.2 datasets==2.17.0 \
  accelerate==0.26.1 numpy\<2 "Cython\<3" soundfile librosa pyarrow matplotlib
git clone https://github.com/ylacombe/finetune-hf-vits.git /tmp/vits-finetune
(cd /tmp/vits-finetune/monotonic_align && mkdir -p monotonic_align && python3 setup.py build_ext --inplace)
python3 tools/tts_trainer/prepare_hindi_female.py --max-clips 400
python3 tools/tts_trainer/train_real.py \
  --vits-dir /tmp/vits-finetune \
  --dataset-dir tools/tts_trainer/dataset_hindi_female \
  --base-model /path/to/jasmine-base-hin-train \
  --output-dir tools/tts_trainer/output \
  --sample-path tools/tts_trainer/output_assets/sample.wav \
  --seconds 18000
```
