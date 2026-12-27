import React, { useState } from 'react';
import { Image, Modal, Pressable, ScrollView, Text, View, useWindowDimensions, type ImageProps } from 'react-native';

export function ImageViewer({ source, onClose }: Pick<ImageProps, 'source'> & { onClose: () => void }) {
  const [scale, setScale] = useState(1);
  const { width, height } = useWindowDimensions();
  return <View style={{flex:1,backgroundColor:'#101010',justifyContent:'center'}}>
    <ScrollView style={{flex:1}} minimumZoomScale={1} maximumZoomScale={4} centerContent
      contentContainerStyle={{flexGrow:1,justifyContent:'center',alignItems:'center'}}>
      <ScrollView horizontal nestedScrollEnabled contentContainerStyle={{alignItems:'center'}}>
        <Image source={source} resizeMode="contain" style={{width:width * scale,height:Math.max(200, height - 120) * scale}} />
      </ScrollView>
    </ScrollView>
    <View style={{flexDirection:'row',justifyContent:'center',gap:24,padding:18}}>
      {[['−', () => setScale(s => Math.max(1, s - .5))], ['+', () => setScale(s => Math.min(4, s + .5))], ['关闭', onClose]].map(([label, action]) =>
        <Pressable key={label as string} accessibilityRole="button" onPress={action as () => void}>
          <Text style={{color:'white',fontSize:20}}>{label as string}</Text>
        </Pressable>)}
    </View>
  </View>;
}

export default function PreviewImage(props: ImageProps & { onPreview?: () => void }) {
  const { onPreview, ...imageProps } = props;
  const [open, setOpen] = useState(false);
  return <>
    <Pressable accessibilityRole="button" accessibilityLabel="放大图片" onPress={() => onPreview ? onPreview() : setOpen(true)}>
      <Image {...imageProps} />
    </Pressable>
    {!onPreview && <Modal visible={open} animationType="fade" onRequestClose={() => setOpen(false)}>
      {open && <ImageViewer source={imageProps.source} onClose={() => setOpen(false)} />}
    </Modal>}
  </>;
}
