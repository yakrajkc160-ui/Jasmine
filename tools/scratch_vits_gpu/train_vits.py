#!/usr/bin/env python3
"""Coqui VITS scratch-training entrypoint used by `trainer.distribute`.

Random initialisation only: restore_path is always None. Called once per GPU
by `python -m trainer.distribute --script train_vits.py --gpus "0,1"`.

The character set is derived from the prepared Devanagari metadata.csv, never
from Coqui's English defaults.
"""

import os
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from trainer import Trainer, TrainerArgs

from TTS.tts.configs.shared_configs import BaseDatasetConfig, CharactersConfig
from TTS.tts.configs.vits_config import VitsConfig
from TTS.tts.datasets import load_tts_samples
from TTS.config.shared_configs import BaseAudioConfig
from TTS.tts.models.vits import Vits
from TTS.tts.utils.text.tokenizer import TTSTokenizer
from TTS.utils.audio import AudioProcessor

DATA = os.environ["JASMINE_DATA_DIR"]
OUT = os.environ.get("JASMINE_OUT_DIR", "/kaggle/working/run")
CONTINUE = os.environ.get("JASMINE_CONTINUE_PATH", "")
BATCH = int(os.environ.get("JASMINE_BATCH", "16"))
RANK = int(os.environ.get("LOCAL_RANK", os.environ.get("RANK", "0")))


def metadata_texts():
    """All transcripts the model can ever see (train + validation)."""
    texts = []
    for name in ("metadata.csv", "metadata_val.csv"):
        path = Path(DATA) / name
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if "|" not in line:
                    continue
                texts.append(line.split("|", 1)[1].strip())
    return texts


def is_devanagari(ch):
    cp = ord(ch)
    return 0x0900 <= cp <= 0x097F or 0xA8E0 <= cp <= 0xA8FF or 0x1CD0 <= cp <= 0x1CFF


def build_char_config(texts):
    """Explicit Devanagari-aware vocabulary from the actual corpus."""
    chars, puncts = Counter(), Counter()
    for t in texts:
        for ch in t:
            if ch.isspace() or unicodedata.category(ch).startswith("P") or ch in "|$@#&*":
                puncts[ch] += 1
            else:
                chars[ch] += 1

    deva = sorted([c for c in chars if is_devanagari(c)])
    others = sorted([c for c in chars if not is_devanagari(c)])
    punct_chars = sorted(puncts)
    if len(deva) < 40:
        raise SystemExit(f"STOP: only {len(deva)} Devanagari chars found — wrong metadata")

    # CharactersConfig explicitly replaces Coqui's English defaults.
    cfg = CharactersConfig(
        characters="".join(deva + others),
        punctuations="".join(punct_chars),
        phonemes="",
        pad="<PAD>",
        eos="<EOS>",
        bos="<BOS>",
        blank="<BLNK>",
        is_unique=True,
        is_sorted=False,
    )
    print(
        f"[CHAR_CONFIG] devanagari={len(deva)} other={len(others)} punctuation={len(punct_chars)} "
        f"english_default_present={any('A' <= c <= 'z' for c in cfg.characters)}",
        flush=True,
    )
    print(f"[CHAR_CONFIG] devanagari_set={''.join(deva)}", flush=True)
    return cfg, set(deva + others + punct_chars)


texts = metadata_texts()
char_cfg, corpus_chars = build_char_config(texts)

dataset_config = BaseDatasetConfig(
    formatter="ljspeech",
    meta_file_train="metadata.csv",
    meta_file_val="metadata_val.csv",
    path=DATA,
    language="hi",
)

audio_config = BaseAudioConfig(
    sample_rate=22050,
    win_length=1024,
    hop_length=256,
    num_mels=80,
    mel_fmin=0,
    mel_fmax=None,
)

config = VitsConfig(
    audio=audio_config,
    run_name="jasmine_hi_female_scratch_vits",
    batch_size=BATCH,
    eval_batch_size=8,
    batch_group_size=4,
    num_loader_workers=2,
    num_eval_loader_workers=2,
    run_eval=True,
    test_delay_epochs=-1,
    epochs=1000,
    text_cleaner="basic_cleaners",
    use_phonemes=False,
    characters=char_cfg,
    compute_input_seq_cache=True,
    print_step=50,
    print_eval=True,
    mixed_precision=True,  # fp16
    save_step=1000,
    run_eval_steps=5000,
    output_path=OUT,
    datasets=[dataset_config],
    cudnn_benchmark=False,
)

def syspin_formatter(root_path, meta_file, **kwargs):
    """2-column SYSPIN metadata: `wav/file.wav|Hindi text`."""
    items = []
    with open(os.path.join(root_path, meta_file), encoding="utf-8") as fh:
        for line in fh:
            cols = line.rstrip("\n").split("|", 1)
            if len(cols) < 2 or not cols[1].strip():
                continue
            rel = cols[0].strip()
            audio = rel if os.path.isabs(rel) else os.path.join(root_path, rel)
            items.append({
                "text": cols[1].strip(),
                "audio_file": audio,
                "speaker_name": "jasmine",
                "root_path": root_path,
            })
    return items


def _audio_processor(config):
    """Coqui version compatibility: older releases expose init_from_config."""
    if hasattr(AudioProcessor, "init_from_config"):
        return AudioProcessor.init_from_config(config)
    return AudioProcessor(config.audio)


def _tokenizer(config):
    if hasattr(TTSTokenizer, "init_from_config"):
        return TTSTokenizer.init_from_config(config)
    return TTSTokenizer(config), config


ap = _audio_processor(config)
tokenizer, config = _tokenizer(config)

# ---- Proof: tokenizer vocab actually contains the Devanagari corpus ----
chars_obj = tokenizer.characters
vocab = {c for c in (chars_obj.vocab if hasattr(chars_obj, "vocab") else chars_obj) if len(c) == 1}
special = {config.characters.pad, config.characters.eos, config.characters.bos, config.characters.blank}
vocab_with_special = vocab | {s for s in special if s}
deva_in_vocab = sorted(c for c in vocab if is_devanagari(c))
dropped = sorted(c for c in corpus_chars if c not in vocab_with_special)
print(
    f"[TOKENIZER_PROOF] vocab_size={len(vocab)} devanagari_in_vocab={len(deva_in_vocab)} "
    f"corpus_chars={len(corpus_chars)} dropped={len(dropped)} "
    f"default_english_a_z_present={len(set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz') & vocab)}",
    flush=True,
)
print(f"[TOKENIZER_PROOF] dropped_chars={''.join(dropped)!r}", flush=True)
if dropped:
    raise SystemExit(f"STOP: tokenizer dropped {len(dropped)} corpus characters: {''.join(dropped)!r}")
if len(deva_in_vocab) < 40:
    raise SystemExit("STOP: tokenizer vocabulary lacks Devanagari characters")

train_samples, eval_samples = load_tts_samples(
    config,
    formatter=syspin_formatter,
    eval_split=True,
    eval_split_max_size=config.eval_split_max_size,
    eval_split_size=config.eval_split_size,
)

model = Vits(config, ap, tokenizer, speaker_manager=None)

# SCRATCH guarantee: no pretrained generator/discriminator tensor is loaded.
args = TrainerArgs(continue_path=CONTINUE or None, restore_path=None)
print(
    f"[CONFIG] scratch=true restore_path=None continue_path={CONTINUE or 'none'} "
    f"batch_per_gpu={BATCH} fp16=true use_phonemes=false rank={RANK} samples={len(train_samples)}",
    flush=True,
)

trainer = Trainer(
    args,
    config,
    OUT,
    model=model,
    train_samples=train_samples,
    eval_samples=eval_samples,
    parse_command_line_args=False,
)
trainer.fit()
