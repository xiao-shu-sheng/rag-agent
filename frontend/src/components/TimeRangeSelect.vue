<script setup>
import { t } from "../i18n.js";

import { computed } from "vue";
import { rangeOptions, timeRange, datesToRange, rangeToDates } from "../utils/time-range";

const props = defineProps({ modelValue: { type: Object, default: () => timeRange() } });
const emit = defineEmits(["update:modelValue", "change"]);
const dates = computed({
  get: () => rangeToDates(props.modelValue),
  set: value => {
    if (!value) {
      emit("update:modelValue", null);
      return;
    }
    const range = datesToRange(value);
    if (range) emit("update:modelValue", range);
  },
});
const shortcuts = computed(() => rangeOptions.map(option => ({
  text: t(option.label),
  value: () => rangeToDates(timeRange(option.value)),
})));
function changed(value) {
  if (!value) {
    emit("change", null);
    return;
  }
  const range = datesToRange(value);
  if (range) emit("change", range);
}
</script>

<template>
  <el-date-picker v-model="dates" type="datetimerange" :shortcuts="shortcuts"
                  clearable :start-placeholder="t('开始日期时间')" :end-placeholder="t('结束日期时间')"
                  :range-separator="t('至')" class="time-range-picker" @change="changed" />
</template>

<style scoped>
.time-range-picker { width: min(380px, 100%); }
</style>
