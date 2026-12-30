import controls from '../frontend-controls.json';
import { cleanAddress } from './address';

/** The one server for all customers. They never see its address. Empty means: there is none yet. */
export const SERVER = cleanAddress(controls.server) ?? '';

/** Only in the app for us: my own server, and the test ring. Customers never see them. */
export const TESTING: boolean = controls.testing;

/** What to say when the key has ended. Customers don't know about keys. */
export const keyProblem = (url: string) =>
  url && url === SERVER ? 'Please sign in again, in Settings.' : 'Key not accepted. Paste a new one in Settings.';
