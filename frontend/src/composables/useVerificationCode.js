import { onUnmounted, ref } from "vue";

import { requestVerificationCode } from "../api/auth";

export function useVerificationCode(purpose, code) {
  const codeSent = ref(false);
  const remainingSeconds = ref(0);
  const resendSeconds = ref(0);
  const requesting = ref(false);
  let timer = null;
  let expiresAt = 0;
  let resendAt = 0;

  function stopTimer() {
    if (timer) window.clearInterval(timer);
    timer = null;
  }

  function updateCountdowns() {
    remainingSeconds.value = Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));
    resendSeconds.value = Math.max(0, Math.ceil((resendAt - Date.now()) / 1000));
    if (codeSent.value && remainingSeconds.value === 0) {
      codeSent.value = false;
      code.value = "";
    }
    if (remainingSeconds.value === 0 && resendSeconds.value === 0) {
      stopTimer();
    }
  }

  function startTimer() {
    stopTimer();
    updateCountdowns();
    timer = window.setInterval(updateCountdowns, 1000);
  }

  async function requestCode(credentials) {
    resetCode();
    requesting.value = true;
    try {
      const data = await requestVerificationCode({ purpose, ...credentials });
      codeSent.value = true;
      expiresAt = Date.now() + data.expires_in * 1000;
      resendAt = Date.now() + Math.min(60, data.expires_in) * 1000;
      startTimer();
      return data;
    } finally {
      requesting.value = false;
    }
  }

  function resetCode() {
    stopTimer();
    code.value = "";
    codeSent.value = false;
    remainingSeconds.value = 0;
    resendSeconds.value = 0;
    expiresAt = 0;
    resendAt = 0;
  }

  onUnmounted(stopTimer);

  return {
    codeSent,
    remainingSeconds,
    resendSeconds,
    requesting,
    requestCode,
    resetCode,
  };
}
