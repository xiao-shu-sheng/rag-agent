import { t } from "./i18n";
import React from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { trackButton } from './activity';

export const colors = { bg: '#F2F2F7', card: '#FFFFFF', text: '#1C1C1E', secondary: '#636366', blue: '#007AFF', line: '#E5E5EA', red: '#FF3B30' };
export const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.bg },
  content: { padding: 20, gap: 16, paddingBottom: 40 },
  title: { fontSize: 34, fontWeight: '700', letterSpacing: -1.2, color: colors.text },
  heading: { fontSize: 20, fontWeight: '600', color: colors.text },
  text: { fontSize: 16, color: colors.text },
  muted: { fontSize: 14, color: colors.secondary },
  card: { backgroundColor: colors.card, borderRadius: 16, padding: 16, gap: 12 },
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 10 },
  input: { backgroundColor: colors.card, borderWidth: 1, borderColor: colors.line, borderRadius: 12,
    color: colors.text, fontSize: 16, paddingHorizontal: 14, paddingVertical: 12, minHeight: 46 },
  button: { backgroundColor: colors.blue, paddingHorizontal: 16, paddingVertical: 12, borderRadius: 12, alignItems: 'center', maxWidth: '100%', flexShrink: 1 },
  secondary: { backgroundColor: '#E5E5EA' },
  buttonText: { fontSize: 16, fontWeight: '600', color: '#FFF', textAlign: 'center', flexShrink: 1 },
  divider: { height: StyleSheet.hairlineWidth, backgroundColor: colors.line },
});
export function Page({ title, children }: { title: string; children: React.ReactNode }) {
  return <ScrollView style={styles.page} contentContainerStyle={styles.content}
    keyboardShouldPersistTaps="handled"><Text accessibilityRole="header" style={styles.title}>{t(title)}</Text>{children}</ScrollView>;
}
export function Card({ children }: { children: React.ReactNode }) { return <View style={styles.card}>{children}</View>; }
export function Button({ title, onPress, secondary = false, disabled = false, danger = false }: {
  title: string; onPress: () => void; secondary?: boolean; disabled?: boolean; danger?: boolean;
}) {
  return <Pressable accessibilityRole="button" disabled={disabled} onPress={() => { trackButton(); onPress(); }}
    style={[styles.button, secondary && styles.secondary, disabled && { opacity: .45 }, danger && { backgroundColor: colors.red }]}>
    <Text style={[styles.buttonText, secondary && { color: colors.blue }]}>{t(title)}</Text>
  </Pressable>;
}
export function Field({ label, value, onChange, secret = false, multiline = false, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; secret?: boolean; multiline?: boolean; placeholder?: string;
}) {
  return <View style={{ gap: 6 }}><Text style={styles.muted}>{t(label)}</Text>
    <TextInput accessibilityLabel={label} style={[styles.input, multiline && { minHeight: 90, textAlignVertical: 'top' }]}
      value={value} onChangeText={onChange} secureTextEntry={secret} multiline={multiline}
      placeholder={placeholder ? t(placeholder) : undefined} placeholderTextColor="#8E8E93" autoCapitalize="none" />
  </View>;
}
export function Loading() { return <ActivityIndicator color={colors.blue} style={{ padding: 20 }} />; }
export function Empty({ text = t("暂无记录") }: { text?: string }) { return <Text style={styles.muted}>{t(text)}</Text>; }
export function Segments({ options, value, onChange }: { options: { id: string; label: string }[]; value: string; onChange: (v: string) => void }) {
  return <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>{options.map(o =>
    <Pressable key={o.id} accessibilityRole="button" accessibilityState={{ selected: o.id === value }} onPress={() => onChange(o.id)}
      style={{ paddingHorizontal: 12, paddingVertical: 8, borderRadius: 20, backgroundColor: o.id === value ? colors.blue : '#E5E5EA' }}>
      <Text style={{ color: o.id === value ? 'white' : colors.text }}>{t(o.label)}</Text>
    </Pressable>)}</View>;
}
export const ranges = [{ id: 'day', label: t("当天") }, { id: 'week', label: t("一周") }, { id: 'month', label: t("当月") }, { id: 'half', label: t("半年") }];
export function bounds(range: string) {
  const now = new Date(), start = new Date(now);
  start.setHours(0, 0, 0, 0);
  if (range === 'week') start.setDate(start.getDate() - 6);
  if (range === 'month') start.setDate(1);
  if (range === 'half') { start.setDate(1); start.setMonth(start.getMonth() - 5); }
  const end = new Date(now); end.setHours(24, 0, 0, 0);
  return { start: start.toISOString(), end: end.toISOString() };
}
export function query(values: Record<string,string>) {
  return '?' + Object.entries(values).map(([k,v]) => encodeURIComponent(k) + '=' + encodeURIComponent(v)).join('&');
}
export function errorText(error: unknown) { return error instanceof Error ? t(error.message) : t("操作失败，请重试"); }
