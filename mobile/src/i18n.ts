import { languages, translate, validLocale } from '../../shared/i18n/index.js';
export { languages };
let locale = 'zh-CN';
const listeners = new Set<() => void>();
export function t(text: string) { return translate(text, locale); }
export function getLocale() { return locale; }
export function subscribeLocale(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}
export function changeLocale(value: string) {
  if (!validLocale(value)) return;
  locale = value;
  listeners.forEach(listener => listener());
}
