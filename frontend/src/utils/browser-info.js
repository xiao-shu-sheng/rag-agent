export function getBrowserInfo(navigator = globalThis.navigator) {
  const ua = navigator?.userAgent || "";
  const ipad = /iPad/i.test(ua) || (/Macintosh/i.test(ua) && (navigator?.maxTouchPoints || 0) > 1);
  let os = "Unknown";
  if (ipad || /iPhone|iPod/i.test(ua)) os = "iOS";
  else if (/Android/i.test(ua)) os = "Android";
  else if (/Windows/i.test(ua)) os = "Windows";
  else if (/Macintosh|Mac OS X/i.test(ua)) os = "macOS";
  else if (/Linux/i.test(ua)) os = "Linux";
  let device = "Unknown";
  if (ipad || /Tablet|Android(?!.*Mobile)/i.test(ua)) device = "tablet";
  else if (/iPhone|iPod|Mobile/i.test(ua)) device = "mobile";
  else if (os !== "Unknown") device = "desktop";
  return { os, device };
}
