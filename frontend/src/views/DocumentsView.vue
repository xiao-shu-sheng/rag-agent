<script setup>
import { onMounted, ref } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "../api/client";

const uploads = ref([]);
const defaults = ref([]);
const history = ref([]);
const file = ref(null);
const busy = ref(false);

async function refresh() {
  try {
    const [a, b, c] = await Promise.all([
      api.get("/documents/uploads"), api.get("/documents/history"), api.get("/documents/defaults"),
    ]);
    uploads.value = a.data;
    history.value = b.data;
    defaults.value = c.data;
  } catch {
    ElMessage.error("加载文档记录失败");
  }
}

async function submit() {
  if (!file.value) return;
  const form = new FormData();
  form.append("file", file.value);
  busy.value = true;
  try {
    await api.post("/documents/upload", form, { timeout: 120000 });
    ElMessage.success("文档已上传并索引");
  } catch {
    ElMessage.error("上传或索引失败，请查看上传记录");
  } finally {
    busy.value = false;
    await refresh();
  }
}

async function download(id, name) {
  try {
    const { data } = await api.get(`/documents/${id}`, { responseType: "blob" });
    const url = URL.createObjectURL(data);
    const link = document.createElement("a");
    link.href = url;
    link.download = name || id;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    await refresh();
  } catch {
    ElMessage.error("读取文档失败");
  }
}
const statusLabels = { pending: "待索引", processing: "处理中", ready: "已完成", failed: "失败" };
async function remove(id) {
  try {
    await ElMessageBox.confirm("删除此上传文档及其向量索引？", "删除文档");
  } catch { return; }
  try {
    await api.delete(`/documents/${id}`, { timeout: 120000 });
    await refresh();
    ElMessage.success("文档已删除");
  } catch { ElMessage.error("删除失败"); }
}
async function retry(id) {
  busy.value = true;
  try {
    await api.post(`/documents/${id}/retry`, null, { timeout: 120000 });
    ElMessage.success("索引完成");
  } catch {
    ElMessage.error("重试失败");
  } finally {
    busy.value = false;
    await refresh();
  }
}
onMounted(refresh);
</script>

<template>
  <main class="account-container">
    <router-link to="/account">返回账户中心</router-link>
    <h1>文档管理</h1>
    <el-card>
      <input type="file" accept=".md,.txt,.pdf,.doc,.docx,.xls,.xlsx,.png,.jpg,.jpeg,.webp"
             @change="file = $event.target.files[0] || null" />
      <el-button type="primary" :disabled="!file" :loading="busy" @click="submit">上传并索引</el-button>
    </el-card>
    <h2>我的上传</h2>
    <el-table :data="uploads">
      <el-table-column prop="name" label="文件名" />
      <el-table-column prop="created_at" label="上传时间" />
      <el-table-column label="索引状态">
        <template #default="{ row }">{{ statusLabels[row.index_status] || row.index_status }}</template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="片段数" />
      <el-table-column label="操作">
        <template #default="{ row }">
          <el-button @click="download(row.id, row.name)">下载</el-button>
          <el-button type="danger" @click="remove(row.id)">删除</el-button>
          <el-button v-if="row.index_status === 'failed' || row.index_status === 'pending'"
                     :disabled="busy" @click="retry(row.id)">重试</el-button>
        </template>
      </el-table-column>
    </el-table>
    <h2>默认文档</h2>
    <el-table :data="defaults">
      <el-table-column prop="name" label="文件名" />
      <el-table-column label="索引状态">
        <template #default="{ row }">{{ statusLabels[row.index_status] || row.index_status }}</template>
      </el-table-column>
      <el-table-column label="操作">
        <template #default="{ row }">
          <el-button @click="download(row.id, row.name)">下载</el-button>
        </template>
      </el-table-column>
    </el-table>
    <h2>查阅记录</h2>
    <el-table :data="history">
      <el-table-column prop="document_id" label="文档 ID" />
      <el-table-column prop="read_at" label="查阅时间" />
      <el-table-column label="操作">
        <template #default="{ row }">
          <el-button @click="download(row.document_id)">下载</el-button>
        </template>
      </el-table-column>
    </el-table>
  </main>
</template>
