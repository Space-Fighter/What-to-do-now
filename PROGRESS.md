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

## The owner's feedback on 2.3.0 (30 Dec), version 2.5.0

1. [x] Voice conversation on Android: tap once and talk, interrupt at any time. Silero, Parakeet v2 and Supertonic 3 run on the phone, free and private, after one download of 611 MB. Phones under 6 GB of memory, or too slow ones, use Moonshine (240 MB together) (`modules/daygoof-voice`, `engine.ts`, `ears.ts`, `conversation.ts`). A slow phone, and iPhone for now, uses its own voice and ears. Licences: `docs/setup/voices.md`.
   - Accents, tested with 7 made-up Indian voices (Piper l2arctic and vctk), 12 sentences: Moonshine 24% wrong words, Parakeet v2 15%, with the names of my plan 10 to 11% (`Engine.kt`, hotwords). Real voices not tested.
   - If accents are a problem on a real phone: Deepgram Flux for listening ($0.0065 a minute, from search results). Most natural, but paid: Gemini Live.
2. [x] Today shows a new task at once (`database.ts`, `sync.ts`).
3. [x] Like Claude Code for scheduling: question cards (`ask_me`), preview of a new day (`planner.show_schedule`, migration 0008), visible steps, undo. Evals 82 of 83. 106 server tests, 50 app tests.
4. [x] Backgrounds: 13 pictures, 12 solid colours, an own photo. The veil over a picture fits its brightness, so words stay readable.
- [x] Slides (385) and the drawings `voice-talk` and `cards`, live deck updated.
- [x] The mascot has no ears any more: app, icon, guide films, slides (`docs/logo/make.py`).
- [x] APK 2.5.0 in `downloads/`. In the emulator: question cards, the voice models load, Talk opens the microphone in call mode and closes after silence. Not tested: a spoken talk on a real phone, Parakeet inside the app on a phone (its Kotlin code ran on a computer), the natural alarm voice, an own photo.

## 2.5.1 (30 Dec)

- [x] The app knows its server: `https://daygoof.com`. Before, the address was empty, so there were no sign-in buttons.
- [x] "I run my own server" and the test ring are only in `DayGoof-testing.apk` (`testing` in `frontend-controls.json`). Both apps have the same id, so one takes the place of the other.
- [ ] The owner: on the server, `/v1/auth/ways` says false for Google, Apple and email. Missing: the newest server code, and the keys of each way in `server/.env` (`docs/setup/customers.md`). Sign-in needs no `ANTHROPIC_API_KEY`.

## 2.6.0 (30 Dec)

- [x] The new voices were hidden: a download that was offered once. Now Today, Talk and the welcome offer it until it is there, the old voices are folded away, and an old voice chosen earlier no longer stays after the download (`engine.ts`).
- [x] Talk has solid boxes, dark or white like the theme. Settings, Look: solid, a colour, or liquid glass.
- [x] "What DayGoof knows about me" (`app/knows.tsx`): week, facts, notes with their whole text, photos. Add and delete.
- [x] A photo of a timetable or a notice (`app/photo.tsx`): the phone reads it (ML Kit, Vision on iPhone, `modules/daygoof-eyes`), ordinary code finds days and times (`timetable.ts`), I check it. The photo stays on the phone.
- [x] Google Calendar through the phone's calendar, no Google key (`calendar.ts`, server `calendar_copy.py`, migration 0009, a new table only): events keep their time free, the plan is copied into a calendar, the assistant can move or remove an event.
- [x] APK 2.6.0 in `downloads/`: signature and permissions checked.
- [ ] Not tried on a real phone. The server on Oracle needs this version first, with `alembic upgrade head`.
- [ ] Slides and drawings don't show 2.6.0 yet.

## 2.7.0 (30 Dec): who thinks

- [x] Free version: a model on the customer's phone (`src/brain.ts` with llama.rn, server `phone.py` and `small.py`). The server sends what to read and a grammar down the open chat line. The model writes only commands, and the server carries them out with all the usual rules. Tasks are named, not numbered: with numbers the small models took the wrong ones.
- [x] Paid version: Gemini (`gemini.py`, `users.plus`, migration 0010, one new column), switched on by hand with `python -m src.plus`. Never tried with a real key. Prices are from other price lists, because Google's page was out of reach.
- [x] The phone's model is Gemma 4 E2B in 4 bit (2.6 GB, phones with 8 GB of memory). `mend.py` checks its commands against my words. 91 of 99 sentences right, 11 of 16 on sentences it never saw (server/evals/RESULTS.md). Smaller models changed the plan wrongly.
- [ ] Try it on a real phone: speed, memory, battery.
- [ ] Payments in the app.

## Next step

With the owner:

0. Hear what they think of the new app.
1. Install the app on a phone and go through the checklist in `app/README.md`.
2. The owner wants both: Oracle with Neon as the real one, their own PC as a test copy with its own data. PC: `python server/setup_pc.py`, steps in `server/README.md`. Tested in Docker with a stand-in for Tailscale.
3. Answer the questions on the last slide.
