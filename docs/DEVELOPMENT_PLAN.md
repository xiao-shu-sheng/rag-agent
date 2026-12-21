# 第一阶段开发计划

## 现状与设计对照

检查范围为项目文件及目录，未读取实际 `.env` 内容，未启动外部服务。

| 模块 | 当前状态 |
| --- | --- |
| 后端 | 已有依赖声明、锁文件、包结构；`main.py` 为空，尚无接口服务。 |
| 数据库 | 已有 PostgreSQL 引擎、会话工厂和检查点连接池的初稿；模型文件只有导入，尚无表定义或迁移。 |
| Redis | 已有客户端和连通检查初稿，尚未接入应用生命周期。 |
| 前端 | 目录为空，尚无 Vue 项目。 |
| 会话与问答 | 尚无注册登录、会话接口、消息持久化、检索或 Agent 执行实现。 |
| 知识库 | 已声明相关依赖，尚无切分、向量化和检索流程；需确认菜谱文件是否已提供。 |
| 测试 | 未发现测试用例或可运行的端到端流程。 |

## 技术与模块划分

保留 FastAPI、Vue 3、PostgreSQL、LangGraph 和 Chroma 的总体方案。将接口、业务服务、数据模型和存储初始化分开，避免导入模块时启动连接池。当前 PostgreSQL 代码存在 `pyscopg_pool` 拼写及 `aotocommit` 参数问题，需修正。检查点池应使用适合 psycopg 的连接串，和 SQLAlchemy 的驱动连接串分别处理。建议以 `pyproject.toml` 与 `uv.lock` 为依赖来源，避免两份依赖清单漂移。Redis 可在后续阶段按需启用。

## 第一阶段任务

1. **应用基础**：整理环境配置和 `.env.example`，修正数据库初始化，建立 FastAPI 应用、生命周期和健康接口。验收为服务能启动，健康接口可访问，资源能正常关闭。
2. **数据层**：定义用户、会话、消息模型及迁移流程。会话 UUID 作为独立的 LangGraph thread_id。验证数据库写入与读取及迁移可重复执行。
3. **用户与会话**：实现注册、登录、创建会话、会话列表及消息查询。按当前用户限定会话访问。用两个测试用户验证各自的会话数据。
4. **检索与问答**：确认初始 Markdown 文件位置，按 400/80 切片，通过 Ollama BGE-M3 写入 Chroma，默认检索 3 段。接入 DeepSeek 和 LangGraph，将检查点与聊天记录分别持久化。验证问答及重启后的会话恢复。
5. **前端**：用 Vite 初始化 Vue 3，配置 Router、Pinia、Axios 和 Element Plus。实现登录注册、会话列表和聊天页面，通过 API 完成完整问答流程。
6. **验收**：增加后端接口测试和前端构建检查，记录 PostgreSQL、Ollama、模型配置及前后端启动方式，验证从注册到历史消息恢复的完整流程。

## 进度与运行

### 第一次开发记录

- 已建立 FastAPI 入口、健康接口、基础配置和按需创建的 SQLAlchemy 会话工厂。
- 修改 `backend/app/main.py`、`backend/app/database/postgres.py`，新增 `backend/app/config.py`、`backend/.env.example` 和 `backend/tests/test_main.py`。
- 健康接口仅表示应用存活，尚未验证 PostgreSQL、Redis 或检查点连接。
- 在 `backend` 目录运行 `uv sync`，根据 `.env.example` 配置环境后运行 `uv run uvicorn app.main:app --reload`。访问 `/health` 查看状态。
- 已执行 `python -m unittest discover -s tests`，2 项测试通过。测试检查返回值和路由注册，尚未进行真实 HTTP 请求或数据库集成测试。
- 下一步完成数据模型、迁移及检查点连接池，再实现会话接口。

阶段整体尚未完成验收。前端命令待初始化后补充。每次任务完成后记录修改文件、测试结果及剩余工作。
