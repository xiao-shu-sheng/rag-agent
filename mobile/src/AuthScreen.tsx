import { t } from "./i18n";
import React, { useState } from 'react';
import { Alert, Text } from 'react-native';
import { json, setSession } from './api';
import { Button, Card, Field, Page, Segments, errorText, styles } from './ui';

export default function AuthScreen({ onLogin }: { onLogin: () => void }) {
  const [mode, setMode] = useState('login');
  const [method, setMethod] = useState('email');
  const [values, setValues] = useState<Record<string,string>>({});
  const [busy, setBusy] = useState(false);
  const set = (k: string, v: string) => setValues(old => ({ ...old, [k]: v }));
  const field = (k: string, label: string, secret = false) =>
    <Field key={k} label={label} value={values[k] || ''} onChange={v => set(k,v)} secret={secret} />;
  const account = () => mode === 'register' ? { email: values.email, phone: values.phone }
    : { [method]: values[method] };
  async function run(action: () => Promise<void>) {
    setBusy(true);
    try { await action(); } catch (e) { Alert.alert(t("提示"), errorText(e)); } finally { setBusy(false); }
  }
  const sendCode = () => run(async () => {
    const result = await json('/auth/verification-codes', 'POST', {
      purpose: mode === 'reset' ? 'reset_password' : mode, ...account(),
    }, true);
    Alert.alert(t("验证码"), result.message);
  });
  const submit = () => run(async () => {
    if (mode === 'register') {
      await json('/users', 'POST', { ...account(), password: values.password, code: values.code }, true);
      Alert.alert(t("注册成功")); setMode('login');
    } else if (mode === 'reset') {
      await json('/auth/password-resets', 'POST', { ...account(), new_password: values.password, code: values.code }, true);
      Alert.alert(t("密码已重置")); setMode('login');
    } else {
      const tokens = await json('/auth/sessions', 'POST', { ...account(), password: values.password, code: values.code }, true);
      await setSession(tokens); onLogin();
    }
  });
  return <Page title="RAG Agent">
    <Text style={styles.muted}>{t("你的知识库助手")}</Text>
    <Segments value={mode} onChange={setMode} options={[{ id:'login',label:t("登录") },{ id:'register',label:t("注册") },{ id:'reset',label:t("重置密码") }]} />
    <Card>
      {mode !== 'register' && <Segments value={method} onChange={setMethod} options={[{ id:'email',label:t("邮箱") },{ id:'phone',label:t("手机号") }]} />}
      {(mode === 'register' || method === 'email') && field('email',t("邮箱"))}
      {(mode === 'register' || method === 'phone') && field('phone',t("手机号"))}
      {field('password', mode === 'reset' ? t("新密码") : t("密码"), true)}
      {field('code',t("邮件验证码"))}
      <Button title={t("发送验证码")} secondary disabled={busy} onPress={sendCode} />
      <Button title={mode === 'register' ? t("注册") : mode === 'reset' ? t("重置密码") : t("登录")} disabled={busy} onPress={submit} />
    </Card>
  </Page>;
}
