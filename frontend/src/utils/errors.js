export function getErrorMessage(error) {
  const detail = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join("；");
  }
  if (error.code === "ECONNABORTED") return "请求超时，请稍后重试";
  if (!error.response) return "无法连接服务器，请确认后端服务已启动";
  return "操作失败，请稍后重试";
}
