<script setup>
import { languages, locale, setLocale, t } from "../i18n.js";
</script>

<template>
  <label class="language-select" :title="t('语言')">
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
         stroke-width="1.7" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <ellipse cx="12" cy="12" rx="4" ry="9" />
      <path d="M3 12h18" />
    </svg>
    <select :aria-label="t('语言')" :value="locale" @change="setLocale($event.target.value)">
      <option v-for="language in languages" :key="language.id" :value="language.id">{{ language.label }}</option>
    </select>
  </label>
</template>

<style scoped>
.language-select { position: relative; display: inline-flex; align-items: center; justify-content: center;
  width: 44px; height: 44px; flex: 0 0 44px; color: var(--ink); border-radius: 50%; }
.language-select:hover, .language-select:focus-within { background: var(--brand-soft); }
.language-select select { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; }
</style>
