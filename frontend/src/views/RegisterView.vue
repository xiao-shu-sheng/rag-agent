<script setup>
import { t } from "../i18n.js";

import { reactive, ref, toRef, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";

import { register } from "../api/auth";
import AuthShell from "../components/AuthShell.vue";
import { useVerificationCode } from "../composables/useVerificationCode";
import { getErrorMessage } from "../utils/errors";

const router = useRouter();
const formRef = ref();
const submitting = ref(false);
const form = reactive({
  email: "",
  phone: "",
  password: "",
  confirmPassword: "",
  code: "",
});

const {
  codeSent,
  remainingSeconds,
  resendSeconds,
  requesting,
  requestCode,
  resetCode,
} = useVerificationCode("register", toRef(form, "code"));

function validatePassword(_rule, value, callback) {
  if (!value) return callback(new Error(t('请设置密码')));
  if (value.length < 8 || value.length > 128 || !/[A-Za-z]/.test(value) || !/\d/.test(value)) {
    return callback(new Error(t('密码需为 8–128 位，并同时包含字母和数字')));
  }
  if (form.confirmPassword) formRef.value?.validateField("confirmPassword").catch(() => {});
  callback();
}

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
  password: [{ validator: validatePassword, trigger: ["blur", "change"] }],
  confirmPassword: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error(t('请再次输入密码')));
        if (value !== form.password) return callback(new Error(t('两次输入的密码不一致')));
        callback();
      },
      trigger: "blur",
    },
  ],
  code: [
    { required: true, get message() { return t('请输入验证码'); }, trigger: "blur" },
    { pattern: /^\d{6}$/, get message() { return t('验证码为 6 位数字'); }, trigger: "blur" },
  ],
};

watch([() => form.email, () => form.phone], () => {
  resetCode();
  formRef.value?.clearValidate("code");
});

async function handleRequestCode() {
  try {
    await formRef.value.validateField(["email", "phone"]);
  } catch {
    return;
  }

  try {
    const result = await requestCode({ email: form.email.trim(), phone: form.phone.trim() });
    ElMessage.success(result.message);
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  }
}

async function handleRegister() {
  try {
    await formRef.value.validate();
  } catch {
    return;
  }

  submitting.value = true;
  try {
    await register({
      email: form.email.trim(),
      phone: form.phone.trim(),
      password: form.password,
      code: form.code,
    });
    await router.push({
      name: "login",
      query: { registered: "1", email: form.email.trim() },
    });
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <AuthShell :title="t('创建账号')" subtitle="只需几步，开启你的智能知识库。">
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      size="large"
      @submit.prevent="handleRegister"
    >
      <div class="form-grid">
        <el-form-item :label="t('邮箱')" prop="email">
          <el-input
            v-model.trim="form.email"
            type="email"
            placeholder="name@example.com"
            autocomplete="email"
          />
        </el-form-item>
        <el-form-item :label="t('手机号')" prop="phone">
          <el-input
            v-model.trim="form.phone"
            :placeholder="t('11 位手机号')"
            autocomplete="tel"
            maxlength="11"
          />
        </el-form-item>
      </div>

      <div class="form-grid">
        <el-form-item :label="t('密码')" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            :placeholder="t('字母和数字，至少 8 位')"
            autocomplete="new-password"
            show-password
          />
        </el-form-item>
        <el-form-item :label="t('确认密码')" prop="confirmPassword">
          <el-input
            v-model="form.confirmPassword"
            type="password"
            :placeholder="t('再次输入密码')"
            autocomplete="new-password"
            show-password
          />
        </el-form-item>
      </div>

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
        <span>{{ t('验证码已发送至当前填写的邮箱') }}</span>
        <small>{{ t('请查收收件箱和垃圾邮件，验证码') }} {{ remainingSeconds }} {{ t('秒内有效') }}</small>
      </div>

      <el-button
        class="submit-button"
        type="primary"
        native-type="submit"
        :loading="submitting"
      >
        {{ t('注 册') }}
      </el-button>
    </el-form>

    <p class="auth-switch-text">
      {{ t('已有账号？') }}<router-link to="/login">{{ t('返回登录') }}</router-link>
    </p>
  </AuthShell>
</template>
