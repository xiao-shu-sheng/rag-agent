import { changeLocale, getLocale, subscribeLocale, t } from "./src/i18n";
import LanguagePicker from './src/LanguagePicker';
import React, { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { AppState, Pressable, Text, View } from 'react-native';
import PreviewImage from './src/PreviewImage';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import * as Store from 'expo-secure-store';
import { SymbolView, type SFSymbol } from 'expo-symbols';
import { usePathname, useRouter } from 'expo-router';
import AuthScreen from './src/AuthScreen';
import ChatScreen from './src/ChatScreen';
import DocumentsScreen from './src/DocumentsScreen';
import { Activity, ModelSettings, Profile, SessionEvents, Statistics } from './src/AccountScreens';
import { json, restore } from './src/api';
import { cacheResponse } from './src/files';
import { setTrackingPage } from './src/activity';
import { Button, Card, Loading, Page, colors, styles } from './src/ui';

const tabs = [
  {id:'chat',label:t("问答"),icon:'bubble.left.and.bubble.right' as SFSymbol, fallback:'◉'},
  {id:'docs',label:t("知识库"),icon:'books.vertical' as SFSymbol, fallback:'▤'},
  {id:'stats',label:t("统计"),icon:'chart.bar.xaxis' as SFSymbol, fallback:'▥'},
  {id:'settings',label:t("设置"),icon:'gearshape' as SFSymbol, fallback:'⚙'},
];
function Main() {
  useSyncExternalStore(subscribeLocale, getLocale, getLocale);
  const router = useRouter();
  const pathname = usePathname();
  const [, rawTab, rawSub] = pathname.split('/');
  const tab = tabs.some(t => t.id === rawTab) ? rawTab : 'chat';
  const sub = tab === 'settings' ? (rawSub || '') : '';
  const [signed,setSigned] = useState<boolean | null>(null);
  const [tracking,setTracking] = useState(false);
  const [user,setUser] = useState<any>(null), [avatar,setAvatar] = useState('');
  const entered = useRef(0);
  useEffect(() => {
    Store.getItemAsync('ui-locale').then(value => { if (value) changeLocale(value); }).catch(() => {});
    restore().then(setSigned).catch(() => setSigned(false));
    Store.getItemAsync('activity-enabled').then(v => setTracking(v === 'yes')).catch(() => {});
  }, []);
  useEffect(() => {
    if (!signed) return;
    let active = true;
    json('/users/me').then(async u => {
      if (!active) return;
      setUser(u);
      if (u.has_avatar) {
        const uri = await cacheResponse('/users/me/avatar','avatar.jpg');
        if (active) setAvatar(uri);
      }
    }).catch(() => {});
    return () => { active = false; };
  }, [signed, tab, sub]);
  useEffect(() => {
    if (!signed || !tracking) return;
    const paths: Record<string,string> = { chat:'/chat', docs:'/documents/uploads', stats:'/account', settings:'/settings' };
    const subs: Record<string,string> = {profile:'/settings/profile',models:'/settings/models',events:'/chat/events',activity:'/activity'};
    const page = subs[sub] || paths[tab];
    setTrackingPage(page, true);
    entered.current = Date.now();
    json('/activity/events','POST',{page,action:'page_enter'}).catch(() => {});
    const finish = () => {
      const duration_ms = Math.min(300000, Math.max(0, Date.now() - entered.current));
      json('/activity/events','POST',{page,action:'page_duration',duration_ms}).catch(() => {});
      entered.current = Date.now();
    };
    const listener = AppState.addEventListener('change', state => {
      if (state === 'background' || state === 'inactive') finish();
      if (state === 'active') entered.current = Date.now();
    });
    const timer = setInterval(finish, 300000);
    return () => {
      clearInterval(timer); listener.remove(); finish(); setTrackingPage('', false);
      json('/activity/events','POST',{page,action:'page_leave'}).catch(() => {});
    };
  }, [signed, tracking, tab, sub]);
  function navigate(id:string, section = '') { router.replace(('/' + id + (section ? '/' + section : '')) as any); }
  async function toggleTracking() {
    const next = !tracking; setTracking(next);
    await Store.setItemAsync('activity-enabled', next ? 'yes' : 'no');
  }
  if (signed === null) return <Loading />;
  if (!signed) return <SafeAreaView style={styles.page}>
    <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between',paddingHorizontal:16}}>
      <Text style={[styles.heading, {flex:1,flexShrink:1}]}>RAG Agent</Text>
      <LanguagePicker />
    </View>
    <AuthScreen onLogin={() => setSigned(true)} />
  </SafeAreaView>;
  return <SafeAreaView style={styles.page} edges={['top','left','right','bottom']}>
    <View style={{flexDirection:'row',alignItems:'center',gap:8,paddingHorizontal:20,paddingVertical:8,backgroundColor:colors.bg}}>
      {avatar ? <PreviewImage source={{uri:avatar}} style={{width:30,height:30,borderRadius:15}} />
        : <View style={{width:30,height:30,borderRadius:15,backgroundColor:'#DDE6F4',alignItems:'center',justifyContent:'center'}}>
          <Text style={{color:colors.blue,fontWeight:'600'}}>{(user?.nickname || user?.email || 'U').slice(0,1).toUpperCase()}</Text>
        </View>}
      <Pressable accessibilityRole="button" onPress={() => navigate('settings','profile')} style={{flex:1, minWidth:0}}>
        <Text numberOfLines={1} style={styles.muted}>{user?.nickname || user?.email || t("账户")}</Text>
      </Pressable>
      <LanguagePicker />
    </View>
    <View style={{flex:1}}>
      {tab === 'chat' && <ChatScreen />}
      {tab === 'docs' && <DocumentsScreen />}
      {tab === 'stats' && <Statistics />}
      {tab === 'settings' && (sub === 'profile' ? <Profile onLogout={() => {setSigned(false);navigate('chat');}} />
        : sub === 'models' ? <ModelSettings /> : sub === 'events' ? <SessionEvents />
        : sub === 'activity' ? <Activity enabled={tracking} toggle={toggleTracking} />
        : <Page title={t("设置")}><Card>
          {[['profile',t("个人信息")],['models',t("模型设置")],['events',t("会话操作记录")],['activity',t("操作分析")]].map(([id,label]) =>
            <Pressable key={id} accessibilityRole="button" onPress={() => navigate('settings',id)}
              style={{paddingVertical:12,flexDirection:'row',justifyContent:'space-between'}}>
              <Text style={styles.text}>{label}</Text><Text style={styles.muted}>›</Text>
            </Pressable>)}
        </Card><Button secondary title={tracking ? t("关闭本机页面统计") : t("启用本机页面统计")} onPress={toggleTracking} /></Page>)}
      {tab === 'settings' && !!sub && <View style={{paddingHorizontal:16,paddingVertical:8}}>
        <Button secondary title={t("‹ 返回设置")} onPress={() => navigate('settings')} />
      </View>}
    </View>
    <View style={{flexDirection:'row',backgroundColor:'#FFFFFF',borderTopWidth:1,borderColor:colors.line,paddingVertical:8}}>
      {tabs.map(item => <Pressable key={item.id} accessibilityRole="tab" accessibilityState={{selected:tab === item.id}}
        onPress={() => navigate(item.id)} style={{flex:1,alignItems:'center',gap:2,paddingVertical:4}}>
        <SymbolView name={item.icon} size={23} tintColor={tab === item.id ? colors.blue : colors.secondary}
          fallback={<Text style={{fontSize:22,color:colors.secondary}}>{item.fallback}</Text>} />
          <Text style={{fontSize:12,fontWeight:'500',textAlign:'center',flexShrink:1,color:tab === item.id ? colors.blue : colors.secondary}}>{t(item.label)}</Text>
      </Pressable>)}
    </View>
  </SafeAreaView>;
}
export default function App() {
  return <SafeAreaProvider><StatusBar style="dark" /><Main /></SafeAreaProvider>;
}
