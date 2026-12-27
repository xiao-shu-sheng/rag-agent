import { t } from "./i18n";
import React, { useEffect, useState } from 'react';
import { Alert, Linking, ScrollView, Text, TextInput, View } from 'react-native';
import { AudioModule, RecordingPresets, setAudioModeAsync, useAudioPlayer, useAudioRecorder } from 'expo-audio';
import { json, request, streamQuestion } from './api';
import { cacheResponse, fileForm, pickFile } from './files';
import { Button, Card, Empty, Segments, colors, errorText, styles } from './ui';

function Voice({ id, text }: { id: string; text: string }) {
  const [uri, setUri] = useState<string | null>(null);
  const [show, setShow] = useState(false);
  const player = useAudioPlayer(uri);
  async function play() {
    try {
      if (!uri) {
        const local = await cacheResponse('/voice/recordings/' + id, id);
        setUri(local);
        player.replace(local);
      }
      player.play();
    } catch (e) { Alert.alert(t("播放失败"), errorText(e)); }
  }
  return <View style={{ gap: 8 }}><View style={styles.row}>
    <Button secondary title={t("▶ 播放")} onPress={play} />
    <Button secondary title={show ? t("收起文字") : t("查看转写")} onPress={() => setShow(!show)} />
  </View>{show && <Text style={styles.text}>{text}</Text>}</View>;
}

export default function ChatScreen() {
  const [sessions, setSessions] = useState<any[]>([]);
  const [selected, setSelected] = useState('');
  const [messages, setMessages] = useState<any[]>([]);
  const [question, setQuestion] = useState('');
  const [web, setWeb] = useState(false);
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [sessionsOpen, setSessionsOpen] = useState(false);
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [title, setTitle] = useState('');
  const fail = (e: unknown) => Alert.alert(t("提示"), errorText(e));
  async function select(id: string) {
    try {
      const list = await json('/chat/sessions/' + id + '/messages');
      setSelected(id); setMessages(list); setSessionsOpen(false);
    } catch (e) { fail(e); }
  }
  async function load() {
    try {
      const list = await json('/chat/sessions'); setSessions(list);
      if (list.length) await select(list[0].id);
    } catch (e) { fail(e); }
  }
  useEffect(() => {
    json('/chat/sessions').then(list => {
      setSessions(list);
      if (list.length) {
        const id = list[0].id;
        json('/chat/sessions/' + id + '/messages').then(items => {
          setSelected(id); setMessages(items);
        }).catch(fail);
      }
    }).catch(fail);
  }, []);
  async function create() {
    try {
      const item = await json('/chat/sessions', 'POST', { title: t("新会话") });
      setSessions(s => [item, ...s]); setSelected(item.id); setMessages([]); setSessionsOpen(false);
    } catch (e) { fail(e); }
  }
  async function remove() {
    Alert.alert(t("删除会话"), t("删除后会话将从列表隐藏。"), [{ text:t("取消") }, { text:t("删除"), style:'destructive', onPress: async () => {
      try { await json('/chat/sessions/' + selected, 'DELETE'); setSelected(''); setMessages([]); await load(); }
      catch (e) { fail(e); }
    } }]);
  }
  async function rename() {
    if (!title.trim()) return;
    try {
      const item = await json('/chat/sessions/' + selected, 'PATCH', { title: title.trim() });
      setSessions(s => s.map(x => x.id === selected ? item : x)); setTitle('');
    } catch (e) { fail(e); }
  }
  async function ask(text = question, voiceId: string | null = null) {
    if (!text.trim() || !selected) return;
    setBusy(true); setQuestion('');
    setMessages(m => [...m, { role:'user', content:text, voice_recording_id:voiceId }, { role:'assistant', content:'', streaming:true }]);
    try {
      await streamQuestion(selected, { question:text, web_search:web, voice_recording_id:voiceId }, (event, data) => {
        if (event === 'error') throw new Error(data.message);
        setMessages(m => {
          const next = [...m]; const last = { ...next[next.length - 1] };
          if (event === 'delta') last.content += data.text;
          if (event === 'sources') last.sources = data.sources;
          if (event === 'done') { last.content = data.answer; last.streaming = false; last.sources = data.sources; }
          next[next.length - 1] = last; return next;
        });
      });
    } catch (e) { fail(e); }
    finally { setBusy(false); setMessages(m => m.map(x => ({ ...x, streaming:false }))); }
  }
  async function upload(asset: { uri:string; name:string; mimeType?:string }) {
    setBusy(true);
    try {
      const r = await request('/voice/recordings', 'POST', fileForm(asset));
      const data = await r.json();
      if (!data.text?.trim()) throw new Error(t("未识别到语音内容"));
      await ask(data.text, data.id);
    } catch (e) { fail(e); } finally { setBusy(false); }
  }
  async function record() {
    try {
      if (recording) {
        await recorder.stop(); setRecording(false);
        if (recorder.uri) await upload({ uri:recorder.uri, name:'recording.m4a', mimeType:'audio/mp4' });
      } else {
        const permission = await AudioModule.requestRecordingPermissionsAsync();
        if (!permission.granted) throw new Error(t("请允许麦克风访问"));
        await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
        await recorder.prepareToRecordAsync(); recorder.record(); setRecording(true);
      }
    } catch (e) { setRecording(false); fail(e); }
  }
  async function pickAudio() { try { const file = await pickFile('audio/*'); if (file) await upload(file); } catch (e) { fail(e); } }
  return <View style={styles.page}>
    <View style={{ padding:16, gap:10 }}>
      <Text style={styles.title}>{t("知识问答")}</Text>
      <View style={styles.row}><Button secondary title={t("会话列表")} onPress={() => setSessionsOpen(!sessionsOpen)} />
        <Button secondary title={t("新会话")} disabled={busy || recording} onPress={create} /></View>
      {sessionsOpen && <Card>{sessions.map(s => <Button key={s.id} secondary title={s.title} onPress={() => select(s.id)} />)}</Card>}
      {selected ? <Text style={styles.muted}>{sessions.find(s => s.id === selected)?.title}</Text> : <Empty text={t("请先创建会话")} />}
      {selected && sessionsOpen && <><TextInput style={styles.input} value={title} onChangeText={setTitle} placeholder={t("新标题")} />
        <Button secondary title={t("修改标题")} onPress={rename} /><Button danger title={t("删除会话")} onPress={remove} /></>}
    </View>
    <ScrollView style={{ flex:1 }} contentContainerStyle={{ padding:16, gap:12 }} keyboardShouldPersistTaps="handled">
      {messages.map((m,i) => <Card key={i}><Text style={styles.muted}>{m.role === 'user' ? t("你") : 'RAG Agent'}</Text>
        {m.voice_recording_id ? <Voice id={m.voice_recording_id} text={m.content} /> : <Text style={styles.text}>{m.content}{m.streaming ? ' ▍' : ''}</Text>}
        {(m.sources || []).map((s:any,n:number) => <Text key={n} style={styles.muted}
          onPress={s.source === 'web' && /^https?:\/\//i.test(s.url || '') ? () => Linking.openURL(s.url).catch(fail) : undefined}>
          [{n+1}] {s.name} · {s.location}</Text>)}
      </Card>)}
    </ScrollView>
    <View style={{ padding:16, gap:10, backgroundColor:colors.card }}>
      <TextInput style={styles.input} multiline value={question} onChangeText={setQuestion} placeholder={t("向知识库提问")} />
      <Segments value={web ? 'yes':'no'} onChange={v => setWeb(v === 'yes')} options={[{id:'no',label:t("知识库")},{id:'yes',label:t("联网搜索")}]} />
      <View style={styles.row}><Button secondary title={recording ? t("停止录音"):t("录音")} disabled={!selected || busy} onPress={record} />
        <Button secondary title={t("音频")} disabled={!selected || busy || recording} onPress={pickAudio} />
        <Button title={t("发送")} disabled={!selected || busy || recording || !question.trim()} onPress={() => ask()} /></View>
    </View>
  </View>;
}
