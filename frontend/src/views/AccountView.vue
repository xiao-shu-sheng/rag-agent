<script setup>
import { onMounted, onUnmounted, ref } from "vue";
import { ElMessage } from "element-plus";
import * as echarts from "echarts/core";
import { BarChart, PieChart } from "echarts/charts";
import { GridComponent, TooltipComponent, LegendComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import api from "../api/client";
import { activityEnabled } from "../utils/activity";
import TimeRangeSelect from "../components/TimeRangeSelect.vue";
import { timeRange } from "../utils/time-range";

echarts.use([BarChart, PieChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);
const pageChart = ref(null);
const tokenChart = ref(null);
const totals = ref({ pages: [], input_tokens: 0, output_tokens: 0, models: [] });
const loading = ref(true);
const failed = ref(false);
const range = ref("today");
let disposed = false;
const labels = {
  "/account": "账户统计", "/chat": "知识库问答", "/chat/events": "会话操作记录",
  "/documents/uploads": "上传文档", "/documents/defaults": "默认文档",
  "/documents/history": "文档查阅", "/settings/profile": "个人信息", "/activity": "操作分析",
  "/settings/models": "模型设置",
};
const providerLabels = { deepseek: "DeepSeek", openai: "OpenAI", gemini: "Gemini" };
let charts = [];
let observer;
let request = 0;
async function loadStats() {
  const current = ++request;
  loading.value = true;
  failed.value = false;
  try {
    const { data } = await api.get("/activity/statistics", { params: timeRange(range.value) });
    if (disposed || current !== request) return;
    totals.value = data;
    if (!charts.length) charts = [echarts.init(pageChart.value), echarts.init(tokenChart.value)];
    const [pages, tokens] = charts;
    pages.setOption({
      tooltip: { trigger: "axis" }, grid: { containLabel: true, left: 12, right: 20 },
      xAxis: { type: "value", name: "分钟" },
      yAxis: { type: "category", data: totals.value.pages.map(p => labels[p.page] || p.page) },
      series: [{ type: "bar", data: totals.value.pages.map(p => +(p.duration_ms / 60000).toFixed(2)),
        itemStyle: { color: "#0071e3", borderRadius: 6 } }],
    });
    tokens.setOption({
      tooltip: { trigger: "item" }, legend: { bottom: 0 },
      series: [{ type: "pie", radius: ["42%", "70%"], data: [
        { name: "输入 Token", value: totals.value.input_tokens },
        { name: "输出 Token", value: totals.value.output_tokens },
      ], color: ["#0071e3", "#80b8f1"] }],
    });
  } catch {
    if (current === request) { failed.value = true; ElMessage.error("加载账户统计失败"); }
  } finally { if (current === request) loading.value = false; }
}
onMounted(() => {
  observer = new ResizeObserver(() => charts.forEach(chart => chart.resize()));
  observer.observe(pageChart.value);
  observer.observe(tokenChart.value);
  loadStats();
});
onUnmounted(() => { disposed = true; observer?.disconnect(); charts.forEach(chart => chart.dispose()); });
</script>

<template>
  <main class="account-container">
    <h1>账户统计</h1>
    <p>查看所选时间段的页面停留时长和模型 Token 用量。</p>
    <TimeRangeSelect v-model="range" @change="loadStats" />
    <el-alert v-if="!activityEnabled" title="页面停留统计需在操作分析中启用"
              type="info" :closable="false" />
    <el-alert v-if="failed" title="统计数据暂不可用，请稍后刷新页面" type="warning" :closable="false" />
    <div class="stat-grid">
      <el-card><h2>页面停留时长</h2>
        <p v-if="!loading && !failed && !totals.pages.length">暂无时长记录</p>
        <div ref="pageChart" class="chart"></div>
      </el-card>
      <el-card><h2>模型 Token 用量</h2><div ref="tokenChart" class="chart"></div>
        <p v-if="!loading && !failed && !totals.input_tokens && !totals.output_tokens">暂无 Token 用量记录</p>
        <p>输入 {{ totals.input_tokens }} · 输出 {{ totals.output_tokens }}</p>
      </el-card>
    </div>
    <el-card class="model-usage-card">
      <h2>分模型 Token 用量</h2>
      <p>按实际调用的提供商和模型汇总，便于比较不同模型的消耗。</p>
      <el-table v-loading="loading" :data="totals.models">
        <el-table-column label="提供商" min-width="130">
          <template #default="{ row }">{{ providerLabels[row.provider] || row.provider }}</template>
        </el-table-column>
        <el-table-column prop="model" label="模型" min-width="190" />
        <el-table-column prop="input_tokens" label="输入 Token" min-width="120" align="right" />
        <el-table-column prop="output_tokens" label="输出 Token" min-width="120" align="right" />
        <el-table-column prop="total_tokens" label="总 Token" min-width="110" align="right" />
        <template #empty>{{ failed ? "统计数据暂不可用" : "暂无 Token 用量记录" }}</template>
      </el-table>
    </el-card>
  </main>
</template>

<style scoped>
.stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
  gap: 16px; margin-top: 20px; }
.chart { height: 300px; width: 100%; }
.model-usage-card { margin-top: 16px; }
.model-usage-card > p { margin-top: 0; }
</style>
