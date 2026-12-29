// Packs the native libraries inside the APK, so the download is much smaller.
const { withGradleProperties } = require('expo/config-plugins');

module.exports = config => withGradleProperties(config, c => {
  const key = 'expo.useLegacyPackaging';
  c.modResults = c.modResults.filter(p => p.key !== key);
  c.modResults.push({ type: 'property', key, value: 'true' });
  return c;
});
