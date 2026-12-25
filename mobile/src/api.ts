import { fetch } from 'expo/fetch';
import * as Store from 'expo-secure-store';
import { createEventParser } from './stream-parser';

export const base = (process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000/api').replace(/\/$/, '');
let access = '';
let refresh = '';
let refreshing: Promise<void> | null = null;
export async function setSession(data: any) {
  access = data.access_token;
  refresh = data.refresh_token;
  await Store.setItemAsync('session', JSON.stringify(data));
}
export async function restore() {
  const raw = await Store.getItemAsync('session');
  if (raw) { const s = JSON.parse(raw); access = s.access_token; refresh = s.refresh_token; }
  return !!access;
}
export async function clearSession() {
  access = ''; refresh = ''; await Store.deleteItemAsync('session');
}
async function renew() {
  if (!refreshing) refreshing = (async () => {
    const r = await fetch(base + '/auth/sessions/current', {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!r.ok) { await clearSession(); throw new Error('请重新登录'); }
    await setSession(await r.json());
  })().finally(() => { refreshing = null; });
  return refreshing;
}
export async function request(path: string, method = 'GET', body?: any, guest = false, retry = true) {
  const multipart = body instanceof FormData;
  const headers: Record<string,string> = {};
  if (!guest && access) headers.Authorization = 'Bearer ' + access;
  if (body !== undefined && !multipart) headers['Content-Type'] = 'application/json';
  const r = await fetch(base + path, { method, headers,
    body: body === undefined ? undefined : multipart ? body : JSON.stringify(body) });
  if (r.status === 401 && !guest && retry && refresh) {
    await renew(); return request(path, method, body, guest, false);
  }
  if (!r.ok) {
    let detail = '请求失败 (' + r.status + ')';
    try { const j = await r.json(); if (typeof j.detail === 'string') detail = j.detail; } catch {}
    throw new Error(detail);
  }
  return r;
}
export async function json(path: string, method = 'GET', body?: any, guest = false): Promise<any> {
  const r = await request(path, method, body, guest);
  return r.status === 204 ? null : r.json();
}
export async function logout() {
  try { if (refresh) await request('/auth/sessions/current', 'DELETE', { refresh_token: refresh }); }
  finally { await clearSession(); }
}
export async function streamQuestion(id: string, body: any, onEvent: (event: string, data: any) => void) {
  const r = await request('/chat/sessions/' + id + '/messages/stream', 'POST', body);
  if (!r.body) throw new Error('当前运行环境不支持流式响应');
  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  const parse = createEventParser(onEvent);
  while (true) {
    const { value, done } = await reader.read();
    parse(decoder.decode(value, { stream: !done }));
    if (done) break;
  }
}
