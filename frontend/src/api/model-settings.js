import apiClient from "./client";

export async function getModelSettings() {
  const { data } = await apiClient.get("/users/me/model-settings");
  return data;
}

export async function saveModelSettings(payload) {
  const { data } = await apiClient.put("/users/me/model-settings", payload);
  return data;
}

export async function resetModelSettings() {
  await apiClient.delete("/users/me/model-settings");
}

export async function clearModelCredential(provider) {
  await apiClient.delete(`/users/me/model-settings/credentials/${provider}`);
}
