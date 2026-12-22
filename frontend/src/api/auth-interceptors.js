import { tokenStorage } from "../stores/tokens.js";

export function installAuthInterceptors(client, refreshTokens, onUnauthorized) {
  let refreshRequest = null;

  function clearUnauthorizedSession() {
    tokenStorage.clear();
    onUnauthorized();
  }

  client.interceptors.request.use((config) => {
    const accessToken = tokenStorage.getAccessToken();
    if (accessToken && !config.skipAuth) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    return config;
  });

  client.interceptors.response.use(
    (response) => response,
    async (error) => {
      const originalRequest = error.config;
      const isUnauthorized = error.response?.status === 401;

      if (!originalRequest || originalRequest.skipAuth || !isUnauthorized) {
        return Promise.reject(error);
      }

      if (originalRequest._retry) {
        clearUnauthorizedSession();
        return Promise.reject(error);
      }

      const refreshToken = tokenStorage.getRefreshToken();
      if (!refreshToken) {
        clearUnauthorizedSession();
        return Promise.reject(error);
      }

      originalRequest._retry = true;
      try {
        if (!refreshRequest) {
          refreshRequest = Promise.resolve(refreshTokens(refreshToken))
            .then((tokens) => {
              tokenStorage.save(tokens);
              return tokens;
            })
            .finally(() => {
              refreshRequest = null;
            });
        }
        await refreshRequest;
        return client(originalRequest);
      } catch (refreshError) {
        clearUnauthorizedSession();
        return Promise.reject(refreshError);
      }
    },
  );
}
