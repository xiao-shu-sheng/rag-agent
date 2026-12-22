<script setup>
import { ref } from "vue";
const knowledgeOpen = ref(true);
const settingsOpen = ref(true);
</script>

<template>
  <div class="workspace">
    <header class="workspace-header">
      <router-link to="/account" class="brand"><span class="brand-mark">R</span> RAG Agent</router-link>
    </header>
    <aside class="workspace-sidebar">
      <nav aria-label="主导航">
        <router-link to="/account">账户中心</router-link>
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
        </div>
      </nav>
    </aside>
    <section class="workspace-content"><slot /></section>
  </div>
</template>

<style scoped>
.workspace-header { position: fixed; inset: 0 0 auto; height: 64px; display: flex; align-items: center;
  padding: 0 24px; background: white; border-bottom: 1px solid var(--line); z-index: 10; }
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
