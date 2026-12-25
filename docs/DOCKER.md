# Docker Compose 部署

## 准备

安装 Docker 和 Docker Compose。首次构建需要下载镜像、Python/Node 依赖、LibreOffice 和 BGE-M3 模型，所需时间取决于网络与磁盘空间。

在项目根目录复制环境模板并填写本机配置。

```powershell
Copy-Item .env.docker.example .env.docker
```

填写 PostgreSQL、应用、QQ 邮件和 DeepSeek 所需配置。数据库密码会用于连接 URI，需使用 URL 可直接表示的值。不要提交真实的 `.env.docker`。

语音问答需要在项目根目录准备 `models/sense-voice/model.int8.onnx` 和 `tokens.txt`。下载命令见 [语音指南](VOICE.md)。Compose 会将该目录只读挂载到后端。

## 启动

```powershell
docker compose --env-file .env.docker up --build -d
docker compose --env-file .env.docker ps
```

访问 http://localhost:8080 。可通过 `WEB_PORT` 和 `BACKEND_PORT` 修改宿主机端口。后端就绪接口默认为 http://localhost:8000/ready 。

首次启动时 PostgreSQL 会按文件名顺序执行 `backend/migrations` 中的 SQL，随后初始化 LangGraph Checkpoint。Ollama 初始化任务下载 BGE-M3，完成后后端和前端才会启动。

查看日志

```powershell
docker compose --env-file .env.docker logs -f backend
docker compose --env-file .env.docker logs ollama-model
```

## 数据与升级

PostgreSQL、Ollama 模型、Chroma 索引和后端日志使用命名卷。普通 `down` 会保留这些卷。

```powershell
docker compose --env-file .env.docker down
```

数据库初始化脚本仅在空数据卷首次启动时执行。已有部署升级时，先备份，再按顺序执行尚未应用的迁移。当前没有自动迁移版本记录。删除卷会丢失持久化数据。

模型设置功能需要 `010_model_settings.sql`。已有数据卷升级时手工执行该脚本，随后重新构建后端和前端。用户 API Key 的加密密钥由 `JWT_SECRET` 派生，升级时应保持该值不变。

语音功能还需要按顺序执行尚未应用的 `011_voice_recordings.sql` 和 `012_message_voice.sql`。

## 手工验证

进入 Web 页面上传 Markdown，等待索引完成，创建会话并提问。检查回答来源、历史会话和统计页面。真实问答默认调用 DeepSeek，也可在模型设置中配置当前用户的 OpenAI 或 Gemini 凭据。
