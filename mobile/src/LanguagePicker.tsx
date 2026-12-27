import React, { useState } from 'react';
import { Modal, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { SymbolView } from 'expo-symbols';
import * as Store from 'expo-secure-store';
import { changeLocale, getLocale, languages, t } from './i18n';

export function LanguageButton({ onPress }: { onPress: () => void }) {
  return <Pressable accessibilityRole="button" accessibilityLabel={t('语言')}
    accessibilityHint={languages.find(item => item.id === getLocale())?.label}
    onPress={onPress} style={styles.trigger}>
    <SymbolView name="globe" size={22} tintColor="#007AFF"
      fallback={<Text style={styles.globe}>◎</Text>} />
  </Pressable>;
}

// Also used inside full-screen previews to avoid stacking native modals.
export function LanguagePanel({ onClose }: { onClose: () => void }) {
  function select(id: string) {
    onClose();
    changeLocale(id);
    Store.setItemAsync('ui-locale', id).catch(() => {});
  }
  return <SafeAreaView style={styles.panel} edges={['top','bottom','left','right']}>
    <View style={styles.toolbar}>
      <Pressable accessibilityRole="button" onPress={onClose} style={styles.cancel}>
        <Text style={styles.action}>{t('取消')}</Text>
      </Pressable>
      <Text accessibilityRole="header" style={styles.title}>{t('语言')}</Text>
      <View style={styles.spacer} />
    </View>
    <ScrollView contentContainerStyle={styles.content}>
      <View style={styles.group}>
        {languages.map((language, index) => {
          const selected = getLocale() === language.id;
          return <Pressable key={language.id} accessibilityRole="radio" accessibilityState={{checked:selected}}
            onPress={() => select(language.id)} style={[styles.option, index > 0 && styles.divider]}>
            <Text style={styles.optionText}>{language.label}</Text>
            {selected && <Text accessibilityElementsHidden style={styles.check}>✓</Text>}
          </Pressable>;
        })}
      </View>
    </ScrollView>
  </SafeAreaView>;
}

export default function LanguagePicker() {
  const [open, setOpen] = useState(false);
  return <>
    <LanguageButton onPress={() => setOpen(true)} />
    <Modal visible={open} presentationStyle={Platform.OS === 'ios' ? 'pageSheet' : 'fullScreen'}
      animationType="slide" onRequestClose={() => setOpen(false)}>
      <SafeAreaProvider><LanguagePanel onClose={() => setOpen(false)} /></SafeAreaProvider>
    </Modal>
  </>;
}

const styles = StyleSheet.create({
  trigger: { width:44, height:44, alignItems:'center', justifyContent:'center', flexShrink:0 },
  globe: { fontSize:24, color:'#007AFF' },
  panel: { flex:1, backgroundColor:'#F2F2F7' },
  toolbar: { flexDirection:'row', alignItems:'center', paddingHorizontal:12, minHeight:52,
    borderBottomWidth:StyleSheet.hairlineWidth, borderBottomColor:'#C6C6C8' },
  cancel: { flex:1, minHeight:44, justifyContent:'center', alignItems:'flex-start' },
  action: { fontSize:17, color:'#007AFF' },
  title: { flexShrink:1, fontSize:17, fontWeight:'600', color:'#1C1C1E', textAlign:'center' },
  spacer: { flex:1 },
  content: { padding:20 },
  group: { backgroundColor:'#FFFFFF', borderRadius:12, overflow:'hidden' },
  option: { minHeight:48, paddingHorizontal:16, paddingVertical:12, flexDirection:'row',
    alignItems:'center', gap:12 },
  divider: { borderTopWidth:StyleSheet.hairlineWidth, borderTopColor:'#D1D1D6' },
  optionText: { flex:1, flexShrink:1, fontSize:17, color:'#1C1C1E' },
  check: { color:'#007AFF', fontSize:18, fontWeight:'600' },
});
