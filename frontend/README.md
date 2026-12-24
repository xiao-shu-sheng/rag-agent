# RAG Agent 前端

基于 Vue 3、Vite、Pinia、Vue Router、Axios 和 Element Plus 的认证页面。

## 启动

先按照 `../backend/.env.example` 配置并启动 FastAPI、PostgreSQL 和 Redis，再运行：

```powershell
npm install
npm run dev
```

访问 `http://localhost:5173`。开发服务器将 `/api` 代理到 `http://localhost:8000`；需要修改时复制 `.env.example` 为 `.env.local` 并调整 `VITE_API_PROXY_TARGET`。

生产部署时需由同一站点反向代理 `/api` 到 FastAPI，或根据部署域名另行配置跨域策略。

## 页面

- `/register`：邮箱、手机号、密码和验证码注册，邮箱与手机号均不可重复。
- `/login`：邮箱或手机号加密码、验证码登录；可通过“忘记密码”对话框验证账号并重置密码。
- `/account`：当前用户信息、令牌自动续期、退出登录，以及按页面、提供商和模型统计的 Token 使用量。
- `/settings/models`：选择 DeepSeek、OpenAI 或 Gemini 模型，管理当前用户的 API Key。

验证码由后端生成并通过 QQ 邮箱发送，五分钟内有效，60 秒后可重新获取。注册时发送到当前填写的邮箱；登录和忘记密码时发送到账号绑定的邮箱。忘记密码支持邮箱或手机号验证，获取验证码时不会透露账号是否存在。接口和页面不会返回或展示明文验证码，修改邮箱或手机号会清空已获取的验证码状态。

模型偏好和用户 API Key 由服务端按账号独立保存。Key 只以密文写入 PostgreSQL，接口仅显示掩码；未设置模型偏好时使用项目环境变量中的默认 DeepSeek。

## 检查

```powershell
npm test
npm run build
```

测试覆盖并发 401 共用一次刷新、刷新成功重放请求、刷新失败清理会话，以及登录等公开认证接口不触发刷新。
