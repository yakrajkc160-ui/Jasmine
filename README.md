# Jasmine 🌸

[![Latest release](https://img.shields.io/github/v/release/yakrajkc160-ui/Jasmine?style=for-the-badge&label=latest%20release&color=7C3AED)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Downloads](https://img.shields.io/github/downloads/yakrajkc160-ui/Jasmine/total?style=for-the-badge&color=0EA5E9)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Platform](https://img.shields.io/badge/platform-Android%20ARM64-3DDC84?style=for-the-badge)](https://github.com/yakrajkc160-ui/Jasmine/releases)

**A voice-first Android assistant that speaks Hindi, English and Hinglish — and actually gets things done on your phone.**

---

## 📦 Downloads

The official **ARM64 root filesystem** image for Jasmine is published here as a GitHub release.

| File | Size | Link |
| --- | --- | --- |
| `jasmine-rootfs-arm64.zip` | 641.62 MB | [Download latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest) |

> The Android application source stays in the private repository. This public repository also hosts the **real Hindi female TTS training pipeline**, its checkpoints and its samples.

## 🗣️ Hindi female TTS

The real MMS-VITS fine-tune (no fake losses, no simulated ONNX files) lives in
`tools/tts_trainer/` and runs from the Actions workflow
`train-tts.yml`. Each run resumes from the newest checkpoint published under the
[`jasmine-tts-hindi-female`](https://github.com/yakrajkc160-ui/Jasmine/releases/tag/jasmine-tts-hindi-female)
release, so training accumulates across runs instead of restarting.

Derived weights are non-commercial: `facebook/mms-tts-hin` is `CC BY-NC 4.0`.

## ✨ Highlights

- **700+ device tools** by voice — calls, SMS, contacts, apps, settings, camera, alarms, calendar, files, web and more.
- **Gemini-powered brain** with Friendly, Girlfriend, Serious and Independent Woman modes.
- **Voice engine** — intruder selfie, app lock (fingerprint / face / screen lock), AI call screening, notification reader.
- **470+ built-in connectors** plus the live MCP registry.
- **Hinglish-first** setup and controls, made for everyday phone use.

## 🚀 Getting started

1. Download the rootfs image from the [latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest).
2. Install the Jasmine app on your ARM64 Android device.
3. Open the app and finish the setup wizard.
4. In **Settings → Personal & Keys**, add your provider key and verify it.
5. Grant the permissions you want — Accessibility unlocks full screen control.

## 🗺 Roadmap

Shipped and planned features are tracked in [ROADMAP.md](ROADMAP.md).

## 📄 License

© 2026 Yakraj. All rights reserved.
