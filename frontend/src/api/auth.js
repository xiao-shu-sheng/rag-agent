import apiClient from "./client";

export async function requestVerificationCode(payload) {
  const { data } = await apiClient.post("/auth/verification-codes", payload, {
    skipAuth: true,
    timeout: 20000,
  });
  return data;
}

export async function register(payload) {
  const { data } = await apiClient.post("/auth/register", payload, {
    skipAuth: true,
  });
  return data;
}

export async function login(payload) {
  const { data } = await apiClient.post("/auth/login", payload, {
    skipAuth: true,
  });
  return data;
}

export async function getCurrentUser() {
  const { data } = await apiClient.get("/auth/me");
  return data;
}

export async function logout(refreshToken) {
  await apiClient.post(
    "/auth/logout",
    { refresh_token: refreshToken },
    { skipAuth: true },
  );
}
