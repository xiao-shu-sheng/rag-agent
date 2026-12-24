<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "../api/client";
import UiIcon from "../components/UiIcon.vue";

const sessions = ref([]);
const selected = ref("");
const messages = ref([]);
const question = ref("");
const webSearch = ref(false);
const busy = ref(false);

async function remove(id) {
  try {
    await ElMessageBox.confirm("删除后会话将从列表隐藏，操作记录会保留。", "删除会话");
  } catch { return; }
  try {
    await api.delete(`/chat/sessions/${id}`);
    sessions.value = sessions.value.filter(item => item.id !== id);
    if (selected.value === id) {
      selected.value = "";
      messages.value = [];
      if (sessions.value.length) await selectSession(sessions.value[0].id);
    }
    ElMessage.success("会话已删除");
  } catch { ElMessage.error("删除会话失败"); }
}

async function rename(id) {
  const current = sessions.value.find(item => item.id === id);
  let title;
  try {
    const result = await ElMessageBox.prompt("输入会话标题", "修改标题", {
      inputValue: current?.title || "", inputValidator: value =>
        !!value?.trim() && value.trim().length <= 200 || "请输入 1 至 200 个字符",
    });
    title = result.value.trim();
  } catch { return; }
  try {
    const { data } = await api.patch(`/chat/sessions/${id}`, { title });
    if (current) current.title = data.title;
    ElMessage.success("标题已更新");
  } catch { ElMessage.error("修改标题失败"); }
}

async function selectSession(id) {
  try {
    const { data } = await api.get(`/chat/sessions/${id}/messages`);
    selected.value = id;
    messages.value = data;
  } catch { ElMessage.error("读取会话失败"); }
}
async function load() {
  try {
    sessions.value = (await api.get("/chat/sessions")).data;
    if (sessions.value.length) await selectSession(sessions.value[0].id);
  } catch { ElMessage.error("加载会话失败"); }
}
async function create() {
  try {
    const { data } = await api.post("/chat/sessions", { title: "新会话" });
    sessions.value.unshift(data);
    selected.value = data.id;
    messages.value = [];
  } catch { ElMessage.error("创建会话失败"); }
}
async function ask() {
  const text = question.value.trim();
  if (!text || !selected.value) return;
  busy.value = true;
  try {
    const { data } = await api.post(`/chat/sessions/${selected.value}/messages`,
      { question: text, web_search: webSearch.value }, { timeout: 120000 });
    messages.value.push({ role: "user", content: text },
      { role: "assistant", content: data.answer, sources: data.sources });
    question.value = "";
  } catch { ElMessage.error("问答失败，请检查模型和向量服务"); }
  finally { busy.value = false; }
}
onMounted(load);
</script>

<template>
  <main class="chat-layout">
    <aside class="chat-sessions">
      <el-button data-track="create" :disabled="busy" @click="create">＋ 新建会话</el-button>
      <p v-if="!sessions.length">暂无会话</p>
      <button v-for="item in sessions" :key="item.id" :disabled="busy"
              :class="{ active: selected === item.id }" @click="selectSession(item.id)">
        {{ item.title }}
      </button>
    </aside>
    <section class="chat-main">
      <header class="chat-toolbar">
        <strong>{{ sessions.find(item => item.id === selected)?.title || "知识库问答" }}</strong>
        <div v-if="selected">
          <el-button :disabled="busy" @click="rename(selected)">修改标题</el-button>
          <el-button :disabled="busy" @click="remove(selected)">删除</el-button>
        </div>
      </header>
      <div class="chat-messages">
        <div v-if="!messages.length" class="chat-welcome">
          <span class="welcome-icon"><UiIcon name="spark" :size="28" /></span>
          <h2>有什么可以帮你？</h2>
          <p>创建或选择会话，向知识库提问。</p>
        </div>
        <article v-for="(message, i) in messages" :key="i" class="message" :class="message.role">
          <strong>{{ message.role === "user" ? "你" : "RAG Agent" }}</strong>
          <p>{{ message.content }}</p>
          <small v-for="(source, n) in message.sources || []" :key="n">
            [{{ n + 1 }}]
            <a v-if="source.source === 'web' && /^https?:\/\//i.test(source.url || '')"
               :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.name }}</a>
            <template v-else>{{ source.name }}</template> · {{ source.location }}
          </small>
        </article>
      </div>
      <div class="composer">
        <el-input v-model="question" type="textarea" :rows="2" placeholder="向知识库提问" />
        <el-checkbox v-model="webSearch">联网搜索（将问题发送至 SerpApi）</el-checkbox>
        <el-button data-track="chat" type="primary" :loading="busy" :disabled="!selected || !question.trim()"
                   @click="ask">发送</el-button>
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
