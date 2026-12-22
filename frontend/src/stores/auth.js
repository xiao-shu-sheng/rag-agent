import { defineStore } from "pinia";

import { getCurrentUser, login as loginRequest, logout as logoutRequest } from "../api/auth";
import { tokenStorage } from "./tokens";

let initializeRequest = null;

export const useAuthStore = defineStore("auth", {
  state: () => ({
    user: null,
    authenticated: tokenStorage.hasSession(),
    ready: false,
    loading: false,
  }),

  getters: {
    isAuthenticated: (state) => state.authenticated,
  },

  actions: {
    async initialize() {
      if (this.ready) return;
      if (initializeRequest) return initializeRequest;
      if (!tokenStorage.hasSession()) {
        this.clearSession();
        return;
      }

      initializeRequest = (async () => {
        try {
          this.user = await getCurrentUser();
          this.authenticated = true;
        } catch {
          this.clearSession();
        } finally {
          this.ready = true;
          initializeRequest = null;
        }
      })();
      return initializeRequest;
    },

    async login(credentials) {
      this.loading = true;
      try {
        const tokens = await loginRequest(credentials);
        tokenStorage.save(tokens);
        this.authenticated = true;
        this.user = await getCurrentUser();
        this.ready = true;
      } finally {
        this.loading = false;
      }
    },

    async fetchCurrentUser() {
      this.loading = true;
      try {
        this.user = await getCurrentUser();
      } finally {
        this.loading = false;
      }
    },

    async logout() {
      const refreshToken = tokenStorage.getRefreshToken();
      try {
        if (refreshToken) await logoutRequest(refreshToken);
      } finally {
        this.clearSession();
      }
    },

    clearSession() {
      tokenStorage.clear();
      this.user = null;
      this.authenticated = false;
      this.ready = true;
    },
  },
});
