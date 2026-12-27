<script setup>
import { t } from "../i18n.js";

import { nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "../api/client";
import UiIcon from "../components/UiIcon.vue";
import VoiceMessage from "../components/VoiceMessage.vue";
import { readEventStream } from "../utils/event-stream";

const sessions = ref([]);
const selected = ref("");
const messages = ref([]);
const question = ref("");
const webSearch = ref(false);
const busy = ref(false);
const recording = ref(false);
const transcribing = ref(false);
const audioPicker = ref(null);
let recorder;
let microphone;
let disposed = false;

async function uploadAudio(blob, name) {
  transcribing.value = true;
  const form = new FormData();
  form.append("file", blob, name);
  try {
    const { data } = await api.post("/voice/recordings", form, { timeout: 150000 });
    if (!data.text?.trim()) { ElMessage.warning(t('未识别到语音内容')); return; }
    await ask(data.text, data.id);
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || t('语音转写失败'));
  } finally { transcribing.value = false; }
}

function selectAudio(event) {
  const file = event.target.files?.[0];
  event.target.value = "";
  if (file) uploadAudio(file, file.name);
}

async function toggleRecording() {
  if (recording.value) {
    recorder.stop();
    recording.value = false;
    return;
  }
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    audioPicker.value?.click();
    return;
  }
  try {
    microphone = await navigator.mediaDevices.getUserMedia({ audio: true });
    if (disposed) { microphone.getTracks().forEach(track => track.stop()); return; }
    const mime = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"]
      .find(type => MediaRecorder.isTypeSupported(type));
    recorder = mime ? new MediaRecorder(microphone, { mimeType: mime }) : new MediaRecorder(microphone);
    const chunks = [];
    const current = recorder;
    current.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    current.onstop = async () => {
      microphone?.getTracks().forEach(track => track.stop());
      recording.value = false;
      if (disposed || !chunks.length) return;
      const type = current.mimeType.split(';')[0];
      const extension = type.includes("mp4") ? "mp4" : type.includes("ogg") ? "ogg" : "webm";
      await uploadAudio(new Blob(chunks, { type }), `recording.${extension}`);
    };
    current.start();
    recording.value = true;
  } catch {
    microphone?.getTracks().forEach(track => track.stop());
    ElMessage.error(t('无法访问麦克风'));
  }
}

onBeforeUnmount(() => {
  disposed = true;
  if (recorder?.state === "recording") recorder.stop();
  microphone?.getTracks().forEach(track => track.stop());
});
const messageList = ref(null);
async function scrollToEnd() {
  await nextTick();
  if (messageList.value) messageList.value.scrollTop = messageList.value.scrollHeight;
}

async function remove(id) {
  try {
    await ElMessageBox.confirm(t('删除后会话将从列表隐藏，操作记录会保留。'), t('删除会话'));
  } catch { return; }
  try {
    await api.delete(`/chat/sessions/${id}`);
    sessions.value = sessions.value.filter(item => item.id !== id);
    if (selected.value === id) {
      selected.value = "";
      messages.value = [];
      if (sessions.value.length) await selectSession(sessions.value[0].id);
    }
    ElMessage.success(t('会话已删除'));
  } catch { ElMessage.error(t('删除会话失败')); }
}

async function rename(id) {
  const current = sessions.value.find(item => item.id === id);
  let title;
  try {
    const result = await ElMessageBox.prompt(t('输入会话标题'), t('修改标题'), {
      inputValue: current?.title || "", inputValidator: value =>
        !!value?.trim() && value.trim().length <= 200 || t('请输入 1 至 200 个字符'),
    });
    title = result.value.trim();
  } catch { return; }
  try {
    const { data } = await api.patch(`/chat/sessions/${id}`, { title });
    if (current) current.title = data.title;
    ElMessage.success(t('标题已更新'));
  } catch { ElMessage.error(t('修改标题失败')); }
}

async function selectSession(id) {
  try {
    const { data } = await api.get(`/chat/sessions/${id}/messages`);
    selected.value = id;
    messages.value = data;
  } catch { ElMessage.error(t('读取会话失败')); }
}
async function load() {
  try {
    sessions.value = (await api.get('/chat/sessions')).data;
    if (sessions.value.length) await selectSession(sessions.value[0].id);
  } catch { ElMessage.error(t('加载会话失败')); }
}
async function create() {
  try {
    const { data } = await api.post("/chat/sessions", { title: t('新会话') });
    sessions.value.unshift(data);
    selected.value = data.id;
    messages.value = [];
  } catch { ElMessage.error(t('创建会话失败')); }
}
async function ask(input = question.value, voiceId = null) {
  const text = input.trim();
  if (!text || !selected.value || busy.value) return;
  busy.value = true;
  const sessionId = selected.value;
  messages.value.push({ role: "user", content: text, voice_recording_id: voiceId });
  messages.value.push({ role: "assistant", content: "", sources: [], streaming: true });
  const reply = messages.value[messages.value.length - 1];
  if (!voiceId) question.value = "";
  await scrollToEnd();
  let completed = false;
  try {
    const { data } = await api.post(`/chat/sessions/${sessionId}/messages/stream`,
      { question: text, web_search: webSearch.value, voice_recording_id: voiceId },
      { adapter: "fetch", responseType: "stream", timeout: 120000 });
    await readEventStream(data, (event, payload) => {
      if (event === "sources") reply.sources = payload.sources;
      if (event === "delta") reply.content += payload.text;
      if (event === "done") {
        reply.content = payload.answer;
        reply.sources = payload.sources;
        completed = true;
      }
      if (event === "error") throw new Error(payload.message);
      scrollToEnd();
    });
    if (!completed) throw new Error(t('回答连接已中断'));
  } catch (error) {
    reply.failed = true;
    ElMessage.error(error.message || t('问答失败'));
  } finally {
    reply.streaming = false;
    busy.value = false;
    await scrollToEnd();
  }
}
onMounted(load);
</script>

<template>
  <main class="chat-layout">
    <aside class="chat-sessions">
      <el-button data-track="create" :disabled="busy || transcribing || recording" @click="create">{{ t('＋ 新建会话') }}</el-button>
      <p v-if="!sessions.length">{{ t('暂无会话') }}</p>
      <button v-for="item in sessions" :key="item.id" :disabled="busy || transcribing || recording"
              :class="{ active: selected === item.id }" @click="selectSession(item.id)">
        {{ item.title }}
      </button>
    </aside>
    <section class="chat-main">
      <header class="chat-toolbar">
        <strong>{{ sessions.find(item => item.id === selected)?.title || t('知识库问答') }}</strong>
        <div v-if="selected">
          <el-button :disabled="busy || transcribing || recording" @click="rename(selected)">{{ t('修改标题') }}</el-button>
          <el-button :disabled="busy || transcribing || recording" @click="remove(selected)">{{ t('删除') }}</el-button>
        </div>
      </header>
      <div ref="messageList" class="chat-messages" aria-live="polite">
        <div v-if="!messages.length" class="chat-welcome">
          <span class="welcome-icon"><UiIcon name="spark" :size="28" /></span>
          <h2>{{ t('有什么可以帮你？') }}</h2>
          <p>{{ t('创建或选择会话，向知识库提问。') }}</p>
        </div>
        <article v-for="(message, i) in messages" :key="i" class="message" :class="message.role">
          <strong>{{ message.role === "user" ? t('你') : "RAG Agent" }}</strong>
          <VoiceMessage v-if="message.voice_recording_id" :recording-id="message.voice_recording_id" :text="message.content" />
          <p v-else>{{ message.content }}<span v-if="message.streaming" class="stream-cursor">▍</span></p>
          <small v-if="message.failed" class="reply-error">{{ t('回答未完成，请重新提问。') }}</small>
          <small v-for="(source, n) in message.sources || []" :key="n">
            [{{ n + 1 }}]
            <a v-if="source.source === 'web' && /^https?:\/\//i.test(source.url || '')"
               :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.name }}</a>
            <template v-else>{{ source.name }}</template> · {{ source.location }}
          </small>
        </article>
      </div>
      <div class="composer">
        <el-input v-model="question" type="textarea" :rows="2" :placeholder="t('向知识库提问')" />
        <el-checkbox v-model="webSearch">{{ t('联网搜索') }}</el-checkbox>
        <el-button :loading="transcribing" :disabled="busy || transcribing || !selected"
                   @click="toggleRecording">{{ recording ? t('停止录音') : t('语音输入') }}</el-button>
        <input ref="audioPicker" type="file" accept=".webm,.mp4,.m4a,.wav,.ogg,audio/*"
               hidden @change="selectAudio" />
        <el-button :disabled="busy || recording || transcribing || !selected"
                   @click="audioPicker?.click()">{{ t('上传音频') }}</el-button>
        <el-button data-track="chat" type="primary" :loading="busy" :disabled="!selected || !question.trim() || recording || transcribing"
                   @click="ask()">{{ t('发送') }}</el-button>
      </div>
    </section>
  </main>
</template>

<style scoped>
.chat-layout { display: flex; height: calc(100dvh - 128px); min-height: 420px; gap: 18px; }
.chat-sessions { width: 188px; flex-shrink: 0; display: flex; flex-direction: column; gap: 6px; overflow: auto; }
.chat-sessions > button:not(.el-button) { border: 0; border-radius: 10px; padding: 11px 12px;
  background: transparent; color: var(--secondary); text-align: left; cursor: pointer; }
.chat-sessions > button:hover { background: #e8e8ed; }
.chat-sessions > button.active { background: var(--brand-soft); color: var(--brand); font-weight: 600; }
.chat-sessions p { color: var(--muted); font-size: 13px; padding: 0 10px; }
.chat-main { flex: 1; min-width: 0; display: flex; flex-direction: column; background: white;
  border-radius: 22px; border: 1px solid var(--line); overflow: hidden; }
.chat-toolbar { padding: 14px 20px; display: flex; justify-content: space-between; align-items: center;
  gap: 8px; border-bottom: 1px solid #ededf0; }
.chat-messages { flex: 1; overflow: auto; padding: 24px clamp(16px, 3vw, 40px); }
.chat-welcome { text-align: center; margin: 8vh 0 24px; }
.welcome-icon { display: inline-grid; place-items: center; width: 52px; height: 52px;
  background: var(--brand-soft); color: var(--brand); border-radius: 17px; }
.chat-welcome h2 { font-size: clamp(24px, 3vw, 34px); letter-spacing: -.045em; margin: 14px 0 8px; }
.chat-welcome p { color: var(--muted); font-size: 14px; }
.message, .composer { max-width: 760px; margin: 0 auto 18px; }
.message { padding: 16px 20px; border-radius: 20px; }
.message.user { background: #f1f1f5; width: fit-content; margin-right: max(0px, calc((100% - 760px) / 2)); }
.message.assistant { background: white; }
.message strong { font-size: 13px; color: var(--secondary); }
.message p { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.75; margin: 8px 0; }
.message small { display: block; color: var(--muted); }
.stream-cursor { color: var(--brand); animation: blink 1s infinite; }
.message .reply-error { color: #c43c35; }
@keyframes blink { 50% { opacity: 0; } }
.composer { width: calc(100% - 32px); padding: 12px 14px; border: 1px solid var(--line); border-radius: 22px;
  background: white; text-align: right; box-shadow: 0 4px 18px rgb(29 29 31 / 7%); }
.composer :deep(.el-textarea__inner) { box-shadow: none; resize: none; font-size: 15px; }
.composer :deep(.el-checkbox) { float: left; }
@media (max-width: 1000px) { .chat-sessions { width: 130px; } }
@media (max-width: 600px) {
  .chat-layout { flex-direction: column; gap: 8px; height: calc(100dvh - 108px); }
  .chat-sessions { width: 100%; flex-direction: row; align-items: center; }
  .chat-sessions button { white-space: nowrap; }
  .chat-toolbar { padding: 10px; }
}
</style>
