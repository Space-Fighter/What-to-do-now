# DayPilot app

One app for iPhone and Android: React Native, Expo and TypeScript. The ringing is in `modules/daypilot-alarm`, in Kotlin and Swift.

## Check the code

    npm install
    npm run check
    npm test

## Put it on your phone

Not tried yet: these steps are the plan. "Expo Go" won't work, because it doesn't contain our ringing code.

1. Make a free Expo account, then run `npx eas-cli login`.
2. Android: `npx eas-cli build --profile phone --platform android`
3. iPhone: `npx eas-cli build --profile phone --platform ios`. This needs an Apple developer account ($99 a year), but no Mac.
4. Open the link that Expo shows on your phone, and install the app.
5. In the app's **Settings**, enter the server address and the **device key**.
6. On **Today**, fix every red card.

## Test the ring on a real phone

Use **Ring a test alarm** in Settings. It rings after one minute.

- [ ] The screen is black and the phone is locked: it rings without a break and speaks the task.
- [ ] Silent mode is on.
- [ ] Flight mode is on.
- [ ] The app was swiped away.
- [ ] Android: the phone was restarted before the alarm.
- [ ] Done, Snooze and Skip each stop the sound. After Snooze it rings again 10 minutes later.

On iPhones older than iOS 26, five sounds play for about 90 seconds, and the silent switch mutes them.
