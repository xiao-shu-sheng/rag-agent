<script setup>
import { t } from "../i18n.js";

import { nextTick, onBeforeUnmount, ref } from "vue";
import { ElMessage } from "element-plus";
import api from "../api/client";

const props = defineProps({ recordingId: { type: String, required: true }, text: { type: String, default: "" } });
const url = ref("");
const player = ref(null);
const showText = ref(false);
const loading = ref(false);
let disposed = false;

async function loadAudio() {
  if (loading.value) return;
  loading.value = true;
  try {
    const { data } = await api.get(`/voice/recordings/${props.recordingId}`, { responseType: "blob" });
    if (disposed) return;
    url.value = URL.createObjectURL(data);
    await nextTick();
    player.value?.play().catch(() => {});
  } catch { ElMessage.error(t('音频加载失败')); }
  finally { loading.value = false; }
}
onBeforeUnmount(() => {
  disposed = true;
  if (url.value) URL.revokeObjectURL(url.value);
});
</script>

<template>
  <div class="voice-message">
    <audio v-if="url" ref="player" :src="url" controls preload="metadata" />
    <el-button v-else :loading="loading" @click="loadAudio">{{ t('加载并播放音频') }}</el-button>
    <el-button text @click="showText = !showText">{{ showText ? t('收起文字') : t('查看转写') }}</el-button>
    <p v-if="showText">{{ text }}</p>
  </div>
</template>

<style scoped>
.voice-message { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.voice-message audio { max-width: 100%; }
.voice-message p { flex-basis: 100%; }
</style>
