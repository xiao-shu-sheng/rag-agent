<script setup>
defineProps({ src: { type: String, required: true }, alt: { type: String, default: "图片" }, fit: { type: String, default: "contain" } });
</script>

<template>
  <el-image :src="src" :alt="alt" :fit="fit" :preview-src-list="[src]" preview-teleported />
</template>
