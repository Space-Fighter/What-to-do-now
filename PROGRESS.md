# Progress

Read this first when continuing the work. Don't redo finished parts.

## The task

1. Explain the whole DayGoof project in a Claude deck: system design, AI system design, every table and column, every endpoint, file and function, with the ideas and drawings before the code.
2. Build the project: a Python server, and one app for iPhone and Android.

Deck: https://claude.ai/artifact/FyaEFEiDGT3XJu2rwMRS2n

## Rules

- "Claude deck" means the slides artifact, not Microsoft PowerPoint.
- Simple, short, complete sentences. Explain what each column, file, endpoint, function and library parameter is.
- Clear logical order. First the idea, then the file, then the function, then the code.
- Drawings must be completely readable inside the slides, without opening Excalidraw.
- Slide font: IBM Plex Sans, as in the AutopilotFocus slides.
- Server in Python with FastAPI and SQLAlchemy (models and API schemas kept apart), hosted on Oracle. App in React Native.
- The alarm must ring like the phone's own alarm clock: continuously, with a black screen and a locked phone, on iPhone and Android. A notification is shown too, and the voice says what to do.
- Work continuously within the subscription's allowance. Don't use paid extra usage.
- Commits are in the owner's name only, without co-author or Claude lines. Push only to `main-qs4tsk`. No pull request unless asked.
- Say plainly what hasn't been tested.

## Done

- [x] Server: written, 15 of 15 tests pass on a real Postgres, tried with a real MCP client.
- [x] App: screens, sync and ringing code written. Types are correct, 9 of 9 tests pass, the JavaScript builds for both phones.
- [x] Twelve drawings, including async JavaScript, ringing on time, Android and iPhone.
- [x] Deck source rewritten for the new design: 160 slides, all fit, all looked at.

## Left

- [x] Drawings uploaded, 160 slides live (version 1798482444-a294).
- [x] ARCHITECTURE.md and the READMEs rewritten; deck checked in the real viewer.
- [x] App screens checked in a browser with made-up tasks. They are on a slide (161 slides now).
- [x] Kotlin compiles against the Android 16 system classes, with stand-ins for androidx and Expo.
- [x] Full Android build works (APK for arm64 phones, 33 MB, saved in the scratchpad as `DayGoof.apk`; steps: `gradlew assembleRelease` with JDK 17, Android SDK 37, NDK 27.1).
- [x] Emulator (Android 14): the test alarm rang on time with the screen off, on the alarm volume, and kept ringing. That image has no real lock screen, voice engine or drawing, so those need a phone.
- [x] Emulator: Done stops it, it rings when the app is closed, and it rings after a restart.
- [x] Reminders and the scheduled task cancelled, test Postgres and emulator stopped.

## Can't be done here

- Compiling the Swift code (needs Apple's tools), ringing on a real phone, and running on the Oracle machine.
- [x] Second round: read all the code again, tested server and app together in the emulator, and fixed what turned up:
  - a sync could fail with "database is locked" (3 of 8 times; 0 of 16 after the fix)
  - if Android had closed the app, it didn't open on the alarm screen
  - a sync, an answer to an old alarm, or a broken voice could silence a ringing alarm
  - Stop before unlocking let the alarm ring again; Connect said "Connected" without an address
- [x] Pushed to GitHub, branch `main-qs4tsk`.
- [ ] The Swift changes from the second round are not compiled (needs Apple's tools).

## Version 2 (current)

Review and plan: [docs/architecture/PLAN-V2.md](docs/architecture/PLAN-V2.md). Follow the order in its section 8.

- [x] Architecture reviewed, plan written, speed of the main idea measured.
- [x] Skill `project-explainer`: the owner's rules for slides and diagrams.
- [x] Look of the prototype approved: https://claude.ai/artifact/58abZ5BBrvZzUvGzirqCDy
- [x] Prototype: Talk screen, and "Okay DayGoof" on the lock screen.
- [x] Steps 1 to 6: 48 server tests, 3 runner tests, 63 of 63 evals.
- [x] Step 9 for these steps: deck with 248 slides, new drawings, ARCHITECTURE.md.
- [x] Step 7: the new app (glass with chroma, Talk, sounds, voices, dark mode, "Okay DayGoof", sample day). APK: `downloads/DayGoof.apk`.
- [x] The deck's chapter about the phone shows the new app: 273 slides (version 1798532486-134f), new drawing “Okay DayGoof”.
- [x] Slides and drawings for the timer and for the glass: 278 slides, 19 drawings.
- [x] Project renamed from its first name to **DayGoof**: app, server, slides, drawings, wake phrase "Okay DayGoof". Own mascot and icon, drawn by `docs/logo/make.py`. App version 2.1.0.
- [ ] Step 8 needs the owner's Firebase and Oracle accounts.

The owner doesn't want a simplified version: good system design and AI system design, low cost, low latency. Read the docs before making claims.

## Now (29/30 Dec, the owner sleeps; work on without waiting)

Three things: Render's free plan as an always-on test server, the owner's own domain on their PC, and onboarding with GIFs.

- [x] `render/` + `render.yaml`: server and Claude Code in one free container (512 MB, 0.1 CPU). Tested in Docker with these limits: a chat needs at most 306 MB. Not yet tried at Render.
- [x] `/connect` page with a QR code, and the app's `connect` screen.
- [x] `server/compose.domain.yaml` + `setup_pc.py`: own domain through a Cloudflare Tunnel. Not yet tried with a real domain.
- [x] App: `welcome` (onboarding) and `setup` (guides with GIFs, drawn by `docs/setup/gifs/`).
- [x] Guides in `docs/setup/` (made by `make-docs.py` from `app/src/guides.json`).
- [x] New APK 2.2.0 in `downloads/`. Tried in the emulator: the welcome, the ring from a locked screen, and the link that connects. Not yet tried on a real phone.
- [x] Slides for all of this in the live deck: 299 slides, 21 drawings (version 1798568797-bb07).

## Customers (30 Dec)

DayGoof is for many customers. That is settled.

- [x] Server: sign-in with Google, Apple and email codes (`signin.py`, `accounts.py`), the paid API with our own agent loop (`claude.py`), limits per customer and per month (`usage.py`), delete account. 83 tests.
- [x] App 2.3.0: sign-in page, account card, sign out, delete account. 29 tests. `"server"` in `app/frontend-controls.json` is empty until the owner has a server; until then the app says "Accounts open soon".
- [x] Drawings: customers, sequence-sign-in, cost-guard, data-model-customers.
- [x] Live deck: 352 slides, new chapter 8 "Customers" (version 1798601270-38b4).
- [x] Steps for the owner: [docs/setup/customers.md](docs/setup/customers.md).
- [x] APK 2.3.0 in `downloads/`. Tried in the emulator with a pretend Google (its answer was sent back by a script, because the test browser there showed an empty page): signing in, also if Android closes the app meanwhile, Cancel, account card, sign out.
- [ ] Never tried with the real Google, Apple, Resend or Claude API: that needs the owner's accounts.
- [ ] Before a store: a privacy page, a web page for deleting an account, https app links instead of `daygoof://`.

## Secretary (30 Dec)

After Skip, DayGoof acts like a secretary with a boss: it argues once with a true reason and offers 15 minutes, then it does what the owner says.

- [x] Server: `secretary.py`, migration 0007, `reopen`, a yes before removing or skipping most of a day. 101 tests.
- [x] Evals with the real Claude: 70 of 71, the 8 secretary cases 24 of 24 in three rounds. Weak point: "clear my whole day" and "yes" left a task behind in 2 of 28.
- [x] App 2.4.0: after an alarm's Skip the lock screen speaks and shows four buttons. 32 tests.
- [x] Slides and drawing written (357 slides). [ ] Live deck not updated yet, APK 2.4.0 not built, emulator test of Skip not finished.

## The owner's feedback on 2.3.0 (30 Dec), in this order

1. [ ] Voice conversation must feel like ChatGPT's or Claude's voice mode. Now it uses the phone's own recognition and voice: hears badly, sounds robotic. All options are allowed. Measured here (2 threads of a cloud computer, made-up voices, so not real accents):
   - listening: Moonshine base 135 MB, 3.4% wrong words, 4.1% with noise, 0.19 s. Parakeet 631 MB, 3.1%, 0.44 s. Nemotron 11.8%, Zipformer 21.6%.
   - speaking: Supertonic 92 MB (version 3: 142 MB), 0.2 s for a short sentence. Pocket 0.9 s.
   - paid: Gemini Live about $0.005 a minute in, $0.018 out. Deepgram Flux listening $0.0065 a minute (from search results, not from the official pages).
2. [x] Today didn't show a new task until the app was opened again (`database.ts`, `sync.ts`). Fixed with tests, not in an APK yet.
3. [ ] Like Claude Code for scheduling: question cards to tap, asks how long a task takes, shows the plan before big changes, visible steps, undo.
4. [ ] Backgrounds: solid colours, more pictures, an own photo.

## Next step

With the owner:

0. Hear what they think of the new app.
1. Install the app on a phone and go through the checklist in `app/README.md`.
2. The owner wants both: Oracle with Neon as the real one, their own PC as a test copy with its own data. PC: `python server/setup_pc.py`, steps in `server/README.md`. Tested in Docker with a stand-in for Tailscale.
3. Answer the questions on the last slide.
