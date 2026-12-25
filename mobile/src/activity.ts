import { json } from './api';

let currentPage = '';
let enabled = false;
export function setTrackingPage(page: string, active: boolean) {
  currentPage = page;
  enabled = active;
}
export function trackButton() {
  if (enabled && currentPage) {
    json('/activity/events', 'POST', { page: currentPage, action: 'button_click' }).catch(() => {});
  }
}
