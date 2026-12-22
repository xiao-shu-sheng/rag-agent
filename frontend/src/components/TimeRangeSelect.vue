<script setup>
import { rangeOptions } from "../utils/time-range";
defineProps({ modelValue: { type: String, default: "today" } });
defineEmits(["update:modelValue", "change"]);
</script>

<template>
  <el-select :model-value="modelValue" aria-label="时间范围" class="time-select"
             @update:model-value="$emit('update:modelValue', $event)" @change="$emit('change', $event)">
    <el-option v-for="option in rangeOptions" :key="option.value"
               :label="option.label" :value="option.value" />
  </el-select>
</template>

<style scoped>
.time-select { width: 110px; }
</style>
