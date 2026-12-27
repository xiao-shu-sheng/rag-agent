<script setup>
import LanguageSelect from "../components/LanguageSelect.vue";
import { t } from "../i18n.js";

import PreviewImage from "../components/PreviewImage.vue";
import { onBeforeUnmount, ref, watch } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import api from "../api/client";
import SearchBar from "../components/SearchBar.vue";
import { timeRange } from "../utils/time-range";
const props = defineProps({ mode: { type: String, default: "uploads" } });

const uploads = ref([]);
const defaults = ref([]);
const history = ref([]);
const file = ref(null);
const busy = ref(false);
const previewOpen = ref(false);
const previewLoading = ref(false);
const previewName = ref("");
const previewKind = ref("");
const previewUrl = ref("");
const previewParts = ref([]);
const previewError = ref("");
let previewRequest = 0;
const filters = ref(timeRange());
const statusFields = [{ key: "status", label: t('索引状态'), options: [
  { value: "pending", label: t('待索引') }, { value: "processing", label: t('处理中') },
  { value: "ready", label: t('已完成') }, { value: "failed", label: t('失败') },
] }];

function search(values) {
  filters.value = values;
  refresh();
}
function reset(values) {
  filters.value = values;
  refresh();
}

async function refresh() {
  try {
    const path = props.mode === "history" ? "/document-reads" : "/documents";
    const params = props.mode === "history" ? filters.value :
      { ...filters.value, source: props.mode === "uploads" ? "upload" : "default" };
    const { data } = await api.get(path, { params });
    if (props.mode === "uploads") uploads.value = data;
    if (props.mode === "history") history.value = data;
    if (props.mode === "defaults") defaults.value = data;
  } catch {
    ElMessage.error(t('加载文档记录失败'));
  }
}

async function submit() {
  if (!file.value) return;
  const form = new FormData();
  form.append("file", file.value);
  busy.value = true;
  try {
    await api.post("/documents", form, { timeout: 120000 });
    ElMessage.success(t('文档已上传并索引'));
  } catch (error) {
    const detail = error.response?.data?.detail;
    ElMessage.error(typeof detail === "string" ? detail : detail?.message || t('上传或索引失败，请查看上传记录'));
  } finally {
    busy.value = false;
    await refresh();
  }
}

async function download(id, name) {
  try {
    const { data } = await api.get(`/documents/${id}`, { responseType: "blob" });
    const url = URL.createObjectURL(data);
    const link = document.createElement('a');
    link.href = url;
    link.download = name || id;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    await refresh();
  } catch {
    ElMessage.error(t('读取文档失败'));
  }
}

function clearPreview() {
  previewRequest++;
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
  previewUrl.value = "";
  previewParts.value = [];
  previewError.value = "";
  previewLoading.value = false;
}

async function preview(id, name) {
  clearPreview();
  const request = previewRequest;
  const extension = name.split('.').pop().toLowerCase();
  previewKind.value = extension === "pdf" ? "pdf"
    : ["png", "jpg", "jpeg", "webp"].includes(extension) ? "image" : "text";
  previewName.value = name;
  previewOpen.value = true;
  previewLoading.value = true;
  try {
    const { data } = await api.get(`/documents/${id}/preview`, {
      responseType: previewKind.value === "text" ? "json" : "blob", timeout: 120000,
    });
    if (request !== previewRequest) return;
    if (previewKind.value === "text") previewParts.value = data.parts || [];
    else previewUrl.value = URL.createObjectURL(data);
  } catch (error) {
    if (request === previewRequest) {
      previewError.value = error.response?.data?.detail && typeof error.response.data.detail === "string"
        ? error.response.data.detail : t('预览失败，请尝试下载文档');
    }
  } finally {
    if (request === previewRequest) previewLoading.value = false;
  }
}
onBeforeUnmount(clearPreview);
const statusLabels = { pending: t('待索引'), processing: t('处理中'), ready: t('已完成'), failed: t('失败') };
async function remove(id) {
  try {
    await ElMessageBox.confirm(t('删除此上传文档及其向量索引？'), t('删除文档'));
  } catch { return; }
  try {
    await api.delete(`/documents/${id}`, { timeout: 120000 });
    await refresh();
    ElMessage.success(t('文档已删除'));
  } catch { ElMessage.error(t('删除失败')); }
}
async function retry(id) {
  busy.value = true;
  try {
    await api.put(`/documents/${id}/index`, null, { timeout: 120000 });
    ElMessage.success(t('索引完成'));
  } catch (error) {
    const detail = error.response?.data?.detail;
    ElMessage.error(typeof detail === "string" ? detail : detail?.message || t('重试失败，请查看后端日志'));
  } finally {
    busy.value = false;
    await refresh();
  }
}
watch(() => props.mode, () => { filters.value = timeRange(); refresh(); }, { immediate: true });
</script>

<template>
  <main class="account-container">
    <h1>{{ { uploads: t('上传文档'), defaults: t('默认文档'), history: t('文档查阅记录') }[mode] }}</h1>
    <section v-if="mode === 'uploads'" class="upload-panel">
      <div><strong>{{ t('添加知识文档') }}</strong><p>{{ t('支持 Word、Excel、PDF、Markdown 和图片，最大 20 MB。') }}</p></div>
      <div class="upload-actions">
        <label class="file-picker">
          <input type="file" accept=".md,.txt,.pdf,.doc,.docx,.xls,.xlsx,.png,.jpg,.jpeg,.webp"
                 @change="file = $event.target.files[0] || null" />
          {{ file?.name || t('选择文件') }}
        </label>
        <el-button data-track="upload" type="primary" :disabled="!file" :loading="busy" @click="submit">{{ t('上传并索引') }}</el-button>
      </div>
    </section>
    <SearchBar :key="mode" :placeholder="mode === 'history' ? t('搜索文档名称') : t('搜索文件名')"
               :fields="mode === 'history' ? [] : statusFields" @search="search" @reset="reset" />
    <template v-if="mode === 'uploads'">
    <h2>{{ t('我的上传') }}</h2>
    <el-empty v-if="!uploads.length" :description="t('暂无上传记录')" />
    <el-table v-else :data="uploads">
      <el-table-column prop="name" :label="t('文件名')" />
      <el-table-column prop="created_at" :label="t('上传时间')" />
      <el-table-column :label="t('索引状态')">
        <template #default="{ row }">{{ t(statusLabels[row.index_status] || row.index_status) }}</template>
      </el-table-column>
      <el-table-column prop="chunk_count" :label="t('片段数')" />
      <el-table-column :label="t('操作')">
        <template #default="{ row }">
          <el-button data-track="preview" @click="preview(row.id, row.name)">{{ t('预览') }}</el-button>
          <el-button data-track="download" @click="download(row.id, row.name)">{{ t('下载') }}</el-button>
          <el-button data-track="delete" type="danger" @click="remove(row.id)">{{ t('删除') }}</el-button>
          <el-button v-if="row.index_status === 'failed' || row.index_status === 'pending'"
                     :disabled="busy" @click="retry(row.id)">{{ t('重试') }}</el-button>
        </template>
      </el-table-column>
    </el-table>
    </template>
    <template v-if="mode === 'defaults'">
    <el-empty v-if="!defaults.length" :description="t('暂无默认文档')" />
    <el-table v-else :data="defaults">
      <el-table-column prop="name" :label="t('文件名')" />
      <el-table-column :label="t('索引状态')">
        <template #default="{ row }">{{ t(statusLabels[row.index_status] || row.index_status) }}</template>
      </el-table-column>
      <el-table-column :label="t('操作')">
        <template #default="{ row }">
          <el-button @click="download(row.id, row.name)">{{ t('下载') }}</el-button>
        </template>
      </el-table-column>
    </el-table>
    </template>
    <template v-if="mode === 'history'">
    <el-empty v-if="!history.length" :description="t('暂无查阅记录')" />
    <el-table v-else :data="history">
      <el-table-column prop="name" :label="t('文档名称')" />
      <el-table-column prop="read_at" :label="t('查阅时间')" />
      <el-table-column :label="t('操作')">
        <template #default="{ row }">
          <el-button :disabled="row.deleted" @click="download(row.document_id, row.name)">
            {{ row.deleted ? t('已删除') : t('下载') }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    </template>
    <el-dialog v-model="previewOpen" :title="previewName" width="min(900px, 94vw)"
               @close="clearPreview" destroy-on-close>
      <div class="dialog-language"><LanguageSelect /></div>
      <div v-loading="previewLoading" class="preview-content">
        <el-empty v-if="previewError" :description="previewError" />
        <PreviewImage v-else-if="previewKind === 'image' && previewUrl" class="document-image" :src="previewUrl" :alt="previewName" />
        <iframe v-else-if="previewKind === 'pdf' && previewUrl" :src="previewUrl" :title="t('PDF 预览')" />
        <section v-else-if="previewKind === 'text'" v-for="(part, index) in previewParts" :key="index">
          <h3>{{ part.location }}</h3>
          <pre>{{ part.text }}</pre>
        </section>
      </div>
    </el-dialog>
  </main>
</template>

<style scoped>
.dialog-language { display: flex; justify-content: flex-end; }
.upload-panel { margin-top: 20px; padding: 20px 22px; background: white; border: 1px solid var(--line);
  border-radius: 18px; display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
.upload-panel strong { font-size: 17px; letter-spacing: -.02em; }
.upload-panel p { margin: 6px 0 0; color: var(--muted); font-size: 13px; }
.upload-actions { display: flex; align-items: center; gap: 10px; min-width: 0; }
.file-picker { position: relative; overflow: hidden; max-width: 190px; text-overflow: ellipsis; white-space: nowrap;
  padding: 8px 15px; border: 1px solid var(--line); border-radius: 22px; font-size: 14px; cursor: pointer; }
.file-picker input { position: absolute; inset: 0; opacity: 0; width: 100%; cursor: pointer; }
.preview-content { min-height: 180px; max-height: 70vh; overflow: auto; }
.document-image { display: block; width: 100%; height: 65vh; cursor: zoom-in; }
.preview-content img { display: block; max-width: 100%; max-height: 65vh; margin: auto; object-fit: contain; }
.preview-content iframe { width: 100%; height: 65vh; border: 0; }
.preview-content pre { white-space: pre-wrap; overflow-wrap: anywhere; font: inherit; line-height: 1.6; }
</style>
