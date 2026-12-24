<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";

import {
  clearModelCredential,
  getModelSettings,
  resetModelSettings,
  saveModelSettings,
} from "../api/model-settings";
import { getErrorMessage } from "../utils/errors";

const settings = ref(null);
const loading = ref(true);
const loadFailed = ref(false);
const saving = ref(false);
const resetting = ref(false);
const clearing = ref(false);
const form = reactive({ provider: "deepseek", model: "deepseek-chat", apiKey: "" });

const busy = computed(() => saving.value || resetting.value || clearing.value);
const providers = computed(() => settings.value?.providers || []);
const provider = computed(() => providers.value.find(item => item.id === form.provider));
const models = computed(() => provider.value?.models || []);
const credential = computed(() => settings.value?.credentials?.[form.provider] || {
  has_api_key: false,
  key_hint: null,
});
const credentialText = computed(() => {
  if (settings.value?.is_default && form.provider === "deepseek") {
    return settings.value.project_default_available
      ? "使用项目默认 DeepSeek Key"
      : "项目默认 DeepSeek Key 未配置";
  }
  if (credential.value.has_api_key) return `已保存用户 Key ${credential.value.key_hint}`;
  if (form.provider === "deepseek" && settings.value?.project_default_available) {
    return "使用项目默认 DeepSeek Key";
  }
  return "未配置 API Key";
});
const credentialType = computed(() => {
  if (settings.value?.is_default && form.provider === "deepseek") {
    return settings.value.project_default_available ? "info" : "warning";
  }
  if (credential.value.has_api_key) return "success";
  if (form.provider === "deepseek" && settings.value?.project_default_available) return "info";
  return "warning";
});
const credentialTag = computed(() => {
  if (settings.value?.is_default && form.provider === "deepseek") return "项目凭据";
  if (credential.value.has_api_key) return "用户凭据";
  if (form.provider === "deepseek" && settings.value?.project_default_available) return "项目凭据";
  return "缺少凭据";
});
const currentProvider = computed(() => {
  if (!settings.value) return "";
  return providers.value.find(item => item.id === settings.value.provider)?.label || settings.value.provider;
});
const providerRows = computed(() => providers.value.map(item => ({
  ...item,
  credential: settings.value?.credentials?.[item.id],
})));

function applySettings(data) {
  settings.value = data;
  form.provider = data.provider;
  form.model = data.model;
  form.apiKey = "";
}

async function loadSettings(notify = true) {
  loading.value = true;
  loadFailed.value = false;
  try {
    applySettings(await getModelSettings());
  } catch (error) {
    loadFailed.value = true;
    if (notify) ElMessage.error(getErrorMessage(error));
  } finally {
    loading.value = false;
  }
}

function changeProvider() {
  form.model = models.value[0]?.id || "";
  form.apiKey = "";
}

async function save() {
  if (!form.provider || !form.model) {
    ElMessage.warning("请选择提供商和模型");
    return;
  }
  if (form.provider !== "deepseek" && !credential.value.has_api_key && !form.apiKey.trim()) {
    ElMessage.warning(`请输入 ${provider.value?.label || "当前提供商"} API Key`);
    return;
  }
  saving.value = true;
  try {
    applySettings(await saveModelSettings({
      provider: form.provider,
      model: form.model,
      api_key: form.apiKey.trim() || null,
    }));
    ElMessage.success("模型设置已保存，后续问答将使用所选模型");
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    saving.value = false;
  }
}

async function clearCredential() {
  clearing.value = true;
  try {
    const selected = { provider: form.provider, model: form.model };
    await clearModelCredential(selected.provider);
    const latest = await getModelSettings();
    settings.value = latest;
    form.provider = selected.provider;
    form.model = selected.model;
    form.apiKey = "";
    ElMessage.success("API Key 已清除");
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    clearing.value = false;
  }
}

async function restoreDefault() {
  resetting.value = true;
  try {
    await resetModelSettings();
    applySettings(await getModelSettings());
    ElMessage.success("已恢复项目默认 DeepSeek，已保存的其他凭据仍会保留");
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    resetting.value = false;
  }
}

onMounted(loadSettings);
</script>

<template>
  <main class="account-container model-settings-page">
    <section class="account-heading">
      <p class="account-eyebrow">账户设置</p>
      <h1>模型设置</h1>
      <p>选择问答使用的模型，并管理保存在服务端的 API Key。</p>
    </section>

    <el-skeleton v-if="loading" :rows="8" animated />
    <el-empty v-else-if="loadFailed || !settings" description="模型设置暂不可用">
      <el-button type="primary" @click="loadSettings()">重新加载</el-button>
    </el-empty>
    <template v-else>
      <el-alert
        :title="settings.is_default ? '当前使用项目默认 DeepSeek' : `当前使用 ${currentProvider} · ${settings.model}`"
        description="没有用户模型偏好时自动回退到项目默认 DeepSeek。问答和操作分析报告都会使用这里保存的配置。"
        :type="settings.is_default ? 'info' : 'success'"
        :closable="false"
        show-icon
      />

      <el-card class="model-card" shadow="never">
        <template #header>
          <div class="model-card-header">
            <div>
              <h2>问答模型</h2>
              <p>设置仅对当前账号生效，不会影响其他用户</p>
            </div>
            <el-tag v-if="settings.is_default" type="info">项目默认</el-tag>
            <el-tag v-else type="success">用户配置</el-tag>
          </div>
        </template>

        <el-form label-position="top" :disabled="busy" @submit.prevent="save">
          <div class="form-grid">
            <el-form-item label="提供商">
              <el-select v-model="form.provider" @change="changeProvider">
                <el-option
                  v-for="item in providers"
                  :key="item.id"
                  :label="item.label"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="模型">
              <el-select v-model="form.model">
                <el-option
                  v-for="item in models"
                  :key="item.id"
                  :label="item.label"
                  :value="item.id"
                />
              </el-select>
            </el-form-item>
          </div>

          <div class="credential-heading">
            <div>
              <h3>{{ provider?.label }} API Key</h3>
              <p>{{ credentialText }}</p>
            </div>
            <el-tag :type="credentialType">{{ credentialTag }}</el-tag>
          </div>
          <el-input
            v-model="form.apiKey"
            type="password"
            show-password
            autocomplete="new-password"
            :placeholder="credential.has_api_key ? '留空保留已保存 Key，输入新值则替换' : `请输入 ${provider?.label || ''} API Key`"
          />
          <div class="credential-footer">
            <small>Key 经加密后保存，接口不会返回完整内容。DeepSeek 未填写用户 Key 时可使用项目默认凭据。</small>
            <el-button
              v-if="credential.has_api_key"
              type="danger"
              plain
              :loading="clearing"
              @click="clearCredential"
            >
              清除 Key
            </el-button>
          </div>

          <el-alert
            v-if="credentialType === 'warning'"
            class="credential-warning"
            title="当前选择缺少 API Key，保存后仍需完成配置才能调用模型"
            type="warning"
            :closable="false"
          />

          <div class="model-actions">
            <el-button type="primary" native-type="submit" :loading="saving">保存模型设置</el-button>
            <el-button :loading="resetting" :disabled="settings.is_default" @click="restoreDefault">
              恢复默认 DeepSeek
            </el-button>
          </div>
        </el-form>
      </el-card>

      <el-card class="model-card credential-card" shadow="never">
        <h2>已保存凭据</h2>
        <p>每个提供商独立保存一个 Key。恢复默认模型不会删除这些凭据。</p>
        <el-table :data="providerRows">
          <el-table-column prop="label" label="提供商" min-width="140" />
          <el-table-column label="凭据" min-width="180">
            <template #default="{ row }">
              {{ row.credential?.has_api_key ? row.credential.key_hint : "未保存用户 Key" }}
            </template>
          </el-table-column>
          <el-table-column label="状态" width="110" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.id === settings.provider" type="success">当前使用</el-tag>
              <span v-else>—</span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </template>
  </main>
</template>

<style scoped>
.model-card {
  margin-top: 20px;
}

.model-card-header,
.credential-heading,
.credential-footer,
.model-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.model-card-header p,
.credential-heading p {
  margin: 6px 0 0;
}

.credential-heading {
  margin: 4px 0 14px;
}

.credential-heading h3 {
  margin: 0;
  font-size: 15px;
}

.credential-footer {
  align-items: flex-start;
  margin-top: 12px;
}

.credential-footer small {
  max-width: 720px;
  color: var(--muted);
  line-height: 1.7;
}

.credential-footer :deep(.el-button) {
  flex-shrink: 0;
}

.credential-warning {
  margin-top: 16px;
}

.model-actions {
  justify-content: flex-start;
  margin-top: 24px;
}

.model-actions :deep(.el-button) {
  margin: 0;
}

.credential-card > p {
  margin-top: 0;
}

@media (max-width: 640px) {
  .credential-heading,
  .credential-footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .model-actions {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
