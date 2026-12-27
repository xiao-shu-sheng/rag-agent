import { ref } from "vue";
import api from "../api/client";
import { createBrowserFingerprint } from "./browser-fingerprint.js";
import { getBrowserInfo } from "./browser-info.js";

export const activityEnabled = ref(false);
let preferenceKey = "";
let fingerprint;
export function loadActivityPreference(userId) {
  preferenceKey = userId ? `activity-enabled:${userId}` : "";
  activityEnabled.value = !!preferenceKey && localStorage.getItem(preferenceKey) === "true";
}
export function setActivityPreference(value) {
  activityEnabled.value = value;
  if (preferenceKey) localStorage.setItem(preferenceKey, String(value));
}
export async function trackActivity(page, action, durationMs) {
  if (!activityEnabled.value) return;
  fingerprint ??= createBrowserFingerprint();
  const browserFingerprint = await fingerprint;
  if (!activityEnabled.value) return;
  api.post("/activity/events", { page, action, duration_ms: durationMs, browser_fingerprint: browserFingerprint, ...getBrowserInfo() }, {
    adapter: "fetch", fetchOptions: { keepalive: true },
  }).catch(() => {});
}
