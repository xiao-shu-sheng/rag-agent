<script setup>
import { t } from "../i18n.js";

import PreviewImage from "../components/PreviewImage.vue";
import { computed, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { ElMessage } from "element-plus";

import {
  deleteAvatar,
  getCurrentAvatar,
  updatePassword,
  updateProfile,
  uploadAvatar,
} from "../api/users";
import { useAuthStore } from "../stores/auth";
import { getErrorMessage } from "../utils/errors";

const auth = useAuthStore();
const profileRef = ref();
const passwordRef = ref();
const fileInput = ref();
const pageReady = ref(false);
const savingProfile = ref(false);
const savingPassword = ref(false);
const savingAvatar = ref(false);
const removingAvatar = ref(false);
const avatarFile = ref(null);
const avatarPreview = ref("");
const profile = reactive({
  email: "",
  phone: "",
  nickname: "",
  hobbies: "",
  birth_date: "",
  bio: "",
});
const passwords = reactive({
  current_password: "",
  new_password: "",
  confirm_password: "",
});
let previewUrl = "";

const avatarInitial = computed(() => {
  const name = profile.nickname || auth.user?.nickname || auth.user?.email || "U";
  return name.trim().charAt(0).toUpperCase();
});

const profileRules = {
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
  nickname: [{ max: 50, get message() { return t('昵称不能超过 50 个字符'); }, trigger: "blur" }],
  hobbies: [{ max: 500, get message() { return t('爱好不能超过 500 个字符'); }, trigger: "blur" }],
  bio: [{ max: 1000, get message() { return t('个人介绍不能超过 1000 个字符'); }, trigger: "blur" }],
};

const passwordRules = {
  current_password: [{ required: true, get message() { return t('请输入当前密码'); }, trigger: "blur" }],
  new_password: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error(t('请输入新密码')));
        if (value.length < 8 || value.length > 128 || !/[A-Za-z]/.test(value) || !/\d/.test(value)) {
          return callback(new Error(t('密码需为 8–128 位，并同时包含字母和数字')));
        }
        if (passwords.confirm_password) {
          passwordRef.value?.validateField("confirm_password").catch(() => {});
        }
        callback();
      },
      trigger: ["blur", "change"],
    },
  ],
  confirm_password: [
    {
      validator: (_rule, value, callback) => {
        if (!value) return callback(new Error(t('请再次输入新密码')));
        if (value !== passwords.new_password) return callback(new Error(t('两次输入的密码不一致')));
        callback();
      },
      trigger: "blur",
    },
  ],
};

function fillProfile() {
  if (!auth.user) return;
  Object.assign(profile, {
    email: auth.user.email || "",
    phone: auth.user.phone || "",
    nickname: auth.user.nickname || "",
    hobbies: auth.user.hobbies || "",
    birth_date: auth.user.birth_date || "",
    bio: auth.user.bio || "",
  });
}

function clearPreview() {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = "";
  avatarPreview.value = "";
}

function previewBlob(blob) {
  clearPreview();
  previewUrl = URL.createObjectURL(blob);
  avatarPreview.value = previewUrl;
}

async function loadAvatar() {
  if (!auth.user?.has_avatar) {
    clearPreview();
    return;
  }
  try {
    previewBlob(await getCurrentAvatar());
  } catch {
    clearPreview();
  }
}

function resetFileInput() {
  if (fileInput.value) fileInput.value.value = "";
}

function selectAvatar(event) {
  const file = event.target.files?.[0];
  if (!file) return;
  const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
  if (file.type && !allowedTypes.includes(file.type)) {
    ElMessage.error(t('头像仅支持 JPEG、PNG 或 WebP 图片'));
    resetFileInput();
    return;
  }
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.error(t('头像文件不能超过 2 MB'));
    resetFileInput();
    return;
  }
  avatarFile.value = file;
  previewBlob(file);
}

async function saveProfile() {
  try {
    await profileRef.value.validate();
  } catch {
    return;
  }
  savingProfile.value = true;
  try {
    auth.user = await updateProfile({
      email: profile.email.trim(),
      phone: profile.phone.trim(),
      nickname: profile.nickname.trim() || null,
      hobbies: profile.hobbies.trim() || null,
      birth_date: profile.birth_date || null,
      bio: profile.bio.trim() || null,
    });
    fillProfile();
    ElMessage.success(t('个人信息已保存'));
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    savingProfile.value = false;
  }
}

async function saveAvatar() {
  if (!avatarFile.value) return;
  savingAvatar.value = true;
  try {
    auth.user = await uploadAvatar(avatarFile.value);
    avatarFile.value = null;
    resetFileInput();
    await loadAvatar();
    ElMessage.success(t('头像已更新'));
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    savingAvatar.value = false;
  }
}

async function cancelAvatarSelection() {
  avatarFile.value = null;
  resetFileInput();
  await loadAvatar();
}

async function removeAvatar() {
  removingAvatar.value = true;
  try {
    await deleteAvatar();
    auth.user = { ...auth.user, has_avatar: false };
    avatarFile.value = null;
    resetFileInput();
    clearPreview();
    ElMessage.success(t('头像已移除'));
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    removingAvatar.value = false;
  }
}

async function savePassword() {
  try {
    await passwordRef.value.validate();
  } catch {
    return;
  }
  savingPassword.value = true;
  try {
    await updatePassword({
      current_password: passwords.current_password,
      new_password: passwords.new_password,
    });
    Object.assign(passwords, { current_password: "", new_password: "", confirm_password: "" });
    passwordRef.value.clearValidate();
    ElMessage.success(t('密码已修改'));
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    savingPassword.value = false;
  }
}

onMounted(async () => {
  try {
    if (!auth.user) await auth.fetchCurrentUser();
    fillProfile();
    await loadAvatar();
  } catch (error) {
    ElMessage.error(getErrorMessage(error));
  } finally {
    pageReady.value = true;
  }
});

onBeforeUnmount(clearPreview);
</script>

<template>
  <main class="account-container profile-page">
    <section class="account-heading">
      <p class="account-eyebrow">{{ t('账户设置') }}</p>
      <h1>{{ t('个人信息设置') }}</h1>
      <p>{{ t('维护你的联系方式和个人资料，让账户信息保持最新。') }}</p>
    </section>

    <el-skeleton v-if="!pageReady" :rows="8" animated />
    <template v-else-if="auth.user">
      <el-card class="account-card profile-card" shadow="never">
        <template #header>
          <div class="account-card-header">
            <div>
              <h2>{{ t('基本资料') }}</h2>
              <p>{{ t('邮箱和手机号可用于登录，且不能与其他账号重复') }}</p>
            </div>
          </div>
        </template>

        <div class="profile-layout">
          <section class="avatar-panel" :aria-label="t('头像设置')">
            <PreviewImage v-if="avatarPreview" class="profile-avatar-image" :src="avatarPreview" :alt="t('个人头像')" fit="cover" />
            <el-avatar v-else :size="112">
              {{ avatarInitial }}
            </el-avatar>
            <strong>{{ profile.nickname || t('未设置昵称') }}</strong>
            <span>{{ auth.user.email }}</span>
            <input
              ref="fileInput"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              hidden
              @change="selectAvatar"
            />
            <div class="avatar-actions">
              <el-button @click="fileInput?.click()">{{ t('选择图片') }}</el-button>
              <el-button
                type="primary"
                :disabled="!avatarFile"
                :loading="savingAvatar"
                @click="saveAvatar"
              >
                {{ t('保存头像') }}
              </el-button>
              <el-button v-if="avatarFile" @click="cancelAvatarSelection">{{ t('取消选择') }}</el-button>
              <el-button
                v-if="auth.user.has_avatar"
                type="danger"
                plain
                :loading="removingAvatar"
                @click="removeAvatar"
              >
                {{ t('移除头像') }}
              </el-button>
            </div>
            <small>{{ t('支持 JPEG、PNG、WebP，文件不超过 2 MB') }}</small>
          </section>

          <el-form
            ref="profileRef"
            :model="profile"
            :rules="profileRules"
            label-position="top"
            @submit.prevent="saveProfile"
          >
            <div class="form-grid">
              <el-form-item :label="t('邮箱')" prop="email">
                <el-input v-model.trim="profile.email" type="email" autocomplete="email" />
              </el-form-item>
              <el-form-item :label="t('手机号')" prop="phone">
                <el-input
                  v-model.trim="profile.phone"
                  maxlength="11"
                  autocomplete="tel"
                  :placeholder="t('11 位手机号')"
                />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item :label="t('昵称')" prop="nickname">
                <el-input v-model="profile.nickname" maxlength="50" :placeholder="t('你的称呼')" />
              </el-form-item>
              <el-form-item :label="t('出生年月日')" prop="birth_date">
                <el-date-picker
                  v-model="profile.birth_date"
                  type="date"
                  value-format="YYYY-MM-DD"
                  :placeholder="t('选择出生日期')"
                  :disabled-date="(date) => date.getTime() > Date.now()"
                  style="width: 100%"
                />
              </el-form-item>
            </div>
            <el-form-item :label="t('爱好')" prop="hobbies">
              <el-input
                v-model="profile.hobbies"
                maxlength="500"
                :placeholder="t('例如：阅读、烹饪、旅行')"
              />
            </el-form-item>
            <el-form-item :label="t('个人介绍')" prop="bio">
              <el-input
                v-model="profile.bio"
                type="textarea"
                :rows="5"
                maxlength="1000"
                show-word-limit
                :placeholder="t('介绍一下自己')"
              />
            </el-form-item>
            <div class="profile-actions">
              <el-button type="primary" native-type="submit" :loading="savingProfile">
                {{ t('保存个人信息') }}
              </el-button>
            </div>
          </el-form>
        </div>
      </el-card>

      <el-card class="account-card profile-card" shadow="never">
        <template #header>
          <div class="account-card-header">
            <div>
              <h2>{{ t('修改密码') }}</h2>
              <p>{{ t('新密码需为 8–128 位，并同时包含字母和数字') }}</p>
            </div>
          </div>
        </template>
        <el-form
          ref="passwordRef"
          :model="passwords"
          :rules="passwordRules"
          label-position="top"
          @submit.prevent="savePassword"
        >
          <el-form-item :label="t('当前密码')" prop="current_password">
            <el-input
              v-model="passwords.current_password"
              type="password"
              autocomplete="current-password"
              show-password
            />
          </el-form-item>
          <div class="form-grid">
            <el-form-item :label="t('新密码')" prop="new_password">
              <el-input
                v-model="passwords.new_password"
                type="password"
                autocomplete="new-password"
                show-password
              />
            </el-form-item>
            <el-form-item :label="t('确认新密码')" prop="confirm_password">
              <el-input
                v-model="passwords.confirm_password"
                type="password"
                autocomplete="new-password"
                show-password
              />
            </el-form-item>
          </div>
          <div class="profile-actions">
            <el-button type="primary" native-type="submit" :loading="savingPassword">
              {{ t('修改密码') }}
            </el-button>
          </div>
        </el-form>
      </el-card>
    </template>
    <el-empty v-else :description="t('暂无个人信息')" />
  </main>
</template>

<style scoped>
.profile-avatar-image { width: 112px; height: 112px; border-radius: 50%; cursor: zoom-in; flex-shrink: 0; }
.profile-card + .profile-card {
  margin-top: 24px;
}

.profile-layout {
  display: grid;
  grid-template-columns: 190px minmax(0, 1fr);
  gap: 32px;
}

.avatar-panel {
  display: flex;
  align-items: center;
  flex-direction: column;
  padding-right: 32px;
  border-right: 1px solid var(--line);
  text-align: center;
}

.avatar-panel :deep(.el-avatar) {
  flex-shrink: 0;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 38px;
  font-weight: 650;
}

.avatar-panel strong {
  max-width: 100%;
  margin-top: 16px;
  overflow: hidden;
  font-size: 17px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.avatar-panel > span {
  max-width: 100%;
  margin-top: 7px;
  overflow: hidden;
  color: var(--muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.avatar-actions {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 20px;
}

.avatar-actions :deep(.el-button) {
  margin: 0;
}

.avatar-panel small {
  margin-top: 16px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}

.profile-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 4px;
}

@media (max-width: 760px) {
  .profile-layout {
    grid-template-columns: 1fr;
  }

  .avatar-panel {
    padding: 0 0 28px;
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }
}
</style>
