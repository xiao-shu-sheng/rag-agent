import { t } from "./i18n";
import React, { useState } from 'react';
import { Image, Modal, Pressable, ScrollView, Text, View, useWindowDimensions, type ImageProps } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { LanguageButton, LanguagePanel } from './LanguagePicker';

export function ImageViewer({ source, onClose }: Pick<ImageProps, 'source'> & { onClose: () => void }) {
  const [scale, setScale] = useState(1);
  const [languageOpen, setLanguageOpen] = useState(false);
  const { width, height } = useWindowDimensions();
  if (languageOpen) return <LanguagePanel onClose={() => setLanguageOpen(false)} />;
  return <SafeAreaView style={{flex:1,backgroundColor:'#101010',justifyContent:'center'}} edges={['top','bottom','left','right']}>
    <View style={{alignItems:'flex-end',paddingHorizontal:12}}><LanguageButton onPress={() => setLanguageOpen(true)} /></View>
    <ScrollView style={{flex:1}} minimumZoomScale={1} maximumZoomScale={4} centerContent
      contentContainerStyle={{flexGrow:1,justifyContent:'center',alignItems:'center'}}>
      <ScrollView horizontal nestedScrollEnabled contentContainerStyle={{alignItems:'center'}}>
        <Image source={source} resizeMode="contain" style={{width:width * scale,height:Math.max(200, height - 120) * scale}} />
      </ScrollView>
    </ScrollView>
    <View style={{flexDirection:'row',justifyContent:'center',gap:24,padding:18}}>
      {[['−', () => setScale(s => Math.max(1, s - .5))], ['+', () => setScale(s => Math.min(4, s + .5))], [t("关闭"), onClose]].map(([label, action]) =>
        <Pressable key={label as string} accessibilityRole="button" onPress={action as () => void}>
          <Text style={{color:'white',fontSize:20}}>{label as string}</Text>
        </Pressable>)}
    </View>
  </SafeAreaView>;
}

export default function PreviewImage(props: ImageProps & { onPreview?: () => void }) {
  const { onPreview, ...imageProps } = props;
  const [open, setOpen] = useState(false);
  return <>
    <Pressable accessibilityRole="button" accessibilityLabel={t("放大图片")} onPress={() => onPreview ? onPreview() : setOpen(true)}>
      <Image {...imageProps} />
    </Pressable>
    {!onPreview && <Modal visible={open} animationType="fade" onRequestClose={() => setOpen(false)}>
      {open && <ImageViewer source={imageProps.source} onClose={() => setOpen(false)} />}
    </Modal>}
  </>;
}
