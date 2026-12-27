import messages from './messages.json';

export const languages = [
  { id: 'zh-CN', label: '简体中文' },
  { id: 'zh-TW', label: '繁體中文' },
  { id: 'en', label: 'English' },
  { id: 'ja', label: '日本語' },
];

const original = new Map();
for (const [source, translations] of Object.entries(messages)) {
  for (const translation of translations) {
    if (!original.has(translation)) original.set(translation, source);
  }
}

export function translate(text, locale) {
  const source = Object.prototype.hasOwnProperty.call(messages, text) ? text : (original.get(text) ?? text);
  const index = { 'zh-TW': 0, en: 1, ja: 2 }[locale];
  return index === undefined ? source : (messages[source]?.[index] ?? text);
}

export function validLocale(locale) {
  return languages.some(language => language.id === locale);
}
