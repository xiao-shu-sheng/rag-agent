<script setup>
import { t } from "../i18n.js";

import { reactive } from "vue";
import TimeRangeSelect from "./TimeRangeSelect.vue";
import { timeRange } from "../utils/time-range";

const props = defineProps({
  fields: { type: Array, default: () => [] },
  placeholder: { type: String, default: t('输入关键词') },
});
const emit = defineEmits(["search", "reset"]);
const form = reactive({ keyword: "", range: timeRange() });
for (const field of props.fields) form[field.key] = field.defaultValue ?? "";

function search() {
  const { range, ...values } = form;
  emit("search", { ...values, keyword: form.keyword.trim(), ...range });
}
function reset() {
  form.keyword = "";
  form.range = timeRange();
  for (const field of props.fields) form[field.key] = field.defaultValue ?? "";
  const { range, ...values } = form;
  emit("reset", { ...values, ...range });
}
</script>

<template>
  <form class="search-bar" @submit.prevent="search">
    <el-input v-model="form.keyword" :placeholder="t(placeholder)" clearable maxlength="200" class="keyword" />
    <TimeRangeSelect v-model="form.range" />
    <el-select v-for="field in fields" :key="field.key" v-model="form[field.key]"
               :placeholder="t(field.label)" clearable class="filter">
      <el-option v-for="option in field.options" :key="option.value"
                 :label="t(option.label)" :value="option.value" />
    </el-select>
    <div class="actions">
      <el-button data-track="reset" native-type="button" @click="reset">{{ t('重置') }}</el-button>
      <el-button data-track="search" type="primary" native-type="submit">{{ t('搜索') }}</el-button>
      <slot name="actions" />
    </div>
  </form>
</template>

<style scoped>
.search-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 14px 16px;
  background: white; border: 1px solid var(--line); border-radius: 16px; margin: 20px 0; }
.keyword { width: min(300px, 100%); }
.filter { width: 150px; }
.actions { display: flex; gap: 8px; align-items: center; margin-left: auto; }
.actions :deep(.el-button + .el-button) { margin-left: 0; }
</style>
