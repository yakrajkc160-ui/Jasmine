#!/usr/bin/env python3
"""Coqui VITS scratch-training entrypoint used by `trainer.distribute`.

Random initialisation only: restore_path is always None. Called once per GPU
by `python -m trainer.distribute --script train_vits.py --gpus "0,1"`.
"""

import os

from trainer import Trainer, TrainerArgs

from TTS.tts.configs.shared_configs import BaseDatasetConfig
from TTS.tts.configs.vits_config import VitsConfig
from TTS.tts.datasets import load_tts_samples
from TTS.tts.models.vits import Vits, VitsAudioConfig
from TTS.tts.utils.text.tokenizer import TTSTokenizer
from TTS.utils.audio import AudioProcessor

DATA = os.environ["JASMINE_DATA_DIR"]
OUT = os.environ.get("JASMINE_OUT_DIR", "/kaggle/working/run")
CONTINUE = os.environ.get("JASMINE_CONTINUE_PATH", "")
BATCH = int(os.environ.get("JASMINE_BATCH", "16"))

dataset_config = BaseDatasetConfig(
    formatter="ljspeech",
    meta_file_train="metadata.csv",
    meta_file_val="metadata_val.csv",
    path=DATA,
    language="hi",
)

audio_config = VitsAudioConfig(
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
    compute_input_seq_cache=True,
    print_step=50,
    print_eval=True,
    mixed_precision=True,  # fp16
    save_step=1000,
    eval_step=5000,
    output_path=OUT,
    datasets=[dataset_config],
    cudnn_benchmark=False,
)

ap = AudioProcessor.init_from_config(config)
tokenizer, config = TTSTokenizer.init_from_config(config)
train_samples, eval_samples = load_tts_samples(
    dataset_config,
    eval_split=True,
    eval_split_max_size=config.eval_split_max_size,
    eval_split_size=config.eval_split_size,
)

model = Vits(config, ap, tokenizer, speaker_manager=None)

# SCRATCH guarantee: no pretrained generator/discriminator tensor is loaded.
args = TrainerArgs(continue_path=CONTINUE or None, restore_path=None)
print(
    f"[CONFIG] scratch=true restore_path=None continue_path={CONTINUE or 'none'} "
    f"batch_per_gpu={BATCH} fp16=true use_phonemes=false samples={len(train_samples)}",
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
