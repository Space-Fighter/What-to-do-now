// Makes the download smaller: packs the native libraries, and leaves out two that nobody uses.
const { withGradleProperties } = require('expo/config-plugins');

const SETTINGS = {
  'expo.useLegacyPackaging': 'true',
  'android.packagingOptions.excludes': '**/libsherpa-onnx-c-api.so,**/libsherpa-onnx-cxx-api.so,'
    // llama.rn brings one library for each kind of processor, and falls back to the next one. These three cover all phones.
    + '**/librnllama*_hexagon_opencl.so,**/librnllama*_v8_2.so,**/librnllama*_v8_2_i8mm.so,**/libOpenCL.so',
};

module.exports = config => withGradleProperties(config, c => {
  c.modResults = c.modResults.filter(p => !(p.key in SETTINGS));
  for (const [key, value] of Object.entries(SETTINGS)) c.modResults.push({ type: 'property', key, value });
  return c;
});
