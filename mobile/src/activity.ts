import { json } from './api';
import * as Location from 'expo-location';

let currentPage = '';
let enabled = false;
let locationPromise: Promise<{ latitude: number; longitude: number } | null> | null = null;

export function setTrackingPage(page: string, active: boolean) {
  currentPage = page;
  enabled = active;
  if (!active) locationPromise = null;
}

async function currentLocation(): Promise<{ latitude: number; longitude: number } | null> {
  if (locationPromise) return locationPromise;
  locationPromise = (async () => {
    try {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') return null;
      const loc = await Location.getCurrentPositionAsync({});
      return { latitude: loc.coords.latitude, longitude: loc.coords.longitude };
    } catch {
      return null;
    }
  })();
  return locationPromise;
}

export async function trackEvent(page: string, action: string, extra: Record<string, unknown> = {}) {
  if (!enabled) return;
  const location = await currentLocation();
  json('/activity/events', 'POST', { page, action, ...(location || {}), ...extra }).catch(() => {});
}

export function trackButton() {
  if (enabled && currentPage) {
    trackEvent(currentPage, 'button_click');
  }
}
