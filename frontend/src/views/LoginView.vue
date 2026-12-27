<script setup>
import { t } from "../i18n.js";

import { reactive, ref, toRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import AuthShell from "../components/AuthShell.vue";
import PasswordResetDialog from "../components/PasswordResetDialog.vue";
import { useVerificationCode } from "../composables/useVerificationCode";
import { useAuthStore } from "../stores/auth";
import { getErrorMessage } from "../utils/errors";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const formRef = ref();
const accountType = ref("email");
const resetDialogOpen = ref(false);
const form = reactive({
  email: typeof route.query.email === "string" ? route.query.email : "",
  phone: "",
  password: "",
  code: "",
});

const {
  codeSent,
  remainingSeconds,
  resendSeconds,
  requesting,
  requestCode,
  resetCode,
} = useVerificationCode("login", toRef(form, "code"));

const rules = {
  email: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error(t('请输入邮箱')));
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)) {
          return callback(new Error(t('请输入正确的邮箱地址')));
        }
        callback();
      },
      trigger: "blur",
    },
  ],
  phone: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error(t('请输入手机号')));
        if (!/^1[3-9]\d{9}$/.test(value)) {
          return callback(new Error(t('请输入正确的 11 位手机号')));
        }
        callback();
      },
      trigger: "blur",
    },
  ],
  password: [{ required: true, get message() { return t('请输入密码'); }, trigger: "blur" }],
  code: [
    { required: true, get message() { return t('请输入验证码'); }, trigger: "blur" },
    { pattern: /^\d{6}$/, get message() { return t('验证码为 6 位数字'); }, trigger: "blur" },
  ],
};

watch([accountType, () => form.email, () => form.phone], () => {
  resetCode();
  formRef.value?.clearValidate("code");
});

async function handleRequestCode() {
  try {
    await formRef.value.validateField(accountType.value);
  } catch {
    return;
  }

  const account = form[accountType.value].trim();
  try {
    const result = await requestCode({ [accountType.value]: account });
    ElMessage.success(result.message);
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  }
}

async function handleLogin() {
  try {
    await formRef.value.validate();
  } catch {
    return;
  }

  const credentials = {
    [accountType.value]: form[accountType.value].trim(),
    password: form.password,
    code: form.code,
  };
  try {
    await auth.login(credentials);
    ElMessage.success(t('登录成功'));
    const redirect = route.query.redirect;
    const target =
      typeof redirect === "string" && redirect.startsWith("/") && !redirect.startsWith("//")
        ? redirect
        : "/account";
    await router.replace(target);
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  }
}

function handlePasswordReset({ accountType: type, account }) {
  accountType.value = type;
  form.email = type === "email" ? account : "";
  form.phone = type === "phone" ? account : "";
  form.password = "";
  resetCode();
  formRef.value?.clearValidate();
}
</script>

<template>
  <AuthShell :title="t('欢迎回来')" subtitle="登录后继续你的知识探索。">
    <el-alert
      v-if="route.query.registered"
      class="form-notice"
      :title="t('注册成功，请使用新账号登录')"
      type="success"
      :closable="false"
      show-icon
    />

    <el-radio-group v-model="accountType" class="account-switch" :aria-label="t('登录方式')">
      <el-radio-button value="email">{{ t('邮箱登录') }}</el-radio-button>
      <el-radio-button value="phone">{{ t('手机号登录') }}</el-radio-button>
    </el-radio-group>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      size="large"
      @submit.prevent="handleLogin"
    >
      <el-form-item v-if="accountType === 'email'" :label="t('邮箱')" prop="email">
        <el-input
          v-model.trim="form.email"
          type="email"
          placeholder="name@example.com"
          autocomplete="email"
          clearable
        />
      </el-form-item>
      <el-form-item v-else :label="t('手机号')" prop="phone">
        <el-input
          v-model.trim="form.phone"
          :placeholder="t('请输入 11 位手机号')"
          autocomplete="tel"
          maxlength="11"
          clearable
        />
      </el-form-item>

      <el-form-item prop="password">
        <template #label>
          <div class="password-label">
            <span>{{ t('密码') }}</span>
            <el-button type="primary" link @click="resetDialogOpen = true">{{ t('忘记密码？') }}</el-button>
          </div>
        </template>
        <el-input
          v-model="form.password"
          type="password"
          :placeholder="t('请输入登录密码')"
          autocomplete="current-password"
          show-password
        />
      </el-form-item>

      <el-form-item :label="t('验证码')" prop="code">
        <div class="code-input-row">
          <el-input
            v-model.trim="form.code"
            :placeholder="t('6 位数字')"
            inputmode="numeric"
            maxlength="6"
            autocomplete="one-time-code"
          />
          <el-button
            class="code-button"
            :loading="requesting"
            :disabled="resendSeconds > 0"
            @click="handleRequestCode"
          >
            {{ resendSeconds > 0 ? `${resendSeconds}s ${t('后重发')}` : t('获取验证码') }}
          </el-button>
        </div>
      </el-form-item>

      <div v-if="codeSent" class="verification-display" role="status">
        <span>{{ t('验证码已发送至账号绑定的邮箱') }}</span>
        <small>{{ t('请查收收件箱和垃圾邮件，验证码') }} {{ remainingSeconds }} {{ t('秒内有效') }}</small>
      </div>

      <el-button
        class="submit-button"
        type="primary"
        native-type="submit"
        :loading="auth.loading"
      >
        {{ t('登 录') }}
      </el-button>
    </el-form>

    <p class="auth-switch-text">
      {{ t('还没有账号？') }}<router-link to="/register">{{ t('立即注册') }}</router-link>
    </p>

    <PasswordResetDialog
      v-model="resetDialogOpen"
      :account-type="accountType"
      :email="form.email"
      :phone="form.phone"
      @success="handlePasswordReset"
    />
  </AuthShell>
</template>

<style scoped>
.password-label {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
}

.password-label :deep(.el-button) {
  height: auto;
  padding: 0;
  font-size: 13px;
}
</style>
