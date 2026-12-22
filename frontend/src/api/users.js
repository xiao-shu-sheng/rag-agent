import apiClient from "./client";

export async function updateProfile(payload) {
  const { data } = await apiClient.put("/users/me", payload);
  return data;
}

export async function updatePassword(payload) {
  await apiClient.put("/users/me/password", payload);
}

export async function uploadAvatar(file) {
  const form = new FormData();
  form.append("avatar", file);
  const { data } = await apiClient.put("/users/me/avatar", form);
  return data;
}

export async function getCurrentAvatar() {
  const { data } = await apiClient.get("/users/me/avatar", {
    responseType: "blob",
  });
  return data;
}

export async function deleteAvatar() {
  await apiClient.delete("/users/me/avatar");
}
