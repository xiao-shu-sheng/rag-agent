<script setup>
import { t } from "../i18n.js";

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, required: true },
});
</script>

<template>
  <div class="auth-layout">
    <aside class="auth-intro">
      <router-link class="brand brand-light" to="/">
        <span class="brand-mark">R</span>
        <span>RAG Agent</span>
      </router-link>
      <div class="intro-content">
        <p class="intro-eyebrow">{{ t('智能知识库助手') }}</p>
        <h1>{{ t('让每一次提问，') }}<br />{{ t('都有可靠的答案。') }}</h1>
        <p class="intro-description">
          {{ t('集中管理你的知识，在安全、独立的会话中与智能助手交流。') }}
        </p>
        <ul class="intro-features">
          <li><span>01</span> {{ t('个人知识与会话独立保存') }}</li>
          <li><span>02</span> {{ t('双令牌保护每一次访问') }}</li>
          <li><span>03</span> {{ t('简单、清晰的使用体验') }}</li>
        </ul>
      </div>
      <p class="intro-footer">{{ t('RAG Agent · 智能知识库系统') }}</p>
    </aside>

    <main class="auth-main">
      <section class="auth-card">
        <router-link class="brand brand-mobile" to="/">
          <span class="brand-mark">R</span>
          <span>RAG Agent</span>
        </router-link>
        <header class="auth-header">
          <h2>{{ title }}</h2>
          <p>{{ subtitle }}</p>
        </header>
        <slot />
      </section>
      <p class="auth-copyright">{{ t('安全连接 · 隐私保护 · 持久会话') }}</p>
    </main>
  </div>
</template>
