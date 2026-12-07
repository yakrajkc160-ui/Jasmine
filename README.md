<div align="center">

<img src="docs/banner.svg" alt="Jasmine — voice-first Android assistant for Hindi, English and Hinglish" width="100%">

<br>

**She speaks Hindi, English and Hinglish — and actually gets things done on your phone.**

<br>

[![Version](https://img.shields.io/badge/version-4.3.65-7C3AED?style=for-the-badge)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Downloads](https://img.shields.io/github/downloads/yakrajkc160-ui/Jasmine/total?style=for-the-badge&color=0EA5E9)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Platform](https://img.shields.io/badge/platform-Android%20ARM64-3DDC84?style=for-the-badge)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Kotlin](https://img.shields.io/badge/Kotlin-Jetpack%20Compose-7F52FF?style=for-the-badge&logo=kotlin&logoColor=white)](https://kotlinlang.org)

[Download](#-download) · [Features](#-what-she-can-do) · [Install](#-install) · [Hindi TTS](#-hindi-female-tts) · [Dev log](docs/DEVLOG.md)

</div>

---

## 🌸 What is Jasmine?

Jasmine is a native Android personal assistant — not a chat window with a voice bolted on. She listens,
reasons with a modern LLM, and then **performs the task on the device**: dialling, messaging, opening apps,
changing settings, reading notifications, taking a selfie, setting alarms, checking markets and more.

She is built for Indian phone habits: the whole experience — onboarding, commands and replies — works in
**Hindi, English and Hinglish**, including mixed-language sentences like *"Jasmine, mom ko call karo"*.

> This public repository hosts the **official release builds**, the **Hindi female TTS research pipeline**,
> the **wake-word model** and the app's **Firebase backend schema**. The Android application source itself
> is private.

---

## ✨ What she can do

| Area | Highlights |
| --- | --- |
| 🎙 **Natural voice** | Hindi / English / Hinglish, barge-in friendly, hands-free wake word (“Jasmine”) |
| 📱 **700+ device tools** | Calls, SMS, contacts, apps, settings, volume, display, screen control, camera, alarms, calendar, files, web, calculator, converters |
| 🧠 **Gemini brain** | Fast reasoning, tool use and multi-step tasks, with your own provider key |
| 🎭 **Four personas** | Friendly, Girlfriend, Serious and Independent Woman — same skills, different tone |
| 🛡 **Voice engine** | Intruder selfie, app lock (fingerprint / face / screen lock), AI call screening, notification reader |
| 🔌 **Connectors & MCP** | 470+ built-in connectors plus the live MCP registry and one-command MCP servers |
| 💻 **Built-in terminal** | Real bash on the phone — Python, Git, Node.js — with Claude Code, OpenCode, Codex and Antigravity agents |
| 📈 **Markets hub** | Live crypto prices, watchlists and voice-driven price alerts that keep running in the background |
| ⚙️ **Automation** | Auto-reply, auto-accept calls, smart-home webhooks, routines and scheduled actions |

Accessibility access is optional: it unlocks full screen control, but calls, messages, media and most
everyday tools work without it.

---

## 📦 Download

| File | Size | Notes |
| --- | --- | --- |
| `Jasmine-v4.3.65.apk` | ~97 MB | Signed release build, ARM64 — [latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest) |
| `jasmine-rootfs-arm64.zip` | 641.62 MB | Terminal environment for the built-in shell — [rootfs release](https://github.com/yakrajkc160-ui/Jasmine/releases/tag/jasmine-rootfs-arm64-20261126-v2) |

➡️ **[Get the latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest)**

The APK is signed by the project owner. Install it directly, or use `adb install Jasmine-v4.3.65.apk`.
Builds are **ARM64 only** (`arm64-v8a`) — the same architecture the terminal environment ships for.

---

## 🚀 Install

1. Download the APK from the [latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest)
   and allow installs from your browser or file manager when prompted.
2. Open Jasmine and finish the setup wizard (language, persona, permissions).
3. In **Settings → Personal & Keys**, paste your provider key, verify it and pick a model.
4. Grant only the permissions you actually want — microphone, notifications, contacts, accessibility, etc.
5. Optional: download the rootfs and let Jasmine unpack the built-in terminal on first use.

---

## 🏗 Under the hood

- **Kotlin + Jetpack Compose**, single-activity, Material 3 UI.
- **Provider-agnostic LLM layer** (Gemini by default) with tool calling, approvals and sandboxed execution.
- **Local bridge** bound to localhost with a constant-time token check — no public control port.
- **Termux-compatible terminal runtime** with a real PTY, session tabs and an embedded package bootstrap.
- **Firebase** for optional sync: schema and security rules live in this repo (`firestore.rules`,
  `firebase-blueprint.json`).
- **Crash logs** saved locally (`Android/data/ai.jasmine/files/crash_logs`), newest 30 kept, never uploaded.

---

## 🗣 Hindi female TTS

Jasmine ships a real Hindi female voice, fine-tuned from `facebook/mms-tts-hin` with **MMS-VITS** on
roughly 80 hours of Hindi speech (RASA + SYSPIN). No simulated losses, no placeholder ONNX files.

- Training and sampling code: [`tools/tts_trainer/`](tools/tts_trainer/)
- GPU workflow: [`.github/workflows/scratch-vits-gpu.yml`](.github/workflows/scratch-vits-gpu.yml)
- Datasets and checkpoints: published privately; weights are resumed from the newest checkpoint so
  training accumulates across runs.
- A short sample and the training report live in
  [`app/src/main/assets/models/tts/`](app/src/main/assets/models/tts/).

**Licence note:** derived weights inherit the non-commercial terms of `facebook/mms-tts-hin`
(CC BY-NC 4.0) and are not for commercial use.

---

## 📁 Repository layout

```text
app/src/main/assets/models/tts/   sample audio + training report
docs/banner.svg                   repository banner
docs/DEVLOG.md                    chronological engineering log
firestore.rules                   Firebase security rules
firebase-blueprint.json           backend data model
scripts/                          small build/maintenance helpers
tools/tts_trainer/                Hindi female MMS-VITS fine-tune
tools/scratch_vits_gpu/           scratch VITS training + sampling
tools/syspin_cpu_prep/            SYSPIN dataset preparation
tools/wakeword_trainer/           “Jasmine” wake-word model + ONNX output
```

---

## 🗺 Roadmap

Shipped and planned work is summarised in [ROADMAP.md](ROADMAP.md). Detailed, dated engineering notes
live in [docs/DEVLOG.md](docs/DEVLOG.md).

---

## 🔐 Privacy

- Your provider key is stored on the device and used only for the provider you choose.
- Device actions run locally; the model only receives what a task needs.
- Nothing is uploaded except the requests you trigger and the optional Firebase sync you enable.
- The terminal and MCP features run inside the app sandbox and are opt-in.

---

## 📄 License

Proprietary — © 2026 Yakraj. All rights reserved. See [LICENSE](LICENSE).

Third-party components (Android Jetpack, OkHttp, Firebase, Termux libraries and packages, model weights)
remain under their own licences.
