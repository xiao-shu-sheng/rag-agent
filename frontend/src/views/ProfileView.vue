<script setup>
import { useAuthStore } from "../stores/auth";
const auth = useAuthStore();
</script>

<template>
  <main class="account-container">
    <h1>个人信息设置</h1>
    <el-descriptions v-if="auth.user" :column="1" border>
      <el-descriptions-item label="邮箱">{{ auth.user.email || "未填写" }}</el-descriptions-item>
      <el-descriptions-item label="手机号">{{ auth.user.phone || "未填写" }}</el-descriptions-item>
    </el-descriptions>
    <el-empty v-else description="暂无个人信息" />
  </main>
</template>
