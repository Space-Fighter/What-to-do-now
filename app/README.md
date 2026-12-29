# DayGoof app

One app for iPhone and Android: React Native, Expo and TypeScript. The ringing is in `modules/daygoof-alarm`, in Kotlin and Swift.

## Where things are

| Folder or file | What it is |
|---|---|
| `src/app/` | The screens: Today, Talk, History, Settings, the ringing alarm, and the lock screen assistant |
| `src/app/welcome.tsx` | The first minutes: sound, permissions, a test ring, the server |
| `src/app/setup.tsx`, `guides.json` | The guides with moving pictures. `python ../docs/setup/make-docs.py` makes the same guides as pages, `node ../docs/setup/gifs/make.js` draws the pictures |
| `src/app/connect.tsx` | Opens from the server's QR code |
| `src/Glass.tsx` | The liquid glass and its rainbow edges (chroma) |
| `src/assistant.ts`, `ears.ts`, `voice.ts` | The conversation, my speech to text, and the spoken answers |
| `frontend-controls.json` | All numbers and colours of the look. More `chroma` gives stronger rainbow edges |
| `modules/daygoof-alarm/` | The ringing |
| `modules/daygoof-wake/` | "Okay DayGoof" (Android only) |

## Check the code

    npm install
    npm run check
    npm test

## Put it on your phone

The Android app has been built on Linux (last section), but Expo's cloud build hasn't been tried yet. "Expo Go" won't work, because it doesn't contain our ringing code.

1. Make a free Expo account, then run `npx eas-cli login`.
2. Android: `npx eas-cli build --profile phone --platform android`
3. iPhone: `npx eas-cli build --profile phone --platform ios`. This needs an Apple developer account ($99 a year), but no Mac.
4. Open the link that Expo shows on your phone, and install the app.
5. Open the app. The welcome leads through everything.

## Test the ring on a real phone

Use **Ring a test alarm** in Settings. It rings after one minute.

- [ ] The screen is black and the phone is locked: it rings without a break and speaks the task.
- [ ] Silent mode is on.
- [ ] Flight mode is on.
- [ ] The app was swiped away.
- [ ] Android: the phone was restarted before the alarm.
- [ ] Done, Snooze and Skip each stop the sound. After Snooze it rings again 10 minutes later.

On iPhones older than iOS 26, five sounds play for about 90 seconds, and the silent switch mutes them.

## Build the Android app without Expo's cloud

This is how it was built and checked. It needs JDK 17, Android SDK platform 37, build tools 37.0.0 and NDK 27.1.12297006.

    npx expo prebuild --platform android
    cd android
    ./gradlew -PreactNativeArchitectures=arm64-v8a assembleRelease

The file appears in `app/build/outputs/apk/release/`. It is signed with Expo's public test key. That is fine for your own phone, but not for the Play Store. `android/` is made by the first command, so don't commit it.
