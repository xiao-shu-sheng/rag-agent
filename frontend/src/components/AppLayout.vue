<script setup>
import { onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useAuthStore } from "../stores/auth";
import { getCurrentAvatar } from "../api/users";
import { activityEnabled, loadActivityPreference, trackActivity } from "../utils/activity";
const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const avatarUrl = ref("");
watch(() => [auth.user?.id, auth.user?.has_avatar], async ([id, hasAvatar]) => {
  if (avatarUrl.value) URL.revokeObjectURL(avatarUrl.value);
  avatarUrl.value = "";
  if (id && hasAvatar) {
    try {
      const blob = await getCurrentAvatar();
      if (auth.user?.id === id) avatarUrl.value = URL.createObjectURL(blob);
    } catch { /* use the initial */ }
  }
}, { immediate: true });
let page = route.path;
let started = 0;
let timer;
let active = false;
function flushDuration() {
  if (started && activityEnabled.value) {
    const elapsed = Math.min(300000, Math.round(performance.now() - started));
    if (elapsed > 0) trackActivity(page, "page_duration", elapsed);
  }
  started = active ? performance.now() : 0;
}
function enterPage() {
  if (active || document.hidden || !activityEnabled.value) return;
  active = true;
  started = performance.now();
  trackActivity(page, "page_enter");
}
function leavePage() {
  if (!active) return;
  flushDuration();
  trackActivity(page, "page_leave");
  active = false;
  started = 0;
}
function visibilityChanged() {
  if (document.hidden) leavePage();
  else enterPage();
}
onMounted(() => {
  loadActivityPreference(auth.user?.id);
  enterPage();
  timer = window.setInterval(flushDuration, 60000);
  document.addEventListener("visibilitychange", visibilityChanged);
  window.addEventListener("pagehide", leavePage);
  window.addEventListener("pageshow", enterPage);
});
watch(() => route.path, path => {
  leavePage();
  page = path;
  enterPage();
});
watch(activityEnabled, enabled => {
  if (enabled) enterPage();
  else { active = false; started = 0; }
});
onUnmounted(() => {
  leavePage();
  window.clearInterval(timer);
  document.removeEventListener("visibilitychange", visibilityChanged);
  window.removeEventListener("pagehide", leavePage);
  window.removeEventListener("pageshow", enterPage);
  if (avatarUrl.value) URL.revokeObjectURL(avatarUrl.value);
});
async function logout() {
  leavePage();
  try { await auth.logout(); }
  catch { ElMessage.warning("退出请求未完成，本地会话已清除"); }
  finally { await router.replace("/login"); }
}
function trackClick(event) {
  const button = event.target.closest("button, [data-track]");
  if (!button) return;
  const action = button.dataset.track || "button_click";
  trackActivity(route.path, action);
}
const knowledgeOpen = ref(true);
const settingsOpen = ref(true);
</script>

<template>
  <div class="workspace" @click.capture="trackClick">
    <header class="workspace-header">
      <router-link to="/account" class="brand"><span class="brand-mark">R</span> RAG Agent</router-link>
      <div class="header-user">
        <el-avatar :src="avatarUrl || undefined">{{ (auth.user?.nickname || auth.user?.email || "?").slice(0, 1) }}</el-avatar>
        <span>{{ auth.user?.nickname || auth.user?.email }}</span>
        <el-button @click="logout">退出</el-button>
      </div>
    </header>
    <aside class="workspace-sidebar">
      <nav aria-label="主导航">
        <router-link to="/account">账户统计</router-link>
        <button @click="knowledgeOpen = !knowledgeOpen" :aria-expanded="knowledgeOpen">知识库 ▾</button>
        <div v-if="knowledgeOpen" class="nav-children">
          <router-link to="/documents/uploads">上传文档</router-link>
          <router-link to="/documents/defaults">默认文档</router-link>
          <router-link to="/documents/history">文档查阅</router-link>
          <router-link to="/chat">知识库问答</router-link>
          <router-link to="/chat/events">会话操作记录</router-link>
        </div>
        <button @click="settingsOpen = !settingsOpen" :aria-expanded="settingsOpen">设置 ▾</button>
        <div v-if="settingsOpen" class="nav-children">
          <router-link to="/settings/profile">个人信息</router-link>
          <router-link to="/activity">操作分析</router-link>
        </div>
      </nav>
    </aside>
    <section class="workspace-content"><slot /></section>
  </div>
</template>

<style scoped>
.workspace-header { position: fixed; inset: 0 0 auto; height: 64px; display: flex; align-items: center;
  justify-content: space-between; padding: 0 24px; background: white; border-bottom: 1px solid var(--line); z-index: 10; }
.header-user { display: flex; align-items: center; gap: 12px; }
.workspace-sidebar { position: fixed; top: 64px; bottom: 0; width: 210px; overflow: auto;
  background: white; border-right: 1px solid var(--line); padding: 16px 12px; }
nav, .nav-children { display: flex; flex-direction: column; gap: 5px; }
nav a, nav button { display: block; text-align: left; padding: 10px 12px; border: 0;
  border-radius: 6px; background: transparent; color: var(--ink); cursor: pointer; }
nav a.router-link-active { background: var(--brand-soft); color: var(--brand); }
.nav-children { padding-left: 16px; }
.workspace-content { margin-left: 210px; padding: 84px 24px 24px; min-height: 100vh; }
.workspace-content :deep(.account-topbar) { display: none; }
.workspace-content :deep(.account-page) { min-height: auto; }
@media (max-width: 700px) {
  .workspace-sidebar { width: 140px; }
  .workspace-content { margin-left: 140px; padding: 80px 10px 16px; }
}
</style>
