# Jasmine — Roadmap

Where Jasmine is today and what is being worked on next. This is an indicative plan, not a
commitment to dates. Build-by-build engineering notes live in [docs/DEVLOG.md](docs/DEVLOG.md).

---

## ✅ Shipped

- **Voice-first assistant** in Hindi, English and Hinglish, with a hands-free “Jasmine” wake word.
- **700+ device tools** — calls, SMS, contacts, apps, settings, screen control, camera, alarms,
  calendar, files, media, web and more.
- **Four personas** (Friendly, Girlfriend, Serious, Independent Woman) on a provider-agnostic
  LLM layer with tool approvals and a localhost-only control bridge.
- **Voice engine** — intruder selfie, app lock, AI call screening and notification reader.
- **470+ connectors** and a live MCP registry, with per-agent MCP sync.
- **Built-in terminal** — real bash, Python, Git and Node.js on the phone, plus Claude Code,
  OpenCode, Codex and Antigravity agents.
- **Markets hub** — watchlists and voice-driven price alerts that survive restarts and keep
  checking in the background.
- **Hindi female TTS** — real MMS-VITS fine-tune with resumable GPU training runs.
- **Local crash logs** with version, device and full stack trace (newest 30 kept).

---

## 🚧 Next

- **Voice quality** — finish the Hindi female fine-tune, export an offline ONNX voice and use it
  as a fallback when the network is unavailable.
- **Wake word** — lower battery use and better recall for different microphones and accents.
- **Screen control** — wider coverage across OEM skins and Android versions.
- **MCP** — a browsable marketplace plus first-class browser, terminal and Android bridges.
- **Onboarding** — fewer steps, clearer permission explanations, better Hinglish copy.
- **Mini apps** — per-app signing, home-screen entries and an export format.

---

## 🔭 Exploring

- More Indian languages, starting with the languages most requested by users.
- A fully on-device brain fallback for offline use.
- Tablet and foldable layouts.

---

## 🐞 Feedback

Found a bug or have a feature request? Open an [issue](https://github.com/yakrajkc160-ui/Jasmine/issues)
with your app version, phone model and Android version.
