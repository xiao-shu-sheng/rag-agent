<script setup>
import { reactive, ref, toRef, watch } from "vue";
import { ElMessage } from "element-plus";

import { resetPassword } from "../api/auth";
import { useVerificationCode } from "../composables/useVerificationCode";
import { getErrorMessage } from "../utils/errors";

const props = defineProps({
  accountType: { type: String, default: "email" },
  email: { type: String, default: "" },
  phone: { type: String, default: "" },
});
const emit = defineEmits(["success"]);
const open = defineModel({ type: Boolean, required: true });
const formRef = ref();
const accountType = ref("email");
const submitting = ref(false);
const form = reactive({
  email: "",
  phone: "",
  newPassword: "",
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
} = useVerificationCode("reset_password", toRef(form, "code"));

function validatePassword(_rule, value, callback) {
  if (!value) return callback(new Error("请设置新密码"));
  if (value.length < 8 || value.length > 128 || !/[A-Za-z]/.test(value) || !/\d/.test(value)) {
    return callback(new Error("密码需为 8–128 位，并同时包含字母和数字"));
  }
  if (form.confirmPassword) formRef.value?.validateField("confirmPassword").catch(() => {});
  callback();
}

const rules = {
  email: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error("请输入邮箱"));
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)) {
          return callback(new Error("请输入正确的邮箱地址"));
        }
        callback();
      },
      trigger: "blur",
    },
  ],
  phone: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error("请输入手机号"));
        if (!/^1[3-9]\d{9}$/.test(value)) {
          return callback(new Error("请输入正确的 11 位手机号"));
        }
        callback();
      },
      trigger: "blur",
    },
  ],
  newPassword: [{ validator: validatePassword, trigger: ["blur", "change"] }],
  confirmPassword: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error("请再次输入新密码"));
        if (value !== form.newPassword) return callback(new Error("两次输入的密码不一致"));
        callback();
      },
      trigger: "blur",
    },
  ],
  code: [
    { required: true, message: "请输入验证码", trigger: "blur" },
    { pattern: /^\d{6}$/, message: "验证码为 6 位数字", trigger: "blur" },
  ],
};

watch(open, (visible) => {
  if (!visible) return;
  accountType.value = props.accountType;
  form.email = props.email;
  form.phone = props.phone;
});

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

async function handleSubmit() {
  try {
    await formRef.value.validate();
  } catch {
    return;
  }

  submitting.value = true;
  const type = accountType.value;
  const account = form[type].trim();
  try {
    await resetPassword({
      [type]: account,
      new_password: form.newPassword,
      code: form.code,
    });
    emit("success", { accountType: type, account });
    open.value = false;
    ElMessage.success("密码重置成功，请使用新密码登录");
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    submitting.value = false;
  }
}

function handleClosed() {
  resetCode();
  Object.assign(form, { email: "", phone: "", newPassword: "", confirmPassword: "", code: "" });
  formRef.value?.clearValidate();
}
</script>

<template>
  <el-dialog
    v-model="open"
    title="重置密码"
    width="min(480px, 92vw)"
    append-to-body
    :close-on-click-modal="!submitting && !requesting"
    :close-on-press-escape="!submitting && !requesting"
    :show-close="!submitting && !requesting"
    @closed="handleClosed"
  >
    <p class="reset-description">
      使用邮箱或手机号验证身份，验证码将发送至账号绑定的邮箱。
    </p>

    <el-radio-group
      v-model="accountType"
      class="account-switch"
      aria-label="重置密码验证方式"
      :disabled="submitting || requesting"
    >
      <el-radio-button value="email">邮箱验证</el-radio-button>
      <el-radio-button value="phone">手机号验证</el-radio-button>
    </el-radio-group>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      :disabled="submitting || requesting"
      label-position="top"
      size="large"
      @submit.prevent="handleSubmit"
    >
      <el-form-item v-if="accountType === 'email'" label="邮箱" prop="email">
        <el-input
          v-model.trim="form.email"
          type="email"
          placeholder="name@example.com"
          autocomplete="email"
          clearable
        />
      </el-form-item>
      <el-form-item v-else label="手机号" prop="phone">
        <el-input
          v-model.trim="form.phone"
          placeholder="请输入 11 位手机号"
          autocomplete="tel"
          maxlength="11"
          clearable
        />
      </el-form-item>

      <el-form-item label="新密码" prop="newPassword">
        <el-input
          v-model="form.newPassword"
          type="password"
          placeholder="字母和数字，至少 8 位"
          autocomplete="new-password"
          show-password
        />
      </el-form-item>

      <el-form-item label="确认新密码" prop="confirmPassword">
        <el-input
          v-model="form.confirmPassword"
          type="password"
          placeholder="再次输入新密码"
          autocomplete="new-password"
          show-password
        />
      </el-form-item>

      <el-form-item label="验证码" prop="code">
        <div class="code-input-row">
          <el-input
            v-model.trim="form.code"
            placeholder="6 位数字"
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
            {{ resendSeconds > 0 ? `${resendSeconds}s 后重发` : "获取验证码" }}
          </el-button>
        </div>
      </el-form-item>

      <div v-if="codeSent" class="verification-display" role="status">
        <span>请查收账号绑定的邮箱</span>
        <small>如果账号存在，验证码已发送，{{ remainingSeconds }} 秒内有效</small>
      </div>

      <div class="reset-actions">
        <el-button :disabled="submitting" @click="open = false">取消</el-button>
        <el-button type="primary" native-type="submit" :loading="submitting">确认重置</el-button>
      </div>
    </el-form>
  </el-dialog>
</template>

<style scoped>
.reset-description {
  margin: 0 0 20px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.7;
}

.reset-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 8px;
}

.reset-actions .el-button {
  min-width: 96px;
  margin: 0;
}
</style>
