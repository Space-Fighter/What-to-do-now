// Makes the download smaller: packs the native libraries, and leaves out two that nobody uses.
const { withGradleProperties } = require('expo/config-plugins');

const SETTINGS = {
  'expo.useLegacyPackaging': 'true',
  'android.packagingOptions.excludes': '**/libsherpa-onnx-c-api.so,**/libsherpa-onnx-cxx-api.so',
};

module.exports = config => withGradleProperties(config, c => {
  c.modResults = c.modResults.filter(p => !(p.key in SETTINGS));
  for (const [key, value] of Object.entries(SETTINGS)) c.modResults.push({ type: 'property', key, value });
  return c;
});
