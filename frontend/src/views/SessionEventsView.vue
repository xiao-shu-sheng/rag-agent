<script setup>
import { t } from "../i18n.js";

import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import api from "../api/client";
import SearchBar from "../components/SearchBar.vue";
import { timeRange } from "../utils/time-range";
const events = ref([]);
const fields = [{ key: "action", label: t('操作类型'), options: [
  { value: "create", label: t('创建') }, { value: "delete", label: t('删除') },
] }];
async function load(params = {}) {
  try { events.value = (await api.get("/chat/session-events", { params })).data; }
  catch { ElMessage.error(t('加载操作记录失败')); }
}
onMounted(() => load(timeRange()));
</script>

<template>
  <main class="account-container">
    <h1>{{ t('会话操作记录') }}</h1>
    <SearchBar :placeholder="t('搜索会话标题')" :fields="fields" @search="load" @reset="load" />
    <el-empty v-if="!events.length" :description="t('暂无操作记录')" />
    <el-table v-else :data="events">
      <el-table-column prop="title" :label="t('会话标题')" />
      <el-table-column :label="t('操作')">
        <template #default="{ row }">{{ row.action === "create" ? t('创建') : t('删除') }}</template>
      </el-table-column>
      <el-table-column prop="created_at" :label="t('时间')" />
    </el-table>
  </main>
</template>
