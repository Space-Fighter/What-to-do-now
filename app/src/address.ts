/** "daygoof.com/connect" becomes "https://daygoof.com". Null if it isn't an address, or not a safe one. */
export function cleanAddress(text: string): string | null {
  const found = /^(?:(https?):\/\/)?([a-z0-9-]+(?:\.[a-z0-9-]+)+)(:\d{1,5})?(?:[/?#].*)?$/i.exec(text.trim());
  if (!found || found[1]?.toLowerCase() === 'http') return null;
  return `https://${found[2].toLowerCase()}${found[3] ?? ''}`;
}
