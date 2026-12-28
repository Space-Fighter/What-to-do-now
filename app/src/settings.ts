import * as SecureStore from 'expo-secure-store';

export type Settings = {
  url: string;           // where my server is
  key: string;           // my secret device key
  etag: string;          // the version of the plan that the phone has
  lastSync: string;      // when that was
  needsNewKey: boolean;  // the server refused the key
  voice: string | null;  // null means: pick the best one
  rate: number;          // speaking speed, 1 is normal
};

const empty: Settings = {
  url: '', key: '', etag: '', lastSync: '',
  needsNewKey: false, voice: null, rate: 1,
};

// Encrypted by the phone. It must be readable while the phone is locked,
// because the background sync needs the key.
const options = { keychainAccessible: SecureStore.AFTER_FIRST_UNLOCK };

let saved: Settings | null = null;

export async function loadSettings(): Promise<Settings> {
  if (!saved) {
    const text = await SecureStore.getItemAsync('settings', options);
    saved = { ...empty, ...(text ? JSON.parse(text) : {}) };
  }
  return saved!;
}

export async function saveSettings(change: Partial<Settings>) {
  saved = { ...(await loadSettings()), ...change };
  await SecureStore.setItemAsync('settings', JSON.stringify(saved), options);
}
