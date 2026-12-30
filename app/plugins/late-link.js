// The browser can open the app with a link while Android starts the app again, for example after signing in.
// React Native drops a link that arrives before JavaScript runs. Kept here, it is found a moment later.
const { withMainActivity } = require('expo/config-plugins');

module.exports = config => withMainActivity(config, c => {
  const code = c.modResults.contents;
  if (code.includes('fun onNewIntent')) return c;
  const start = /class MainActivity : ReactActivity\(\) \{\n/;
  if (!start.test(code)) throw new Error('late-link: MainActivity looks different now');
  c.modResults.contents = code.replace(start, found => `${found}  override fun onNewIntent(intent: android.content.Intent) {
    setIntent(intent)
    super.onNewIntent(intent)
  }

`);
  return c;
});
