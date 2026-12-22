<script setup>
import { reactive } from "vue";

const props = defineProps({
  fields: { type: Array, default: () => [] },
  placeholder: { type: String, default: "输入关键词" },
});
const emit = defineEmits(["search", "reset"]);
const form = reactive({ keyword: "" });
for (const field of props.fields) form[field.key] = field.defaultValue ?? "";

function search() {
  emit("search", { ...form, keyword: form.keyword.trim() });
}
function reset() {
  form.keyword = "";
  for (const field of props.fields) form[field.key] = field.defaultValue ?? "";
  emit("reset", { ...form });
}
</script>

<template>
  <form class="search-bar" @submit.prevent="search">
    <el-input v-model="form.keyword" :placeholder="placeholder" clearable maxlength="200" class="keyword" />
    <el-select v-for="field in fields" :key="field.key" v-model="form[field.key]"
               :placeholder="field.label" clearable class="filter">
      <el-option v-for="option in field.options" :key="option.value"
                 :label="option.label" :value="option.value" />
    </el-select>
    <div class="actions">
      <el-button native-type="button" @click="reset">重置</el-button>
      <el-button type="primary" native-type="submit">搜索</el-button>
      <slot name="actions" />
    </div>
  </form>
</template>

<style scoped>
.search-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 16px;
  background: white; border: 1px solid var(--line); border-radius: 12px; margin: 16px 0; }
.keyword { width: min(300px, 100%); }
.filter { width: 150px; }
.actions { display: flex; gap: 8px; align-items: center; }
.actions :deep(.el-button + .el-button) { margin-left: 0; }
</style>
