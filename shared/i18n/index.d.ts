export const languages: { id: string; label: string }[];
export function translate(text: string, locale: string): string;
export function validLocale(locale: unknown): boolean;
