# RAG Agent 移动端

独立的 Expo / React Native / TypeScript 客户端，复用项目 FastAPI 接口。界面使用原生控件、Safe Area、SF Symbols、分组卡片及系统弹窗，参考 [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)。

## 功能

- 登录、注册、邮箱验证码、密码重置
- 多会话问答、改名、删除、流式回答、来源和联网搜索
- 麦克风录音、音频上传、语音消息播放及转写查看
- 文档上传、索引重试、删除、预览、下载分享、查阅记录
- 个人资料、头像、密码及模型设置
- 账户统计、页面时长采集、操作分析报告和会话操作记录
- 列表搜索与时间快捷筛选

## 启动

先按根目录 README 启动后端及依赖服务。语音功能需要按 docs/VOICE.md 准备模型。

建议使用 Node.js 24 LTS。

```powershell
Set-Location mobile
Copy-Item .env.example .env
npm ci
npm start
```

在 .env 中将 EXPO_PUBLIC_API_URL 改为手机可访问的后端地址。真机使用电脑的局域网 IP，Android 模拟器通常使用 10.0.2.2，iOS 模拟器可使用 localhost。后端需监听可访问的地址，例如在 backend 目录运行

```powershell
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

使用兼容当前 SDK 的 Expo 开发客户端，或在 macOS 上运行 npm run ios。原生构建需要对应平台的开发工具。生产环境使用 HTTPS，并配置原生应用的正式标识和图标。

## 验证

```powershell
npm run typecheck
npm test
npx expo export --platform ios
```

测试覆盖流式事件解析。iOS 真机布局、麦克风、播放和完整后端联调需要在设备上验收。PDF 使用系统文件分享预览，Office 使用提取文本预览。页面统计默认关闭，可在设置中启用。

## 目录

- App.tsx：安全区域、账户入口、底部导航和页面停留统计
- src/api.ts：接口调用、会话恢复和流式响应
- src/ChatScreen.tsx：聊天与语音
- src/DocumentsScreen.tsx：知识库
- src/AccountScreens.tsx：统计、资料、模型和记录
- src/AuthScreen.tsx：账户入口
- src/ui.tsx：共享界面和时间筛选
- src/app/：Expo Router 页面入口
