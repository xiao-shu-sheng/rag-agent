<script setup>
import { t } from "../i18n.js";

import PreviewImage from "./PreviewImage.vue";
import LanguageSelect from "./LanguageSelect.vue";
import { onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { useAuthStore } from "../stores/auth";
import { getCurrentAvatar } from "../api/users";
import UiIcon from "./UiIcon.vue";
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
  catch { ElMessage.warning(t('退出请求未完成，本地会话已清除')); }
  finally { await router.replace("/login"); }
}
function trackClick(event) {
  const button = event.target.closest('button, [data-track]');
  if (!button) return;
  const action = button.dataset.track || "button_click";
  trackActivity(route.path, action);
}
const knowledgeOpen = ref(true);
const settingsOpen = ref(true);
const mobileOpen = ref(false);
watch(() => route.path, () => { mobileOpen.value = false; });
</script>

<template>
  <div class="workspace" @click.capture="trackClick">
    <header class="workspace-header">
      <div class="header-brand">
        <button class="menu-toggle" :aria-label="t('切换导航')" :aria-expanded="mobileOpen"
                @click="mobileOpen = !mobileOpen"><UiIcon name="list" /></button>
        <router-link to="/account" class="brand">
          <span class="brand-mark"><UiIcon name="spark" :size="23" /></span>
          <span>RAG Agent</span>
        </router-link>
      </div>
      <div class="header-user">
        <LanguageSelect />
        <PreviewImage v-if="avatarUrl" class="header-avatar" :src="avatarUrl" :alt="t('账户头像')" fit="cover" />
        <el-avatar v-else>{{ (auth.user?.nickname || auth.user?.email || "?").slice(0, 1) }}</el-avatar>
        <span class="user-name">{{ auth.user?.nickname || auth.user?.email }}</span>
        <el-button class="logout-button" @click="logout">{{ t('退出') }}</el-button>
      </div>
    </header>
    <aside class="workspace-sidebar" :class="{ 'mobile-open': mobileOpen }">
      <nav :aria-label="t('主导航')">
        <p class="nav-caption">{{ t('工作空间') }}</p>
        <router-link to="/account"><UiIcon name="chart" />{{ t('账户统计') }}</router-link>
        <button class="nav-group" @click="knowledgeOpen = !knowledgeOpen" :aria-expanded="knowledgeOpen">
          <UiIcon name="book" />{{ t('知识库') }} <UiIcon class="chevron" :class="{ expanded: knowledgeOpen }" name="chevron" :size="14" />
        </button>
        <div v-if="knowledgeOpen" class="nav-children">
          <router-link to="/documents/uploads"><UiIcon name="upload" :size="17" />{{ t('上传文档') }}</router-link>
          <router-link to="/documents/defaults"><UiIcon name="file" :size="17" />{{ t('默认文档') }}</router-link>
          <router-link to="/documents/history"><UiIcon name="clock" :size="17" />{{ t('文档查阅') }}</router-link>
          <router-link to="/chat" exact-active-class="router-link-active"><UiIcon name="chat" :size="17" />{{ t('知识库问答') }}</router-link>
          <router-link to="/chat/events"><UiIcon name="list" :size="17" />{{ t('会话操作记录') }}</router-link>
        </div>
        <p class="nav-caption settings-caption">{{ t('偏好') }}</p>
        <button class="nav-group" @click="settingsOpen = !settingsOpen" :aria-expanded="settingsOpen">
          <UiIcon name="settings" />{{ t('设置') }} <UiIcon class="chevron" :class="{ expanded: settingsOpen }" name="chevron" :size="14" />
        </button>
        <div v-if="settingsOpen" class="nav-children">
          <router-link to="/settings/profile"><UiIcon name="user" :size="17" />{{ t('个人信息') }}</router-link>
          <router-link to="/settings/models"><UiIcon name="spark" :size="17" />{{ t('模型设置') }}</router-link>
          <router-link to="/activity"><UiIcon name="chart" :size="17" />{{ t('操作分析') }}</router-link>
        </div>
      </nav>
    </aside>
    <section class="workspace-content"><slot /></section>
  </div>
</template>

<style scoped>
.header-avatar { width: 40px; height: 40px; border-radius: 50%; cursor: zoom-in; }
.workspace-header { position: fixed; inset: 0 0 auto; height: 68px; display: flex; align-items: center;
  justify-content: space-between; padding: 0 30px; background: rgb(255 255 255 / 88%);
  backdrop-filter: saturate(180%) blur(20px); border-bottom: 1px solid var(--line); z-index: 20; }
.header-brand, .header-user { display: flex; align-items: center; gap: 12px; min-width: 0; }
.header-user { font-size: 14px; font-weight: 550; color: var(--ink); }
.logout-button { border-radius: 20px; }
.workspace-sidebar { position: fixed; top: 68px; bottom: 0; width: 232px; overflow: auto;
  background: #f8f9fb; border-right: 1px solid var(--line); padding: 26px 14px; }
nav, .nav-children { display: flex; flex-direction: column; gap: 4px; }
.nav-caption { margin: 0 12px 8px; color: var(--muted); font-size: 11px; font-weight: 650; letter-spacing: .08em; }
.settings-caption { margin-top: 24px; }
nav a, nav button { display: flex; align-items: center; gap: 11px; text-align: left; padding: 10px 12px;
  border: 0; border-radius: 9px; background: transparent; color: var(--secondary); cursor: pointer;
  font-size: 14px; font-weight: 520; transition: background .16s, color .16s; }
nav a:hover, nav button:hover { background: #eceef2; color: var(--ink); }
nav a.router-link-active { background: var(--brand-soft); color: var(--brand); font-weight: 650; }
.nav-children { padding-left: 15px; }
.nav-children a { font-size: 13px; padding: 9px 11px; }
.chevron { margin-left: auto; transition: transform .16s; }
.chevron.expanded { transform: rotate(90deg); }
.workspace-content { margin-left: 232px; padding: 100px clamp(22px, 3.5vw, 56px) 44px; min-height: 100vh; }
.workspace-content :deep(.account-topbar) { display: none; }
.workspace-content :deep(.account-page) { min-height: auto; background: transparent; }
.menu-toggle { display: none; }
@media (max-width: 800px) {
  .workspace-header { padding: 0 16px; }
  .menu-toggle { display: grid; place-items: center; border: 0; background: transparent; color: var(--ink); }
  .workspace-sidebar { display: none; z-index: 19; width: 232px; box-shadow: var(--shadow); }
  .workspace-sidebar.mobile-open { display: block; }
  .workspace-content { margin-left: 0; padding: 90px 18px 28px; }
  .header-user .user-name { max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}
@media (max-width: 460px) {
  .header-user .user-name { display: none; }
  .header-brand, .header-user { gap: 6px; }
  .header-brand :deep(.brand span:last-child) { display: none; }
}
</style>
