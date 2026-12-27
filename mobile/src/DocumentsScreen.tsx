import { t } from "./i18n";
import React, { useEffect, useState } from 'react';
import { Alert, Modal, Text, View } from 'react-native';
import PreviewImage, { ImageViewer } from './PreviewImage';
import { LanguageButton, LanguagePanel } from './LanguagePicker';
import { SafeAreaView } from 'react-native-safe-area-context';
import { json } from './api';
import * as Sharing from 'expo-sharing';
import { cacheResponse, fileForm, pickFile, shareFile } from './files';
import { Button, Card, Empty, Field, Loading, Page, Segments, bounds, errorText, query, ranges, styles } from './ui';

const modes = [{id:'uploads',label:t("我的上传")},{id:'defaults',label:t("默认文档")},{id:'history',label:t("查阅记录")}];
function listPath(mode: string) {
  return mode === 'history' ? '/document-reads' : '/documents';
}
function sourceFilter(mode: string): Record<string, string> {
  return mode === 'history' ? {} : { source: mode === 'uploads' ? 'upload' : 'default' };
}
const labels: Record<string,string> = { pending:t("待索引"), processing:t("处理中"), ready:t("已完成"), failed:t("失败") };
export default function DocumentsScreen() {
  const [mode,setMode] = useState('uploads'), [range,setRange] = useState('day');
  const [keyword,setKeyword] = useState(''), [filter,setFilter] = useState('');
  const [status,setStatus] = useState(''), [rows,setRows] = useState<any[]>([]);
  const [loading,setLoading] = useState(false), [preview,setPreview] = useState<any>(null);
  const [zoomed, setZoomed] = useState(false);
  const [languageOpen, setLanguageOpen] = useState(false);
  const fail = (e: unknown) => Alert.alert(t("提示"), errorText(e));
  async function load() {
    setLoading(true);
    try { setRows(await json(listPath(mode) + query({ ...sourceFilter(mode), ...bounds(range), keyword:filter, ...(status && mode !== 'history' ? {status} : {}) }))); }
    catch (e) { fail(e); } finally { setLoading(false); }
  }
  useEffect(() => {
    let active = true;
    json(listPath(mode) + query({ ...sourceFilter(mode), ...bounds(range), keyword:filter, ...(status && mode !== 'history' ? {status} : {}) }))
      .then(data => { if (active) setRows(data); }).catch(e => { if (active) fail(e); });
    return () => { active = false; };
  }, [mode,range,filter,status]);
  async function upload() {
    try { const file = await pickFile(); if (file) {
      setLoading(true); await json('/documents','POST',fileForm(file)); await load();
    } } catch (e) { fail(e); } finally { setLoading(false); }
  }
  async function view(row:any) {
    const id = row.id || row.document_id;
    try {
      const ext = row.name.split('.').pop().toLowerCase();
      if (['png','jpg','jpeg','webp','pdf'].includes(ext)) {
        const uri = await cacheResponse('/documents/' + id + '/preview', row.name);
        if (ext === 'pdf') { await Sharing.shareAsync(uri); return; }
        setPreview({ name:row.name, uri });
      } else {
        const data = await json('/documents/' + id + '/preview'); setPreview({name:row.name, parts:data.parts});
      }
    } catch(e) { fail(e); }
  }
  async function remove(id:string) {
    Alert.alert(t("删除文档"),t("同时删除向量索引。"),[{text:t("取消")},{text:t("删除"),style:'destructive',onPress:async () => {
      try { await json('/documents/' + id,'DELETE'); await load(); } catch(e) { fail(e); }
    }}]);
  }
  async function retry(id:string) { try { await json('/documents/' + id + '/index','PUT'); await load(); } catch(e) { fail(e); await load(); } }
  return <Page title={t("知识库")}>
    <Segments options={modes} value={mode} onChange={v => {setMode(v); setStatus('');}} />
    {mode === 'uploads' && <Button title={t("选择并上传文档")} onPress={upload} />}
    <Card><Field label={t("文件名")} value={keyword} onChange={setKeyword} />
      <Segments options={ranges} value={range} onChange={setRange} />
      {mode !== 'history' && <Segments value={status} onChange={setStatus} options={[{id:'',label:t("全部")},...Object.entries(labels).map(([id,label]) => ({id,label}))]} />}
      <View style={styles.row}><Button title={t("搜索")} onPress={() => setFilter(keyword.trim())} />
        <Button secondary title={t("重置")} onPress={() => {setKeyword(''); setFilter(''); setStatus(''); setRange('day');}} /></View>
    </Card>
    {loading ? <Loading /> : !rows.length ? <Empty /> : rows.map((row,i) => <Card key={row.id || i}>
      <Text style={styles.heading}>{row.name}</Text>
      <Text style={styles.muted}>{row.created_at || row.read_at} {t(labels[row.index_status] || '')}</Text>
      {!row.deleted && <View style={{flexDirection:'row', flexWrap:'wrap', gap:8}}>
        <Button secondary title={t("预览")} onPress={() => view(row)} />
        <Button secondary title={t("下载")} onPress={() => shareFile('/documents/' + (row.id || row.document_id),row.name).catch(fail)} />
        {mode === 'uploads' && <Button danger title={t("删除")} onPress={() => remove(row.id)} />}
        {mode === 'uploads' && ['failed','pending'].includes(row.index_status) && <Button secondary title={t("重试")} onPress={() => retry(row.id)} />}
      </View>}
    </Card>)}
    <Modal visible={!!preview} animationType="slide" onRequestClose={() => languageOpen ? setLanguageOpen(false) : zoomed ? setZoomed(false) : setPreview(null)}>
      {languageOpen ? <LanguagePanel onClose={() => setLanguageOpen(false)} /> :
      zoomed && preview?.uri ? <ImageViewer source={{uri:preview.uri}} onClose={() => setZoomed(false)} /> :
      <SafeAreaView style={{flex:1}} edges={['top','bottom','left','right']}>
      <View style={{alignItems:'flex-end',paddingHorizontal:12}}><LanguageButton onPress={() => setLanguageOpen(true)} /></View>
      <Page title={preview?.name || t("预览")}><Button secondary title={t("关闭")} onPress={() => setPreview(null)} />
        {preview?.uri && <PreviewImage source={{uri:preview.uri}} resizeMode="contain" style={{width:'100%',height:400}} onPreview={() => setZoomed(true)} />}
        {preview?.parts?.map((p:any,i:number) => <Card key={i}><Text style={styles.heading}>{p.location}</Text><Text selectable style={styles.text}>{p.text}</Text></Card>)}
      </Page></SafeAreaView>}
    </Modal>
  </Page>;
}
