# RAG Agent 后端

基于 FastAPI 的知识库问答服务，负责文档解析与索引、RAG 问答、会话管理、语音转写和账户统计。前端通过 HTTP 调用本服务。

## 技术与目录

使用 Python、FastAPI、SQLAlchemy、LangChain、LangGraph、PostgreSQL、Redis 和 Chroma。Ollama 提供 BGE-M3 向量服务，聊天模型由用户设置或项目默认配置决定。

| 路径 | 用途 |
| --- | --- |
| `app/main.py` | 应用入口、健康检查、路由注册 |
| `app/api/` | HTTP 接口 |
| `app/services/` | 文档、问答、语音、统计等业务逻辑 |
| `app/database/` | 数据模型、连接和检查点存储 |
| `migrations/` | PostgreSQL SQL 迁移 |
| `tests/` | 后端自动化测试 |
| `.env.example` | 环境变量模板 |

## 本地启动

准备 Python 3.12.10 或更新版本、uv、PostgreSQL、Redis 和 Ollama。以下命令从项目根目录执行。

```bash
cd backend
cp -n .env.example .env
uv sync --frozen
```

根据本机服务填写 `.env`，已有文件会保留。配置文件按当前工作目录加载，因此后续命令均在 `backend` 下执行。准备向量模型：

```bash
ollama pull bge-m3
```

### 数据库初始化

在空业务数据库上按文件名顺序执行 `migrations/*.sql`，连接目标应与 `POSTGRES_URI` 一致。使用 psql 时填写本机数据库名和用户名。

```bash
(
  for migration in migrations/*.sql; do
    psql -h localhost -U YOUR_USER -d YOUR_DATABASE -v ON_ERROR_STOP=1 -f "$migration" || exit 1
  done
  uv run python -m app.init_checkpoints
)
```

已有数据库先核对已执行的迁移，仅执行尚未完成的脚本。脚本没有自动版本追踪，迁移失败时先处理失败原因，再初始化检查点。

### 启动与检查

```bash
uv run uvicorn app.main:app --reload
```

- [接口文档](http://localhost:8000/docs)
- [存活检查](http://localhost:8000/health)仅检查应用是否运行。
- [就绪检查](http://localhost:8000/ready)检查数据库连接和业务表字段，503 时检查服务及迁移状态。

前端启动方法见 [项目 README](../README.md)。

## 配置说明

以 `.env.example` 为模板，真实 `.env` 保留在本机。

| 配置项 | 用途 |
| --- | --- |
| `POSTGRES_URI`、`REDIS_URL` | 数据库及临时状态服务地址 |
| `OLLAMA_BASE_URL`、`EMBEDDING_MODEL` | 向量服务地址和模型名 |
| `CHROMA_PATH`、`CHROMA_COLLECTION` | 向量存储目录和集合 |
| `DEEPSEEK_MODEL` | 默认聊天模型名称 |
| `SHERPA_MODEL_DIR`、`SHERPA_NUM_THREADS`、`FFMPEG_CMD` | 本地语音模型目录、线程数和音频工具 |
| `TESSERACT_CMD`、`OCR_LANGUAGES` | OCR 工具路径和语言组合 |
| `CONTEXT_*` | 历史摘要开关、触发阈值和字符预算 |

语音模型文件需单独准备。Mac 上可将 `SHERPA_MODEL_DIR` 指向项目根目录下的 `models/sense-voice` 的绝对路径。中文图片识别需要 Tesseract 的 `chi_sim` 和 `eng` 语言数据。旧版 DOC/XLS 转换需要 PATH 中可用的 LibreOffice `soffice`。

详细说明见[语音指南](../docs/VOICE.md)、[OCR 指南](../docs/OCR.md)和[上下文压缩](../docs/CONTEXT_COMPRESSION.md)。

## 文档索引与问答

可通过前端上传文档并建立索引，也可在 `backend` 下导入默认文档。

```bash
uv run python -m app.import_document /absolute/path/to/document.md
```

同一路径再次导入会使用数据库中保存的原文重新索引。索引需要 Ollama 可用。聊天接口支持普通响应和 SSE 流式响应，具体请求格式见接口文档。

文档列表通过 `GET /api/documents?source=upload` 或
`GET /api/documents?source=default` 查询，省略来源时默认查询个人上传。
查阅记录使用 `GET /api/document-reads`，会话操作记录使用
`GET /api/chat/session-events`。列表支持的筛选参数见接口文档。

## 测试

```bash
uv run python -m unittest discover -s tests
```

自动测试包含模拟模型和 SQLite 测试。真实数据库、向量服务、聊天模型及语音输入仍需分别联调。

更多运行说明见 [RUNNING.md](../docs/RUNNING.md)，容器部署见 [DOCKER.md](../docs/DOCKER.md)。
