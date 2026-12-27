<script setup>
import { t } from "../i18n.js";

defineProps({ src: { type: String, required: true }, alt: { type: String, default: t('图片') }, fit: { type: String, default: "contain" } });
</script>

<template>
  <el-image :src="src" :alt="alt" :fit="fit" :preview-src-list="[src]" preview-teleported />
</template>
