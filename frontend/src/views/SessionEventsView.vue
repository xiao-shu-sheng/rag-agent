<script setup>
import { onMounted, ref } from "vue";
import { ElMessage } from "element-plus";
import api from "../api/client";
import SearchBar from "../components/SearchBar.vue";
import { timeRange } from "../utils/time-range";
const events = ref([]);
const fields = [{ key: "action", label: "操作类型", options: [
  { value: "create", label: "创建" }, { value: "delete", label: "删除" },
] }];
async function load(params = {}) {
  try { events.value = (await api.get("/chat/events", { params: { ...timeRange(), ...params } })).data; }
  catch { ElMessage.error("加载操作记录失败"); }
}
onMounted(() => load());
</script>

<template>
  <main class="account-container">
    <h1>会话操作记录</h1>
    <SearchBar placeholder="搜索会话标题" :fields="fields" @search="load" @reset="load" />
    <el-empty v-if="!events.length" description="暂无操作记录" />
    <el-table v-else :data="events">
      <el-table-column prop="title" label="会话标题" />
      <el-table-column label="操作">
        <template #default="{ row }">{{ row.action === "create" ? "创建" : "删除" }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="时间" />
    </el-table>
  </main>
</template>
