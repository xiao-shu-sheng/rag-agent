import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import * as Picker from 'expo-document-picker';
import { request } from './api';

export async function pickFile(type = '*/*') {
  const result = await Picker.getDocumentAsync({ type, copyToCacheDirectory: true });
  return result.canceled ? null : result.assets[0];
}
export function fileForm(asset: { uri: string; name: string; mimeType?: string }, field = 'file') {
  const form = new FormData();
  form.append(field, { uri: asset.uri, name: asset.name, type: asset.mimeType || 'application/octet-stream' } as any);
  return form;
}
export async function cacheResponse(path: string, name: string, method = 'GET', body?: any) {
  const response = await request(path, method, body);
  const media = response.headers.get('content-type')?.split(';')[0] || '';
  const extension: Record<string,string> = { 'audio/webm':'webm', 'audio/mp4':'m4a', 'audio/wav':'wav',
    'audio/ogg':'ogg', 'audio/mpeg':'mp3', 'audio/flac':'flac' };
  if (!name.includes('.') && extension[media]) name += '.' + extension[media];
  const safe = name.replace(/[^a-zA-Z0-9._-]/g, '_').slice(-100) || 'file';
  const file = new File(Paths.cache, Date.now() + '-' + safe);
  file.create({ overwrite: true });
  file.write(new Uint8Array(await response.arrayBuffer()));
  return file.uri;
}
export async function shareFile(path: string, name: string, method = 'GET', body?: any) {
  const uri = await cacheResponse(path, name, method, body);
  if (await Sharing.isAvailableAsync()) await Sharing.shareAsync(uri);
  else throw new Error('当前设备不支持文件分享');
}
