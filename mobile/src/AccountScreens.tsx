import { t } from "./i18n";
import React, { useEffect, useState } from 'react';
import { Alert, Text, View } from 'react-native';
import * as Images from 'expo-image-picker';
import { json, logout } from './api';
import { fileForm, shareFile } from './files';
import { Button, Card, Empty, Field, Page, Segments, bounds, errorText, query, ranges, styles } from './ui';

const fail = (e:unknown) => Alert.alert(t("提示"), errorText(e));
export function Statistics() {
  const [range,setRange] = useState('day'), [data,setData] = useState<any>(null);
  useEffect(() => { json('/activity/statistics' + query(bounds(range))).then(setData).catch(fail); }, [range]);
  return <Page title={t("账户统计")}><Segments options={ranges} value={range} onChange={setRange} />
    <Card><Text style={styles.heading}>{t("页面停留时长")}</Text>
      {!data?.pages?.length && <Empty />}
      {data?.pages?.map((p:any) => <View key={p.page} style={{gap:5}}>
        <Text style={styles.muted}>{p.page} · {(p.duration_ms/60000).toFixed(1)} {t("分钟")}</Text>
        <View style={{height:8,borderRadius:4,backgroundColor:'#E5E5EA'}}>
          <View style={{height:8,borderRadius:4,backgroundColor:'#007AFF',width:Math.max(1,p.duration_ms / Math.max(...data.pages.map((x:any) => x.duration_ms),1) * 100) + '%'}} />
        </View></View>)}
    </Card>
    <Card><Text style={styles.heading}>{t("模型 Token 用量")}</Text>
      <Text style={styles.text}>{t("输入")} {data?.input_tokens || 0} {t("· 输出")} {data?.output_tokens || 0}</Text>
      {data?.models?.map((m:any) => <Text key={m.provider + m.model} style={styles.muted}>{m.provider} · {m.model} · {m.total_tokens}</Text>)}
    </Card></Page>;
}
export function Activity({ enabled, toggle }: { enabled:boolean; toggle:() => void }) {
  const [range,setRange] = useState('week');
  const [from,setFrom] = useState(() => bounds('week').start), [to,setTo] = useState(() => bounds('week').end);
  function changeRange(v:string) { const b = bounds(v); setRange(v); setFrom(b.start); setTo(b.end); }
  async function report() {
    try { await shareFile('/activity/reports','activity-report.txt','POST', {start:from,end:to}); } catch(e) { fail(e); }
  }
  return <Page title={t("操作分析")}><Card><Text style={styles.heading}>{t("操作统计")}</Text>
    <Button secondary title={enabled ? t("关闭本机统计") : t("启用本机统计")} onPress={toggle} />
    <Text style={styles.muted}>{t("统计仅记录页面访问和时长。")}</Text></Card>
    <Card><Text style={styles.heading}>{t("分析报告")}</Text><Segments options={ranges} value={range} onChange={changeRange} />
      <Field label={t("开始时间（ISO 8601）")} value={from} onChange={setFrom} />
      <Field label={t("结束时间（ISO 8601）")} value={to} onChange={setTo} />
      <Button title={t("生成并分享报告")} onPress={report} /></Card></Page>;
}
export function SessionEvents() {
  const [range,setRange] = useState('day'), [keyword,setKeyword] = useState(''), [filter,setFilter] = useState('');
  const [rows,setRows] = useState<any[]>([]);
  useEffect(() => { json('/chat/session-events' + query({...bounds(range),keyword:filter})).then(setRows).catch(fail); }, [range,filter]);
  return <Page title={t("会话操作记录")}><Card><Field label={t("会话标题")} value={keyword} onChange={setKeyword} />
    <Segments options={ranges} value={range} onChange={setRange} />
    <View style={styles.row}><Button title={t("搜索")} onPress={() => setFilter(keyword)} /><Button secondary title={t("重置")} onPress={() => {setKeyword('');setFilter('');setRange('day');}} /></View></Card>
    {!rows.length && <Empty />}{rows.map((r,i) => <Card key={i}><Text style={styles.heading}>{r.title}</Text>
      <Text style={styles.muted}>{r.action === 'create' ? t("创建") : t("删除")} · {r.created_at}</Text></Card>)}</Page>;
}
export function Profile({ onLogout }: { onLogout: () => void }) {
  const [form,setForm] = useState<Record<string,string>>({});
  const [password,setPassword] = useState(''), [next,setNext] = useState('');
  function load() { json('/users/me').then(setForm).catch(fail); }
  useEffect(load, []);
  const field = (key:string,label:string) => <Field label={label} value={form[key] || ''} onChange={v => setForm(f => ({...f,[key]:v}))} />;
  async function save() {
    try { await json('/users/me','PUT',{email:form.email,phone:form.phone,nickname:form.nickname || null,
      hobbies:form.hobbies || null,birth_date:form.birth_date || null,bio:form.bio || null}); Alert.alert(t("资料已保存")); }
    catch(e) { fail(e); }
  }
  async function avatar() {
    try {
      const p = await Images.launchImageLibraryAsync({ mediaTypes:['images'], quality:.8 });
      if (!p.canceled) {
        const a = p.assets[0];
        await json('/users/me/avatar','PUT',fileForm({uri:a.uri,name:a.fileName || 'avatar.jpg',mimeType:a.mimeType || 'image/jpeg'},'avatar'));
        load();
      }
    } catch(e) { fail(e); }
  }
  return <Page title={t("个人设置")}><Card><Button secondary title={t("更换头像")} onPress={avatar} />
    <Button secondary title={t("移除头像")} onPress={() => json('/users/me/avatar','DELETE').then(load).catch(fail)} />
    {field('email',t("邮箱"))}{field('phone',t("手机号"))}{field('nickname',t("昵称"))}{field('hobbies',t("兴趣爱好"))}
    {field('birth_date',t("生日（YYYY-MM-DD）"))}{field('bio',t("个人介绍"))}
    <Button title={t("保存资料")} onPress={save} /></Card>
    <Card><Text style={styles.heading}>{t("修改密码")}</Text>
      <Field label={t("当前密码")} value={password} onChange={setPassword} secret />
      <Field label={t("新密码")} value={next} onChange={setNext} secret />
      <Button title={t("更新密码")} onPress={async () => {
        try { await json('/users/me/password','PUT',{current_password:password,new_password:next});
          setPassword('');setNext('');Alert.alert(t("密码已更新")); } catch(e) { fail(e); }
      }} /></Card>
    <Button danger title={t("退出登录")} onPress={() => logout().catch(() => {}).finally(onLogout)} />
  </Page>;
}
export function ModelSettings() {
  const [data,setData] = useState<any>(null), [provider,setProvider] = useState('deepseek');
  const [model,setModel] = useState(''), [key,setKey] = useState('');
  async function load() {
    try { const d = await json('/users/me/model-settings'); setData(d);setProvider(d.provider);setModel(d.model);setKey(''); }
    catch(e) { fail(e); }
  }
  useEffect(() => {
    json('/users/me/model-settings').then(d => {
      setData(d); setProvider(d.provider); setModel(d.model); setKey('');
    }).catch(fail);
  }, []);
  const options = data?.providers || [];
  const current = options.find((p:any) => p.id === provider);
  return <Page title={t("模型设置")}><Card>
    <Segments options={options} value={provider} onChange={v => {
      setProvider(v);setModel(options.find((p:any) => p.id === v)?.models[0]?.id || '');setKey('');
    }} />
    <Segments options={current?.models || []} value={model} onChange={setModel} />
    <Text style={styles.muted}>{data?.credentials?.[provider]?.has_api_key ? t("已保存用户凭据") : t("使用可用的项目默认配置或填写凭据")}</Text>
    <Field label={t("API Key（留空保留现有配置）")} value={key} onChange={setKey} secret />
    <Button title={t("保存设置")} onPress={async () => {
      try { await json('/users/me/model-settings','PUT',{provider,model,api_key:key || null}); await load(); }
      catch(e) { fail(e); }
    }} />
    <Button secondary title={t("恢复默认")} onPress={() => json('/users/me/model-settings','DELETE').then(load).catch(fail)} />
    <Button secondary title={t("清除当前提供商凭据")} onPress={() => json('/users/me/model-settings/credentials/' + provider,'DELETE').then(load).catch(fail)} />
  </Card></Page>;
}
