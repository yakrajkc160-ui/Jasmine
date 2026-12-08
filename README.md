<div align="center">

<img src="docs/banner.svg" alt="Jasmine — voice-first Android assistant for Hindi, English and Hinglish" width="100%">

<br>

**She speaks Hindi, English and Hinglish — and actually gets things done on your phone.**

<br>

[![Latest release](https://img.shields.io/github/v/release/yakrajkc160-ui/Jasmine?style=for-the-badge&label=release&color=7C3AED)](https://github.com/yakrajkc160-ui/Jasmine/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/yakrajkc160-ui/Jasmine/total?style=for-the-badge&color=0EA5E9)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Platform](https://img.shields.io/badge/platform-Android%20ARM64-3DDC84?style=for-the-badge)](https://github.com/yakrajkc160-ui/Jasmine/releases)
[![Kotlin](https://img.shields.io/badge/Kotlin-Jetpack%20Compose-7F52FF?style=for-the-badge&logo=kotlin&logoColor=white)](https://kotlinlang.org)
[![Stars](https://img.shields.io/github/stars/yakrajkc160-ui/Jasmine?style=for-the-badge&label=stars&color=F59E0B)](https://github.com/yakrajkc160-ui/Jasmine/stargazers)

[⬇ Download](#-download) · [What she does](#-say-it--she-does-it) · [Install](#-install) · [Report a bug](#-something-not-working-report-it) · [Roadmap](ROADMAP.md)

</div>

---

## 🌸 Meet Jasmine

Jasmine is a native Android personal assistant — not a chat window with a voice bolted on. You talk, she
understands, and then **she does the thing on your phone**: dials the call, sends the message, opens the
app, changes the setting, reads the notification, sets the alarm, checks the market.

She is built for how we actually speak — full Hindi, full English, or both in one sentence:

> *“Jasmine, mom ko call karo.”*
> *“Alarm 6:30 baje laga do.”*
> *“Bitcoin ka rate kya hai?”*

No menus to learn. No commands to memorise. Just say it.

---

## 🗣 Say it — she does it

| You say | She does |
| --- | --- |
| “Papa ko call karo” | Finds the contact and dials, hands-free |
| “Riya ko SMS bhejo — aa rahi hoon” | Sends the message |
| “Alarm 6:30 baje laga do” | Creates the alarm |
| “Camera kholo” | Opens the camera |
| “Volume 50% karo” | Sets the volume |
| “Battery kitni hai?” | Reads battery and system info |
| “Bitcoin ka rate kya hai?” | Pulls the live price and can set an alert |
| “Calculator kholo” | Launches the app |

…and hundreds more, across calls, messages, contacts, apps, settings, screen control, camera, alarms,
calendar, files, media and the web.

---

## ✨ Why she feels different

- **She finishes the task.** 700+ real device tools — not just answers, actions.
- **She understands Hinglish.** Mixed sentences, English app names, Hindi intent.
- **She keeps your hand off the screen.** Hands-free wake word, screen control and voice-first flows.
- **She has a personality.** Friendly, Girlfriend, Serious and Independent Woman — same skills, different tone.
- **She runs on your key.** Pick your provider, paste your key, choose a model. No subscription wall.
- **She can go deep.** A built-in terminal with Claude Code, OpenCode, Codex and Antigravity agents, plus
  470+ connectors and the MCP registry — for the days you want more than a phone assistant.

| Area | Highlights |
| --- | --- |
| 📱 **Device control** | Calls, SMS, contacts, apps, settings, volume, display, screen control, camera, alarms, calendar, files, web, calculator, converters |
| 🧠 **Brain** | Provider-agnostic LLM layer with tool calling, approvals and sandboxed execution |
| 🎭 **Personas** | Friendly, Girlfriend, Serious, Independent Woman |
| 🛡 **Security** | Intruder selfie, app lock (fingerprint / face / screen lock), AI call screening, notification reader |
| 🔌 **Connectivity** | 470+ built-in connectors, MCP registry and one-command MCP servers |
| 💻 **Terminal** | Real bash — Python, Git, Node.js — with coding agents on the phone |
| 📈 **Markets** | Crypto watchlists and voice-driven price alerts that keep running in the background |
| ⚙️ **Automation** | Auto-reply, auto-accept calls, smart-home webhooks, routines and scheduled actions |
| 🩺 **Self-check** | Built-in App Tester: 25 safe checks, full auto screen walk, Hindi report you can copy or share |

Accessibility access is optional: it unlocks full screen control, but calls, messages, media and most
everyday tools work without it.

---

## 📦 Download

> **One APK. Your own key. Your phone.** No subscription, no account wall — install it, say “Jasmine”,
> and she is ready.

| File | Size | Notes |
| --- | --- | --- |
| `Jasmine-v4.3.66.apk` | ~97 MB | Official ARM64 build — [latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest) |
| `jasmine-rootfs-arm64.zip` | 641.62 MB | Terminal environment for the built-in shell — [rootfs release](https://github.com/yakrajkc160-ui/Jasmine/releases/tag/jasmine-rootfs-arm64-20261126-v2) |

➡️ **[Get the latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest)** · **[Direct APK download](https://github.com/yakrajkc160-ui/Jasmine/releases/latest/download/Jasmine-v4.3.66.apk)**

The APK is built and published by the project owner. Install it directly, or use
`adb install Jasmine-v4.3.66.apk`. Builds are **ARM64 only** (`arm64-v8a`) — the same architecture the
terminal environment ships for.

---

## 🚀 Install

1. Download the APK from the [latest release](https://github.com/yakrajkc160-ui/Jasmine/releases/latest)
   and allow installs from your browser or file manager when prompted.
2. Open Jasmine and finish the setup wizard (language, persona, permissions).
3. In **Settings → Personal & Keys**, paste your provider key, verify it and pick a model.
4. Grant only the permissions you actually want — microphone, notifications, contacts, accessibility, etc.
5. Optional: download the rootfs and let Jasmine unpack the built-in terminal on first use.

That’s it — say “Jasmine” and start.

---

## 🐞 Something not working? Report it

Jasmine is under active development, so **some features are still in beta** and may behave differently
on different phones and Android versions. If something does not work on your device, please report it —
every report is read, and bugs are fixed as quickly as possible.

- **[Report a bug](https://github.com/yakrajkc160-ui/Jasmine/issues/new?template=bug_report.yml)** —
  include the app version, phone model, Android version and the exact steps. Never paste API keys.
- **[Request a feature](https://github.com/yakrajkc160-ui/Jasmine/issues/new?template=feature_request.yml)**
- **[See open reports](https://github.com/yakrajkc160-ui/Jasmine/issues)** — you can comment on any
  issue to add your phone model or a simple “same here”, which helps prioritise fixes.
- **App crashed?** Attach the newest file from `Android/data/ai.jasmine/files/crash_logs`.

No account or email needed beyond a GitHub login. The developer reads these reports and tries to fix
reported problems as soon as possible.

---

## 🏗 Under the hood

- **Kotlin + Jetpack Compose** with a Material 3 UI.
- **Provider-agnostic LLM layer** (Gemini by default) with tool calling, approvals and sandboxed execution.
- **Local bridge** bound to localhost with a constant-time token check — no public control port.
- **Termux-compatible terminal runtime** with a real PTY, session tabs and an embedded package bootstrap.
- **On-device wake word** — the “Jasmine” model and its training code are in this repo.
- **Firebase** for optional sync: schema and security rules live in this repo (`firestore.rules`,
  `firebase-blueprint.json`).
- **Crash logs** saved locally (`Android/data/ai.jasmine/files/crash_logs`), newest 30 kept, never uploaded.

---

## 📁 What’s in this repository

```text
docs/banner.svg                   repository banner
docs/CHANGELOG.md                 recent changes
docs/releases/                    full release notes
firestore.rules                   Firebase security rules
firebase-blueprint.json           backend data model
scripts/                          small build/maintenance helpers
tools/wakeword_trainer/           “Jasmine” wake-word model, training code and ONNX output
version.properties                current app version
```

The Android application source is private. This repository hosts the **official ARM64 builds**, the
backend schema and the wake-word model.

---

## 🗺 Roadmap

Shipped and planned work is summarised in [ROADMAP.md](ROADMAP.md). Recent release notes live in
[docs/CHANGELOG.md](docs/CHANGELOG.md).

---

## 🔐 Privacy

- Your provider key is stored on the device and used only for the provider you choose.
- Device actions run locally; the model only receives what a task needs.
- Nothing is uploaded except the requests you trigger and the optional Firebase sync you enable.
- The terminal and MCP features run inside the app sandbox and are opt-in.

---

## 📄 License

Proprietary — © 2026 Yakraj. All rights reserved. See [LICENSE](LICENSE).

Third-party components (Android Jetpack, OkHttp, Firebase, Termux libraries and packages) remain under
their own licences.

---

<div align="center">

**Ready to hand your phone to Jasmine?**

[⬇ Download the latest APK](https://github.com/yakrajkc160-ui/Jasmine/releases/latest) · [⭐ Star the repo](https://github.com/yakrajkc160-ui/Jasmine/stargazers)

<sub>If Jasmine makes your day easier, a star helps someone else find her.</sub>

</div>
