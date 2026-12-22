<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "../api/client";

const sessions = ref([]);
const selected = ref("");
const messages = ref([]);
const question = ref("");
const busy = ref(false);
const events = ref([]);
const showEvents = ref(false);

async function loadEvents() {
  try {
    events.value = (await api.get("/chat/events")).data;
  } catch { ElMessage.error("加载操作记录失败"); }
}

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
    await loadEvents();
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
    await loadEvents();
  } catch { ElMessage.error("创建会话失败"); }
}
async function ask() {
  const text = question.value.trim();
  if (!text || !selected.value) return;
  busy.value = true;
  try {
    const { data } = await api.post(`/chat/sessions/${selected.value}/ask`,
      { question: text }, { timeout: 120000 });
    messages.value.push({ role: "user", content: text },
      { role: "assistant", content: data.answer, sources: data.sources });
    question.value = "";
  } catch { ElMessage.error("问答失败，请检查模型和向量服务"); }
  finally { busy.value = false; }
}
onMounted(() => { load(); loadEvents(); });
</script>

<template>
  <main class="account-container">
    <router-link to="/account">返回账户中心</router-link>
    <h1>知识库问答</h1>
    <el-button :disabled="busy" @click="create">新建会话</el-button>
    <el-button v-for="item in sessions" :key="item.id" :disabled="busy"
               :type="selected === item.id ? 'primary' : 'default'"
               @click="selectSession(item.id)">{{ item.title }}</el-button>
    <el-button v-if="selected" :disabled="busy" type="danger" @click="remove(selected)">删除当前会话</el-button>
    <el-button v-if="selected" :disabled="busy" @click="rename(selected)">修改标题</el-button>
    <el-button @click="showEvents = !showEvents; loadEvents()">操作记录</el-button>
    <el-table v-if="showEvents" :data="events">
      <el-table-column prop="title" label="会话" />
      <el-table-column label="操作">
        <template #default="{ row }">{{ row.action === "create" ? "创建" : "删除" }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" />
    </el-table>
    <el-card v-for="(message, i) in messages" :key="i" style="margin-top: 12px">
      <strong>{{ message.role === "user" ? "你" : "助手" }}</strong>
      <p style="white-space: pre-wrap">{{ message.content }}</p>
      <small v-for="(source, n) in message.sources || []" :key="n">
        [{{ n + 1 }}] {{ source.name }} · {{ source.location }}
      </small>
    </el-card>
    <el-input v-model="question" type="textarea" :rows="3" placeholder="输入问题" />
    <el-button type="primary" :loading="busy" :disabled="!selected || !question.trim()"
               @click="ask">发送</el-button>
  </main>
</template>
