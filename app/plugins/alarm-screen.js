// Lets the app open over the lock screen and light it up, as an alarm clock does.
const { withAndroidManifest, AndroidConfig } = require('expo/config-plugins');

module.exports = config => withAndroidManifest(config, c => {
  const screen = AndroidConfig.Manifest.getMainActivityOrThrow(c.modResults);
  screen.$['android:showWhenLocked'] = 'true';
  screen.$['android:turnScreenOn'] = 'true';
  return c;
});
