import apiClient from "./client";

export async function requestVerificationCode(payload) {
  const { data } = await apiClient.post("/auth/verification-codes", payload, {
    skipAuth: true,
    timeout: 20000,
  });
  return data;
}

export async function register(payload) {
  const { data } = await apiClient.post("/users", payload, {
    skipAuth: true,
  });
  return data;
}

export async function login(payload) {
  const { data } = await apiClient.post("/auth/sessions", payload, {
    skipAuth: true,
  });
  return data;
}

export async function resetPassword(payload) {
  await apiClient.post("/auth/password-resets", payload, {
    skipAuth: true,
  });
}

export async function getCurrentUser() {
  const { data } = await apiClient.get("/users/me");
  return data;
}

export async function logout(refreshToken) {
  await apiClient.delete("/auth/sessions/current", {
    data: { refresh_token: refreshToken },
  });
}
