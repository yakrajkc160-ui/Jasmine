# Changelog

Release notes for the public Android builds. Download the newest APK from the
[releases page](https://github.com/yakrajkc160-ui/Jasmine/releases).

---

## v4.3.65 — current

[Full release notes and APK](https://github.com/yakrajkc160-ui/Jasmine/releases/tag/v4.3.65)

The latest ARM64 build. Adds crash visibility and a set of fixes for markets and background work.

**Fixed**
- Voice price alerts now work for any coin with a USDT pair, not only the original seven.
- Alerts no longer disappear or come back: add/remove updates a single thread-safe list, so an alert
  added while the background checker runs is not erased, and a fired alert stays gone.
- The Watch & Alerts list refreshes every 15 seconds, so fired alerts leave the screen.
- The background checker retries after a network error instead of stopping.

**New**
- Crash log: each crash is saved as a text file in `Android/data/ai.jasmine/files/crash_logs`, with
  time, app version, phone model, Android version and the full stack trace. Newest 30 are kept.

**Improved**
- Hardening pass across all Kotlin sources, manifests and resources; no hard-coded secrets and no
  trust-all SSL.

---

## v4.3.0

**Onboarding**
- Agent choice is a real on/off switch, shared with Settings → Server → Agents. Nothing is enabled by
  default.
- New Terminal App Setup step after the agent choice.
- Refreshed environment setup and onboarding screens.

---

## v4.2.104

**Built-in terminal**
- A real terminal inside Jasmine: bash, Python, Git and Node.js, with session tabs, pinch zoom and a
  full modifier/symbol key row.
- Commands from the voice assistant and coding agents run in the same built-in environment.
- First use offers a guided setup that downloads and verifies the base environment.

---

## v4.2.72

**Power tools**
- MCP marketplace with real one-command servers.
- File explorer with search, multi-select, archive and extract.
- In-app browser with tabs, desktop mode and DevTools.
- Code editor with find & replace, diff, run and a Git panel.
