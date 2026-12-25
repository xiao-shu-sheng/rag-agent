# RAG Agent

基于 FastAPI 和 Vue 3 的前后端分离知识库问答项目。支持多格式文档解析、向量检索、多轮问答、会话管理及账户统计。

## 功能

- **知识库**：上传文档、导入默认文档、查看查阅记录、重试索引和删除上传文档。
- **RAG 问答**：使用 BGE-M3 生成向量，通过 Chroma 检索相关片段，由 LangGraph 编排 DeepSeek 问答并展示来源。
- **联网搜索**：可在问答页开启 SerpApi 搜索，将搜索摘要和链接作为补充来源。
- **会话管理**：创建、切换、改名和删除会话，查看操作记录。聊天消息和 Checkpoint 保存到 PostgreSQL。
- **语音问答**：录音或上传音频后，使用本地 sherpa-onnx SenseVoice 转写并生成回答。聊天中可播放音频、查看转写，历史消息保留录音。
- **文档预览**：图片和 PDF 支持浏览器预览，Office 文档展示提取文本。
- **模型设置**：用户可选择 DeepSeek、OpenAI 或 Gemini，未设置时使用项目默认模型。
- **文档解析**：支持 Markdown、TXT、PDF、Word、Excel 和图片文字识别。旧版 Office 文件转换需要 LibreOffice，图片 OCR 需要 Tesseract。
- **统计分析**：可选的页面操作统计、停留时长、模型 Token 用量图表，以及按时间范围生成的分析报告。

## 技术栈

| 层级 | 技术 |
| --- | --- |
| 后端 | Python、FastAPI、SQLAlchemy、Pydantic |
| RAG | LangChain、LangGraph、DeepSeek、Ollama、BGE-M3、Chroma |
| 数据 | PostgreSQL、Redis |
| 前端 | Vue 3、Vite、Pinia、Vue Router、Element Plus、Axios、ECharts |
| 文档 | pypdf、python-docx、openpyxl、Pillow、Tesseract、LibreOffice |
| 语音 | sherpa-onnx、SenseVoice INT8、FFmpeg |
| 工具 | uv、unittest、Node.js |

## 目录

```text
backend/
  app/              FastAPI 应用、数据模型和业务服务
  migrations/       PostgreSQL 迁移脚本
  tests/            后端测试
frontend/
  src/              Vue 页面、组件、路由和接口调用
  tests/            前端测试
docs/               项目说明、开发进度和运行文档
LICENSE             MIT 许可证
```

## 本地启动

使用 Docker 一键部署请参阅 [Docker Compose 部署指南](docs/DOCKER.md)。

React Native 移动客户端的启动和验证步骤见 [mobile/README.md](mobile/README.md)。

准备 Python 3.12.10 或更新版本、uv、Node.js、PostgreSQL、Redis 和 Ollama。使用图片识别或旧版 Office 文档时，还需安装对应的系统工具。

在项目根目录打开 PowerShell。

```powershell
Set-Location backend
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv sync
ollama pull bge-m3
```

根据本机环境填写 `backend/.env`。真实配置文件请保留在本地。启动所需服务，按 [本地启动与测试指南](docs/RUNNING.md) 初始化数据库和 LangGraph Checkpoint。

使用语音问答前，请按 [语音配置指南](docs/VOICE.md) 下载 SenseVoice 模型并安装 FFmpeg。Docker 镜像已包含 FFmpeg，模型目录需单独挂载。

在 `backend` 目录启动后端。

```powershell
uv run uvicorn app.main:app --reload
```

另开终端，在项目根目录启动前端。

```powershell
Set-Location frontend
npm ci
npm run dev
```

打开 http://localhost:5173 。API 文档位于 http://localhost:8000/docs ，可通过 http://localhost:8000/ready 检查数据库就绪状态。

## 导入默认文档

在 `backend` 目录运行，替换为本地文件路径。

```powershell
uv run python -m app.import_document "C:\path\to\recipe.md"
```

也可以在 Web 上传文档并建立索引。索引需要 Ollama 服务可用，问答需要 DeepSeek 服务可用。

## 联网搜索

在 `backend/.env` 中填写 `SERP_API_KEY`。Docker 部署时在 `.env.docker` 中填写同名变量。问答页勾选联网搜索后，问题将发送到 SerpApi，结果摘要会用于生成回答。搜索调用可能消耗服务额度。

## 测试

```powershell
# backend 目录
uv run python -m unittest discover -s tests

# frontend 目录
npm test
npm run build
```

自动测试包含模拟模型和 SQLite 测试。真实 PostgreSQL、Ollama 和 DeepSeek 的联调需在配置好服务后单独验证。

## 文档

- [项目设计](docs/PROJECT_OVERVIEW.md)
- [启动与迁移](docs/RUNNING.md)
- [开发进度](docs/DEVELOPMENT_PLAN.md)
- [日志使用](docs/LOGGING.md)
- [Docker Compose 部署](docs/DOCKER.md)
- [语音识别与聊天](docs/VOICE.md)
- [图片 OCR](docs/OCR.md)
- [对话上下文压缩](docs/CONTEXT_COMPRESSION.md)

## License

本项目采用 [MIT License](LICENSE)。
