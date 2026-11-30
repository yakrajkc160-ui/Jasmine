#!/usr/bin/env python3
"""Render four fixed Hindi test sentences from a scratch-VITS checkpoint."""

import argparse
import os
from pathlib import Path

import soundfile as sf
from TTS.config import load_config
from TTS.tts.models.vits import Vits
from TTS.tts.utils.text.tokenizer import TTSTokenizer
from TTS.utils.audio import AudioProcessor

def _audio_processor(config):
    """Coqui version compatibility: older releases expose init_from_config."""
    if hasattr(AudioProcessor, "init_from_config"):
        return AudioProcessor.init_from_config(config)
    return AudioProcessor(config.audio)


def _tokenizer(config):
    if hasattr(TTSTokenizer, "init_from_config"):
        return TTSTokenizer.init_from_config(config)
    return TTSTokenizer(config), config


def _audio_processor(config):
    """Coqui version compatibility: older releases expose init_from_config."""
    if hasattr(AudioProcessor, "init_from_config"):
        return AudioProcessor.init_from_config(config)
    return AudioProcessor(config.audio)


def _tokenizer(config):
    if hasattr(TTSTokenizer, "init_from_config"):
        return TTSTokenizer.init_from_config(config)
    return TTSTokenizer(config), config


def _audio_processor(config):
    """Coqui version compatibility: older releases expose init_from_config."""
    if hasattr(AudioProcessor, "init_from_config"):
        return AudioProcessor.init_from_config(config)
    return AudioProcessor(config.audio)


def _tokenizer(config):
    if hasattr(TTSTokenizer, "init_from_config"):
        return TTSTokenizer.init_from_config(config)
    return TTSTokenizer(config), config


def _audio_processor(config):
    """Coqui version compatibility: older releases expose init_from_config."""
    if hasattr(AudioProcessor, "init_from_config"):
        return AudioProcessor.init_from_config(config)
    return AudioProcessor(config.audio)


def _tokenizer(config):
    if hasattr(TTSTokenizer, "init_from_config"):
        return TTSTokenizer.init_from_config(config)
    return TTSTokenizer(config), config


SENTENCES = {
    "normal": "नमस्ते, मैं जैस्मिन हूँ और आज मौसम बहुत अच्छा है।",
    "question": "आप क्यों नहीं आए? क्या आप बीमार हैं?",
    "numbers": "आज तारीख 29 नवंबर 2026 है और समय पाँच बजकर बीस मिनट है।",
    "long": (
        "भारत के गाँवों में किसान धान और गेहूँ की खेती करते हैं। "
        "स्कूल में बच्चे हिंदी और अंग्रेज़ी दोनों भाषाएँ सीखते हैं। "
        "डॉक्टर सलाह देते हैं कि रोज़ाना अच्छा भोजन करें और थोड़ी देर टहलें। "
        "बैंक में पैसा जमा करते समय तारीख और राशि ध्यान से देखनी चाहिए।"
    ),
}


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--checkpoint", required=True)
    ap_.add_argument("--out", required=True)
    args = ap_.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    config = load_config(os.path.join(args.checkpoint, "config.json"))
    audio_processor = _audio_processor(config)
    tokenizer, config = _tokenizer(config)
    model = Vits(config, audio_processor, tokenizer, speaker_manager=None)
    model.load_checkpoint(config, args.checkpoint, eval=True)
    model.cuda()
    model.eval()

    for name, text in SENTENCES.items():
        wav = model.inference(text)
        sf.write(str(out / f"{name}.wav"), wav, config.audio.sample_rate, subtype="PCM_16")
        print(f"[SAMPLE] {name} chars={len(text)} sec={len(wav)/config.audio.sample_rate:.2f}", flush=True)


if __name__ == "__main__":
    main()
