<script setup>
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { useAuthStore } from "../stores/auth";
import { getErrorMessage } from "../utils/errors";

const auth = useAuthStore();
const router = useRouter();

async function refreshUser() {
  try {
    await auth.fetchCurrentUser();
    ElMessage.success("账户信息已更新");
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  }
}

async function handleLogout() {
  try {
    await auth.logout();
    ElMessage.success("已安全退出");
  } catch {
    ElMessage.warning("本机登录状态已清除，但服务器注销请求未成功");
  } finally {
    auth.clearSession();
    await router.replace({ name: "login" });
  }
}
</script>

<template>
  <div class="account-page">
    <header class="account-topbar">
      <router-link class="brand" to="/account">
        <span class="brand-mark">R</span>
        <span>RAG Agent</span>
      </router-link>
      <el-button @click="handleLogout">退出登录</el-button>
    </header>

    <main class="account-container">
      <section class="account-heading">
        <p class="account-eyebrow">账户中心</p>
        <h1>你好，欢迎回来</h1>
        <p>你的账号已安全登录，可以在这里查看账户信息。</p>
      </section>

      <el-card class="account-card" shadow="never">
        <template #header>
          <div class="account-card-header">
            <div>
              <h2>基本信息</h2>
              <p>注册时绑定的联系方式</p>
            </div>
            <span class="status-badge"><i></i> 已认证</span>
          </div>
        </template>

        <el-skeleton v-if="auth.loading && !auth.user" :rows="3" animated />
        <el-descriptions v-else-if="auth.user" :column="1" border>
          <el-descriptions-item label="邮箱">{{ auth.user.email }}</el-descriptions-item>
          <el-descriptions-item label="手机号">{{ auth.user.phone }}</el-descriptions-item>
          <el-descriptions-item label="用户 ID">
            <span class="user-id">{{ auth.user.id }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <el-alert
          class="security-alert"
          title="登录保护已启用"
          description="访问令牌过期后会自动续期，刷新令牌每次使用后都会轮换。退出登录会使当前刷新令牌立即失效。"
          type="success"
          :closable="false"
          show-icon
        />

        <div class="account-actions">
          <router-link to="/documents"><el-button>文档管理</el-button></router-link>
          <router-link to="/chat"><el-button>知识库问答</el-button></router-link>
          <el-button type="primary" :loading="auth.loading" @click="refreshUser">
            刷新账户信息
          </el-button>
        </div>
      </el-card>
    </main>
  </div>
</template>
