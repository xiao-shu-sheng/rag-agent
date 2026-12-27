<script setup>
import { t } from "../i18n.js";

import { ref } from "vue";
import { ElMessage } from "element-plus";
import api from "../api/client";
import { activityEnabled, setActivityPreference } from "../utils/activity";

const end = new Date();
const start = new Date(end.getTime() - 7 * 86400000);
const period = ref([start, end]);
const busy = ref(false);

async function downloadReport() {
  if (!period.value?.[0] || !period.value?.[1]) return;
  const [from, to] = period.value;
  if (to <= from || to - from > 90 * 86400000) {
    ElMessage.warning(t('请选择不超过 90 天的有效时间范围'));
    return;
  }
  busy.value = true;
  try {
    const { data } = await api.post("/activity/reports", {
      start: from.toISOString(), end: to.toISOString(),
    }, { responseType: "blob", timeout: 120000 });
    const url = URL.createObjectURL(data);
    const link = document.createElement('a');
    link.href = url;
    link.download = "activity-report.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch {
    ElMessage.error(t('报告生成失败，请检查所选时间段和模型服务'));
  } finally { busy.value = false; }
}
</script>

<template>
  <main class="account-container">
    <h1>{{ t('操作分析') }}</h1>
    <el-card>
      <h2>{{ t('操作统计') }}</h2>
      <el-switch :model-value="activityEnabled" @update:model-value="setActivityPreference"
                 :active-text="t('启用统计')" />
      <p>{{ t('启用后记录页面访问和按钮操作，不采集输入内容。关闭后停止记录。') }}</p>
    </el-card>
    <el-card style="margin-top: 16px">
      <h2>{{ t('下载分析报告') }}</h2>
      <p>{{ t('生成报告时，所选时间段的操作次数汇总将发送给模型服务。') }}</p>
      <el-date-picker v-model="period" type="datetimerange" :start-placeholder="t('开始时间')"
                      :end-placeholder="t('结束时间')" />
      <el-button type="primary" :loading="busy" :disabled="!period" @click="downloadReport">
        {{ t('生成并下载') }}
      </el-button>
    </el-card>
  </main>
</template>
