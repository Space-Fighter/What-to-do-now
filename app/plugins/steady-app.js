// Android 14 and newer switch on a memory checker (GWP-ASan) in a few app starts, chosen at random.
// It follows the call stack, and crashes on the separate stacks of Hermes, the JavaScript engine.
// We saw that crash in the emulator. An alarm app can't risk it, so the checker is off here.
const { withAndroidManifest, AndroidConfig } = require('expo/config-plugins');

module.exports = config => withAndroidManifest(config, c => {
  const app = AndroidConfig.Manifest.getMainApplicationOrThrow(c.modResults);
  app.$['android:gwpAsanMode'] = 'never';
  c.modResults.manifest.$['xmlns:tools'] = 'http://schemas.android.com/tools';
  app.$['tools:targetApi'] = '30';
  return c;
});
