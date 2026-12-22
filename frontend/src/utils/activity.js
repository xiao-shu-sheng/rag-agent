import { ref } from "vue";
import api from "../api/client";

export const activityEnabled = ref(false);
let preferenceKey = "";
export function loadActivityPreference(userId) {
  preferenceKey = userId ? `activity-enabled:${userId}` : "";
  activityEnabled.value = !!preferenceKey && localStorage.getItem(preferenceKey) === "true";
}
export function setActivityPreference(value) {
  activityEnabled.value = value;
  if (preferenceKey) localStorage.setItem(preferenceKey, String(value));
}
export function trackActivity(page, action, durationMs) {
  if (!activityEnabled.value) return;
  api.post("/activity/events", { page, action, duration_ms: durationMs }, {
    adapter: "fetch", fetchOptions: { keepalive: true },
  }).catch(() => {});
}
