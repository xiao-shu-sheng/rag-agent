const STORAGE_KEY = "rag-agent.auth";
let memorySession = null;

function readSession() {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    return value ? JSON.parse(value) : memorySession;
  } catch {
    return memorySession;
  }
}

export const tokenStorage = {
  save(tokens) {
    const session = {
      accessToken: tokens.access_token,
      refreshToken: tokens.refresh_token,
      accessTokenExpiresAt: Date.now() + tokens.expires_in * 1000,
    };
    memorySession = session;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
    } catch {
      // The in-memory session still works when browser storage is unavailable.
    }
    return session;
  },

  getAccessToken() {
    return readSession()?.accessToken || null;
  },

  getRefreshToken() {
    return readSession()?.refreshToken || null;
  },

  hasSession() {
    const session = readSession();
    return Boolean(session?.accessToken || session?.refreshToken);
  },

  clear() {
    memorySession = null;
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // There is no persistent session to clear when storage is unavailable.
    }
  },
};
