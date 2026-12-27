export async function createBrowserFingerprint(environment = globalThis) {
  const { navigator, screen, crypto, Intl } = environment;
  if (!navigator || !screen || !crypto?.subtle || !Intl) return undefined;
  try {
    const attributes = [
      navigator.userAgent, navigator.language,
      Intl.DateTimeFormat().resolvedOptions().timeZone,
      Math.max(screen.width, screen.height), Math.min(screen.width, screen.height),
    ];
    const bytes = new TextEncoder().encode(JSON.stringify(attributes));
    const digest = await crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
  } catch {
    return undefined;
  }
}
