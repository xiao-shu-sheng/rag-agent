<script setup>
import AppLayout from "./components/AppLayout.vue";
import LanguageSelect from "./components/LanguageSelect.vue";
import { computed } from "vue";
import { useRoute } from "vue-router";
import { locale } from "./i18n.js";
import zhCN from "element-plus/es/locale/lang/zh-cn";
import zhTW from "element-plus/es/locale/lang/zh-tw";
import en from "element-plus/es/locale/lang/en";
import ja from "element-plus/es/locale/lang/ja";
const elementLocale = computed(() => ({ "zh-CN": zhCN, "zh-TW": zhTW, en, ja })[locale.value]);
const route = useRoute();
</script>

<template>
  <el-config-provider :locale="elementLocale">
  <div v-if="!route.meta.requiresAuth" class="language-bar">
    <LanguageSelect />
  </div>
  <router-view v-slot="{ Component, route }">
    <AppLayout v-if="route.meta.requiresAuth"><component :is="Component" /></AppLayout>
    <component v-else :is="Component" />
  </router-view>
  </el-config-provider>
</template>

<style scoped>
.language-bar { position: fixed; top: 8px; right: 12px; z-index: 30; display: flex;
  align-items: center; background: #f5f7fa; border-radius: 50%; }
</style>
