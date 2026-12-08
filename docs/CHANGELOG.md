# Changelog

Release notes for the public Android builds. Download the newest APK from the
[releases page](https://github.com/yakrajkc160-ui/Jasmine/releases).

---

## v4.3.66 — current

[Full release notes and APK](https://github.com/yakrajkc160-ui/Jasmine/releases/tag/v4.3.66)

The latest ARM64 build. Adds **App Tester** — a built-in health check for the phone and the app.

**New**
- **Settings → App Tester:** one tap runs 25 safe, read-only checks — storage, RAM, battery
  optimisation, overlay, exact alarms, 8 permissions, accessibility, notification reader, speech
  recognition, internet, provider key accepted by Google, live market price, database, local bridge,
  price alerts and crash log. Each result shows PASS / WARN / FAIL with a plain-language reason.
- **“Poora app auto-test”:** opens every tab and about 45 screens by itself, presses up to 8 safe
  buttons per screen, and flags crashes, freezes, screens that do not open and error lines in logcat.
  If the app crashes, the walk is saved and continues after relaunch.
- **Hindi report:** total result first, then what is broken with “क्या हुआ” and “क्या करें”, then what
  works, then crash details. Copy or share it as plain text — no tables or markup.
- **Deeper checks:** AI answer, 13 read-only device tools, terminal command, speech engine, Live
  connection setup, trading maths, phone security, app structure, memory and thread counts, and a
  comparison with the previous run.
- **Nightly check** around 3 AM with a morning notification, plus warning screenshots on Android 11+.

**Improved**
- Crash logger now writes to the folder the in-app health check already reads, so crash alerts
  actually fire; a second copy stays in `crash_logs` for file managers.
- Steps before a crash (last 20 screens and button presses) are saved in every crash file.
- Voice Test is now reachable from a button inside App Tester.

**Safety**
- App Tester never deletes, trades, calls, sends, saves, confirms, starts, stops or shares. It is
  read-only by design.

---

## v4.3.65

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
