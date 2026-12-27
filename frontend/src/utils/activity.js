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
let locationPromise = null;
function requestGeolocation() {
  if (typeof navigator === "undefined" || !("geolocation" in navigator)) return Promise.resolve(null);
  return new Promise(resolve => {
    navigator.geolocation.getCurrentPosition(
      pos => resolve({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
      () => resolve(null),
      { enableHighAccuracy: false, timeout: 5000, maximumAge: 60000 }
    );
  });
}
export async function trackActivity(page, action, durationMs) {
  if (!activityEnabled.value) return;
  fingerprint ??= createBrowserFingerprint();
  locationPromise ??= requestGeolocation();
  const [browserFingerprint, location] = await Promise.all([fingerprint, locationPromise]);
  if (!activityEnabled.value) return;
  api.post("/activity/events", { page, action, duration_ms: durationMs, browser_fingerprint: browserFingerprint, ...getBrowserInfo(), ...(location || {}) }, {
    adapter: "fetch", fetchOptions: { keepalive: true },
  }).catch(() => {});
}
