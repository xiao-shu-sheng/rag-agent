import { ref } from 'vue';
import { languages, translate, validLocale } from '../../shared/i18n/index.js';

const saved = localStorage.getItem('ui-locale');
export const locale = ref(validLocale(saved) ? saved : 'zh-CN');
export { languages };
export function t(text) { return translate(text, locale.value); }
export function setLocale(value) {
  if (!validLocale(value)) return;
  locale.value = value;
  localStorage.setItem('ui-locale', value);
  document.documentElement.lang = value;
}
document.documentElement.lang = locale.value;
