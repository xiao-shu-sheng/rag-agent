# 第一阶段开发计划

## 现状与设计对照

检查范围为项目文件及目录，未读取实际 `.env` 内容，未启动外部服务。

| 模块 | 当前状态 |
| --- | --- |
| 后端 | 已有 FastAPI 健康接口、QQ 邮箱验证码和完整注册、登录、刷新、退出、当前用户接口。 |
| 数据库 | 用户、会话、消息和文档模型已与实际 PostgreSQL 对齐，`001` 至 `007` 迁移及 Checkpoint 初始化均已执行。 |
| Redis | 已用于保存五分钟验证码和刷新令牌哈希，验证码校验使用原子脚本。 |
| 前端 | 已有 Vue 3 注册、登录和账户页面，接入路由守卫、Pinia 和 Axios 自动刷新。 |
| 会话与问答 | 已有会话数据服务，尚未提供会话 HTTP 接口、检索或 Agent 执行实现。 |
| 知识库 | 已声明相关依赖，尚无切分、向量化和检索流程；需确认菜谱文件是否已提供。 |
| 测试 | 后端有 37 项测试，前端有 3 项令牌拦截器测试和生产构建检查。 |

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

### 第二次开发记录

- 完成用户、会话和消息 ORM 模型，新增 `backend/migrations/001_initial.sql` 初始建表脚本及 `backend/app/database/checkpoint.py` 检查点连接上下文。
- 新增 `backend/tests/test_models.py`，验证模型映射和外键。检查点目前使用单连接上下文，连接池可在并发需求明确后引入。
- 在空 PostgreSQL 数据库上，使用 `psql` 连接目标数据库并执行 `psql -f migrations/001_initial.sql`。脚本仅供首次执行，尚无版本追踪或自动迁移机制。
- 检查点首次部署需通过 `checkpoint_store()` 获取实例并调用 `setup()` 创建其表。
- 后端目录下运行 `uv run python -m unittest discover -s tests`，3 项测试通过，检查点模块导入成功。尚未连接 PostgreSQL 验证建表和检查点读写。
- 下一步实现注册、登录、会话创建与列表、消息查询，并补充接口测试。

### 第三次开发记录

- 新增 `backend/app/services/sessions.py`，提供会话创建、列表和消息查询的数据服务。
- 新增 `backend/tests/test_sessions.py`，使用内存 SQLite 验证会话创建和列表查询。
- 运行 `uv run python -m unittest discover -s tests`，4 项测试通过。PostgreSQL 集成尚未验证。
- 当前服务尚未接入 HTTP 路由。注册、登录和认证相关工作尚未完成，不能作为完整用户接口使用。

### 第四次开发记录

- 根据新增需求，提前建立文档数据层。默认文档和用户上传文档均保存到 PostgreSQL，包含原始内容、来源、名称和可选来源地址。上传文档记录用户 ID。
- 新增 `backend/app/database/documents.py`、`backend/migrations/002_documents.sql` 和 `backend/app/services/documents.py`。查阅记录单独保存，支持按用户查询上传记录和查阅历史。
- 新增 `backend/tests/test_documents.py`，调整模型测试以允许新增表。运行 `uv run python -m unittest discover -s tests`，5 项测试通过，使用内存 SQLite。
- 在已执行初始脚本的 PostgreSQL 数据库上执行 `psql -f migrations/002_documents.sql`。尚未进行 PostgreSQL 集成测试。
- 后续实现默认地址导入、上传接口、查阅事件接入、分页列表和 Web 页面，再接入文档切片及向量存储。当前尚未实现文件上传、地址读取或页面。

### 第五次开发记录

- 完成注册、登录和双令牌认证。注册提交邮箱、手机号、密码和验证码；邮箱与手机号分别唯一。登录使用邮箱或手机号加密码，并校验登录验证码。
- 验证码为 6 位数字，保存在 Redis，5 分钟过期，最多错误 5 次。当前没有短信或邮件通道，获取验证码的接口会把验证码返回给调用方。
- 密码使用 Argon2id 单向哈希保存。登录成功签发 15 分钟访问令牌（JWT）和 7 天刷新令牌；刷新令牌只保存哈希，使用时轮换，旧令牌立即失效。
- 修改用户模型和 `backend/migrations/003_user_contacts.sql`。新增 `backend/app/security/`、`backend/app/services/auth.py`、`backend/app/api/auth.py`。认证接口前缀为 `/api/auth`。
- 当前 PostgreSQL 业务库原先没有表，已依次执行 `001_initial.sql`、`002_documents.sql` 和 `003_user_contacts.sql`。Redis 需可连接，验证码和刷新令牌依赖它。
- 后端目录运行 `uv run python -m unittest discover -s tests`，12 项测试通过。测试使用内存 SQLite 和内存验证码存储，不连接 PostgreSQL 或 Redis。
- 下一步把会话接口接到当前用户，并实现会话与聊天页面。

### 第六次开发记录

- 完成 Vue 3 Web 认证页面：`/register` 支持邮箱、手机号、密码、确认密码和验证码注册；`/login` 支持邮箱或手机号加密码和验证码登录；`/account` 展示当前用户并支持退出。
- 获取验证码后，页面显示 6 位数字、五分钟有效倒计时和 60 秒重发倒计时。修改账号或联系方式会清除旧验证码，避免误用与其他账号绑定的验证码。
- 前端使用 Pinia 保存用户状态，Axios 自动携带访问令牌。访问令牌过期时，多个并发 401 请求共享一次刷新请求，成功后重放原请求；刷新失败后清除本地会话并返回登录页。
- 后端将 Redis 验证码的错误计数、有效期检查和成功消费合并为原子 Lua 操作，避免并发重复消费同一验证码。
- 新增 `backend/tests/test_auth_api.py`，以真实 FastAPI 路由和内存数据库、内存缓存覆盖注册、两种登录方式、当前用户、刷新轮换、退出、重复联系方式和无效令牌。
- 新增 `frontend/tests/auth-interceptors.test.js`，验证并发刷新、刷新失败清理和认证接口不触发刷新。前端测试使用 Node.js 内置测试运行器，未增加测试依赖。
- 后端 `uv run python -m unittest discover -s tests` 共 16 项测试通过；前端 `npm test` 共 3 项测试通过，`npm run build` 构建通过。构建仅有全量引入 Element Plus 的包体积提示。
- 已核对实际 PostgreSQL 用户表包含 `email`、`phone` 字段；Redis 连通检查和原子验证码消费检查通过。未在正式业务库中写入测试用户。

### 认证功能运行方法

1. 在 `backend` 目录复制 `.env.example` 为 `.env`，配置 PostgreSQL、Redis、至少 32 个字符的随机 `JWT_SECRET` 和 QQ SMTP，再运行 `uv sync` 和 `uv run uvicorn app.main:app --reload`。
2. 对新数据库依次执行 `migrations/001_initial.sql`、`002_documents.sql`、`003_user_contacts.sql`。已有数据库只需执行尚未执行的迁移。
3. 在 `frontend` 目录运行 `npm install` 和 `npm run dev`。Vite 默认将 `/api` 代理到 `http://localhost:8000`，可通过 `VITE_API_PROXY_TARGET` 修改。
4. 访问 `http://localhost:5173/register` 注册，再登录进入账户中心。前端测试运行 `npm test`，生产构建运行 `npm run build`。

验证码由后端生成并通过 QQ 邮箱发送，接口和 Web 页面不再返回或展示明文验证码。注册时发送到用户填写的邮箱；登录时无论使用邮箱还是手机号，都发送到数据库中该用户绑定的邮箱。

阶段整体尚未完成验收，会话接口、聊天页面和 RAG 问答仍待接入。每次任务完成后记录修改文件、测试结果及剩余工作。

### 默认文档导入开发记录

- 新增 `backend/app/services/default_documents.py`，将本地 UTF-8 Markdown 保存到数据库。相同来源地址重复导入时返回已有记录，不覆盖内容。
- 新增 `backend/tests/test_default_documents.py`。在 backend 下运行 `uv run python -m unittest discover -s tests`，17 项测试通过。
- 尚未提供命令行入口、远程地址下载和向量化；并发导入的去重尚未由数据库唯一约束保证。

### 多格式解析开发记录

- 新增 `backend/app/services/document_parser.py`，统一返回带页码或工作表名称的文本片段。
- 支持 UTF-8 Markdown、TXT、PDF 文本、DOCX、XLSX，以及 PNG、JPEG、WebP 图片 OCR。DOC、XLS 通过 LibreOffice 的 `soffice` 命令转换后解析。
- `pyproject.toml` 和 `uv.lock` 增加解析依赖。图片 OCR 需要系统安装 Tesseract 和中文简体、英文语言包。旧版 Office 转换需要 `soffice` 在 PATH 中。
- PDF 扫描件目前不会自动 OCR，Excel 公式读取缓存值。解析结果尚未接入上传接口或向量索引。
- 新增 `backend/tests/test_document_parser.py`。运行 `uv run python -m unittest discover -s tests`，20 项测试通过。OCR 使用模拟结果，未验证本机 Tesseract 和 LibreOffice。

### 文档索引开发记录

- 新增 `backend/app/services/document_index.py`，按 400/80 切片，记录文档 ID、位置和来源，并使用固定片段 ID 写入 Chroma。
- 新增 `backend/app/services/vector_store.py` 和环境配置模板项，使用 Ollama BGE-M3 创建向量存储。
- 新增 `backend/app/services/ingestion.py`，串联数据库保存与索引。索引失败时保留原文，异常包含文档 ID，便于后续重试。
- 新增索引及入库测试。运行 `uv run python -m unittest discover -s tests`，23 项通过。向量存储使用模拟对象，尚未验证真实 Ollama 和 Chroma。
- 下一步接入文档上传及导入接口、检索和页面。当前入库与索引不是跨存储原子事务，尚无持久化索引状态。

### 文档管理页面与接口

- 新增 `backend/app/api/documents.py` 并在应用中注册，提供上传索引、上传列表、默认文档列表、下载和查阅历史接口。
- 新增 `frontend/src/views/DocumentsView.vue`，在账户中心提供文档管理入口，并更新前端路由。
- 上传大小上限暂设为 20 MB。索引失败会保留原文，当前页面尚无重试按钮。
- 新增 `backend/tests/test_document_api.py`。后端 24 项测试通过，前端 3 项测试及生产构建通过。接口测试使用 SQLite，未验证真实上传到 Ollama、Chroma 的全流程。
- 下一步完善索引状态与重试、默认文档导入入口，以及检索问答。

### 索引状态与重试

- 文档模型新增 `index_status` 和 `chunk_count`。执行 `migrations/004_document_index_status.sql` 为已有数据库增加字段，旧记录默认待索引。
- 入库服务记录处理、成功和失败状态。新增上传文档重试接口 `POST /api/documents/{id}/retry`。
- 文档管理页面显示状态和片段数，支持重试待索引及失败的上传文档。
- 后端 25 项测试通过，前端构建通过。实际 PostgreSQL 迁移及 Ollama 索引仍需集成验证。进程中断可能留下处理中状态，尚未实现后台恢复。

### RAG 问答与会话页面

- 新增 `backend/app/services/rag.py`，使用 Chroma 检索最多 3 个片段，通过 LangGraph 调用 DeepSeek 生成带来源编号的回答。
- 新增 `backend/app/api/chat.py`，提供会话创建、列表、消息查询和问答接口。问答成功后将双方消息写入数据库。
- 新增 `frontend/src/views/ChatView.vue`，账户中心可进入知识库问答页面。
- 在 backend 的 `.env` 配置 `DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL`，确保 Ollama 和已索引文档可用。访问 `/chat` 创建会话并提问。
- 后端 26 项测试、前端 3 项测试和构建通过。模型和向量检索测试使用模拟对象，尚未验证真实服务调用。
- 当前会话上下文从聊天消息表读取。LangGraph PostgreSQL Checkpoint 尚未接入此问答流程，来源信息目前只在本次回答中展示，刷新后不保留。

### 检查点与来源持久化

- 问答图使用会话 UUID 作为 thread_id，连接 PostgreSQL Checkpoint。旧会话首次调用时从消息表加载历史。
- 聊天消息新增 sources 字段，历史接口和页面可展示已保存的来源。
- 对已有数据库执行 `psql -f migrations/005_message_sources.sql`，随后在 backend 下运行 `uv run python -m app.init_checkpoints` 初始化检查点表。
- 运行 `uv run python -m unittest discover -s tests`，27 项测试通过。检查点连续对话使用内存实现验证，尚未进行真实 PostgreSQL 联调。
- 检查点写入和聊天表提交各自执行，数据库提交失败时可能出现历史不一致，后续需要恢复与并发处理。

### 会话删除与操作记录

- 会话创建和删除时写入 `session_events`，记录用户、会话 ID、标题、操作及时间。删除采用软删除，历史操作记录保留。
- 新增删除会话接口和 `GET /api/chat/events`，页面支持创建多个会话、删除当前会话和查看个人操作记录。
- 执行 `psql -f migrations/006_session_events.sql`。迁移会为已有会话补充创建记录，历史删除记录无法追溯。
- 修改会话模型、服务、聊天接口和 `frontend/src/views/ChatView.vue`，新增迁移并扩展会话测试。
- 后端 28 项测试通过，前端构建通过。真实 PostgreSQL 迁移尚未验证。软删除保留聊天内容和检查点。

### 会话恢复与并发写入

- 修改 `backend/app/services/rag.py`，每次问答使用已提交聊天记录重建图状态，避免上次检查点成功而聊天表提交失败时重复带入未提交消息。
- 修改 `backend/app/api/chat.py`，问答期间锁定对应会话行，PostgreSQL 下同一会话的并发请求会顺序处理。模型调用期间会持有数据库事务和连接。
- 扩展 `backend/tests/test_rag.py`，覆盖连续问答和丢弃未提交检查点内容。
- 后端 29 项测试通过。尚未使用真实 PostgreSQL 验证锁等待、超时和故障恢复。

### 聊天接口集成测试

- 新增 backend/tests/test_chat_api.py，覆盖会话创建、连续问答、历史来源、删除和操作记录。
- 消息主键增加 SQLite 兼容映射，PostgreSQL 仍使用 bigint。
- 运行 uv run python -m unittest discover -s tests，30 项测试通过。测试使用 SQLite、内存检查点和模拟模型，真实外部服务尚未验证。

### 功能核对与补充

- 已补充会话改名、上传文档删除及默认文档导入命令。文档删除保留数据库原文与查阅记录，并删除向量。
- 新增迁移 007_document_deletion.sql 和 docs/RUNNING.md 启动测试说明。
- 后端 31 项测试通过，前端 3 项测试和构建通过。真实外部服务联调尚未完成。
- 尚未实现 SSE、工具调用过程展示、多知识库切换、Docker 部署和多实例运行。Redis 检索缓存、请求限流及独立并发控制也尚未实现。
- 默认菜谱文件在项目根目录和 backend/output 指定位置均未找到，需提供实际文件后导入。

### QQ 邮箱验证码发送

- 新增 `backend/app/services/mail.py`，使用 Python 标准库发送注册和登录验证码邮件。默认通过 `QQ_SMTP_PORT=465` 使用 SMTP SSL，其他端口使用 STARTTLS。
- 配置新增 `QQ_EMAIL`、`QQ_EMAIL_AUTH_CODE`、`QQ_SMTP_HOST`、`QQ_SMTP_PORT`，均已加入 `backend/.env.example`。授权码只从环境变量读取，不写入代码或接口响应。
- 注册验证码发送到规范化后的用户输入邮箱；登录服务查询账号后返回用户绑定邮箱作为内部收件地址。手机号登录也发送到绑定邮箱。
- 获取验证码接口现在只返回发送提示和有效秒数，不再返回 `code`。前端显示查收邮件提示和有效倒计时，邮件请求超时时间调整为 20 秒。
- SMTP 连接、鉴权和发送异常统一转换为 502“验证码邮件发送失败，请稍后重试”，不向客户端暴露 SMTP 异常或授权码。
- 新增 `backend/tests/test_mail.py` 并扩展认证接口测试，覆盖 SSL、STARTTLS、邮件内容、注册收件人、邮箱及手机号登录的绑定收件人、发送失败和响应不包含验证码。
- 后端全量 35 项测试通过，前端 3 项测试和生产构建通过。实际 `.env` 中四项 QQ SMTP 配置加载成功；自动测试使用模拟 SMTP，未向真实邮箱发送测试邮件。

### 数据库结构补齐与接口恢复

- 针对 `/api/chat/events` 的 `relation "session_events" does not exist`，对照全部 ORM 模型检查实际 PostgreSQL，确认 `004` 至 `007` 迁移均未执行，Checkpoint 表也未初始化。
- 已依次执行 `004_document_index_status.sql`、`005_message_sources.sql`、`006_session_events.sql`、`007_document_deletion.sql`，补齐文档索引状态与删除字段、消息来源、会话软删除和会话事件表。迁移为已有会话补写了创建事件，未删除业务数据。
- 已运行 `uv run python -m app.init_checkpoints`，建立 `checkpoints`、`checkpoint_blobs`、`checkpoint_writes` 和 `checkpoint_migrations` 表。
- 使用实际 PostgreSQL 和短期访问令牌验证 `/ready`、`/api/auth/me`、会话事件、会话列表、文档默认列表、上传列表及查阅历史，全部返回 200。正在运行的后端 `/ready` 同样返回 200。
- 后端全量 37 项测试通过。新增的就绪检查可在迁移不完整时通过 `/ready` 返回 503，业务接口仍应先完成迁移再使用。

### Web 布局与空状态

- 新增固定头部、分级左侧导航和内容区，加入个人信息设置只读页面。登录注册页保持独立布局。
- 文档上传、默认文档、查阅记录及会话列表为空时显示空状态。
- 用户提供的报错为 session_events 表不存在，需执行尚未执行的 006_session_events.sql 迁移。缺表不会被当作空记录。
- 个人信息修改与验证码流程尚未实现。前端 3 项测试和生产构建通过。

### 列表页面与问答布局

- 文档上传、默认文档和查阅记录分别使用 /documents/uploads、/documents/defaults、/documents/history。
- 会话操作记录独立为 /chat/events；问答页改为会话侧栏、消息区和底部输入框。
- 查阅记录接口补充文档名称和删除状态。
- 后端 35 项测试、前端 3 项测试和生产构建通过。

### 列表搜索

- 新增可配置 SearchBar.vue，支持关键词、下拉筛选、搜索、重置及扩展操作插槽。
- 上传文档、默认文档支持文件名和索引状态筛选；查阅记录支持文档名；会话操作记录支持标题和操作类型。
- 后端列表接口支持对应查询参数。后端 35 项测试、前端 3 项测试及生产构建通过。

### 数据库可用性诊断

- 实际 PostgreSQL 连接测试在 localhost:5432 超时，无法核对现有业务表。
- 新增 /ready 检查数据库连接及业务表字段，连接不可用或迁移未完成时返回 503。
- PostgreSQL 连接超时设为 5 秒，数据库连接异常返回 503。
- 后端 37 项测试通过，包含数据库不可用和缺表场景。实际业务接口仍需数据库恢复后联调。

### REST 业务接口调整

- 文档上传改为 POST /api/documents，索引重建改为 PUT /api/documents/{id}/index。
- 问答提交改为 POST /api/chat/sessions/{id}/messages，与消息列表使用同一资源路径。创建返回 201。
- 已同步前端调用和测试。认证相关接口未修改。
- 后端 37 项测试、前端 3 项测试及构建通过。旧的上传、重试和问答路径不再提供。

### REST 接口统一

- 验证码创建改为 POST /api/auth/verification-codes 并返回 201；用户注册改为 POST /api/users，当前用户查询改为 GET /api/users/me。
- 登录改为 POST /api/auth/sessions 并返回 201；刷新改为 PATCH /api/auth/sessions/current；退出改为 DELETE /api/auth/sessions/current 并返回 204。
- 删除聊天会话和上传文档统一返回无响应体的 204。新增 backend/app/api/users.py 分离用户资源，认证服务与数据库逻辑保持不变。
- 前端注册、登录、当前用户、刷新和退出调用已同步；退出请求通过 Axios DELETE 的 data 配置提交刷新令牌。
- 旧的注册、登录、刷新、退出和当前用户动作路径不再提供。文档子集合、会话事件及健康探针保留原有资源或运维语义。
- 后端 37 项测试、前端 3 项测试及生产构建通过；OpenAPI 路由核对和 git diff --check 通过。

### 接口登录校验完善

- 全量核对用户、文档、会话和消息接口，16 个登录后路由均通过 get_current_user 验证 Bearer 访问令牌；未提供令牌时返回 401“未登录”，无效或过期令牌返回 401。
- 补齐退出登录接口的访问令牌校验，前端退出请求不再设置 skipAuth，访问令牌过期时可沿用拦截器刷新后重试。
- 注册、注册及登录验证码、登录和刷新令牌保留为认证入口，不依赖已有登录状态；/health 和 /ready 保持为公开运维探针。
- 新增覆盖全部登录后路由的无令牌接口测试，并核对 OpenAPI 的 Bearer 安全声明。后端 38 项测试、前端 3 项测试及生产构建通过。

### 个人资料编辑

- 用户模型新增昵称、爱好、出生日期、个人介绍和私有头像字段，新增 migrations/008_user_profiles.sql；已在当前 PostgreSQL 应用迁移，未修改现有用户数据。
- 新增 PUT /api/users/me 修改邮箱、手机号和资料，保持邮箱及手机号唯一并复用格式校验；新增 PUT /api/users/me/password，验证当前密码后使用 Argon2id 保存新密码。
- 新增头像上传、读取和删除接口。仅支持有效的 JPEG、PNG、WebP，文件最大 2 MB、尺寸最大 4096 × 4096；头像保存在 PostgreSQL，读取接口要求登录并返回 private, no-store。
- 新增 backend/app/services/users.py 和 frontend/src/api/users.js，个人信息页面支持基本资料编辑、头像预览上传移除及密码修改，保存后同步 Pinia 用户状态。
- /ready 增加用户资料字段检查。后端 42 项测试、前端 3 项测试及生产构建通过；真实 PostgreSQL 的 /ready 和 GET /api/users/me 均返回 200，资料响应字段检查通过。

### 接口日志

- 新增统一请求日志中间件，输出路由、方法、状态、耗时和 JSON 返回摘要。
- 日志输出至终端及 backend/logs/api.log，按大小轮转。返回摘要不包含个人信息、令牌、聊天正文和文件内容。
- 新增日志测试，44 项后端测试通过。使用说明见 docs/LOGGING.md。

### 用户操作统计与分析报告

- 新增 activity_events 表和迁移 008_activity_events.sql。记录用户、页面、操作类型及时间。
- Web 在设置中的操作分析页提供统计开关，默认关闭。启用后记录工作区页面访问及按钮操作，不采集输入内容。
- 用户可选择最多 90 天的时间范围，调用报告接口将次数汇总交给模型，下载 UTF-8 文本报告。
- 后端 45 项测试、前端 3 项测试和构建通过。报告使用模拟模型测试，真实模型联调尚未验证。

### 账户统计与顶部用户信息

- 账户中心改为账户统计，使用 ECharts 展示页面停留时长和模型输入、输出 Token。
- 工作区记录可见页面时长，按分钟发送；统计开关沿用操作分析设置。模型用量取模型返回的 usage_metadata。
- 顶部显示头像、昵称或邮箱及退出按钮。
- 新增迁移 009_account_statistics.sql。后端 45 项测试、前端 3 项测试和构建通过。真实模型用量和浏览器长时间统计尚未联调。

### 账户统计联调

- 实测 /health 返回 200，/ready 返回 503，PostgreSQL 连接仍不可用。Ollama 本地服务未响应。
- 扩展聊天接口集成测试，验证模型返回的输入输出 Token 累计到统计接口。
- 账户统计页面补充无数据、加载失败状态和卸载时资源清理。
- 45 项后端测试、3 项前端测试及构建通过。真实数据库、模型服务和浏览器联调仍待服务恢复。

### 活动统计接口修复

- 针对 GET /api/activity/statistics 的 ProgrammingError 和 500，核对真实 PostgreSQL 后确认 activity_events、model_usage 均未创建；已依次执行 008_activity_events.sql 和 009_account_statistics.sql。
- 统计接口新增明确响应模型，页面时长按累计值降序、页面路径排序，空时长和空 Token 汇总稳定返回 0，数值统一为整数。
- 新增空数据、同页多次时长汇总、空时长、Token 累加及跨用户隔离测试，并将活动事件、统计和报告接口纳入未登录 401 检查。
- 后端 46 项测试、前端 3 项测试及生产构建通过。真实数据库 /ready 和 GET /api/activity/statistics 均恢复为 200，响应结构检查通过。

### 页面进出上报与统一时间筛选

- 原先仅上报 page_view 和分段时长。现新增 page_enter、page_leave，覆盖路由切换、页面可见性变化及 pagehide。上报仅在操作统计开启时生效。
- 账户统计及上传、默认文档、查阅和会话操作列表共用时间快捷选项，默认当天。
- 一周为含当天的最近七天，当月为本月，半年为含本月的最近六个自然月。按浏览器本地日期转换为带时区的查询边界。
- 后端按开始时间含、结束时间不含过滤。46 项后端测试、4 项前端测试和构建通过。浏览器关闭时的上报为尽力发送，仍需真实浏览器联调。

### Docker Compose 部署

- 新增 compose.yaml、前后端 Dockerfile、Nginx 配置及构建忽略文件。
- 编排 PostgreSQL、Redis、Ollama、模型下载、Checkpoint 初始化和前后端服务。数据使用命名卷。
- 新增 .env.docker.example 和 docs/DOCKER.md，README 增加部署入口。
- Compose 配置校验通过

### SerpApi 联网搜索

- 新增联网搜索服务，读取 SERP_API_KEY，获取 Google 自然搜索结果摘要及链接。
- 问答页可主动开启联网搜索，结果与本地知识片段共同用于回答，来源链接保存在消息记录中。
- 更新环境模板、Docker 配置和 README。后端 48 项测试、前端 4 项测试及构建通过。真实 SerpApi 调用尚未验证。

### 前端视觉重构

- 采用浅灰背景、蓝色强调色、系统字体、圆角和留白，统一导航、表单、表格和卡片。
- 重构响应式导航、问答消息区与输入框、文档上传区及登录页面视觉。
- 新增 UiIcon.vue 和 design.css。前端 4 项测试和生产构建通过，尚未进行浏览器视觉验收。

### 问答流式交互

- 新增 POST /api/chat/sessions/{id}/messages/stream，使用 SSE 返回来源、增量、完成或错误事件。
- 前端发送后立即显示问题和回答占位，逐段更新内容并滚动到末尾。
- 完成后保存聊天记录与来源，失败时显示未完成提示。Nginx 关闭代理缓冲以支持流式传输。
- 后端 49 项测试、前端 5 项测试和构建通过。使用模拟模型验证流式分片，真实模型及浏览器联调仍待验证。

### 图片上传与 OCR 修复

- 支持通过 TESSERACT_CMD 和 OCR_LANGUAGES 配置图片文字识别，自动探测常见 Windows 安装路径。
- 上传和重试索引时返回可读的 OCR 错误，上传页面展示错误详情。
- 补充 OCR 测试及 docs/OCR.md。后端 50 项测试、前端 5 项测试及构建通过。
- 本机 Tesseract 可执行文件已存在，目前仅检测到 eng、osd，中文识别仍需安装 chi_sim 或调整语言配置。

### OCR 部署可移植性

- 移除后端对 Windows 固定安装路径的探测，默认使用运行环境的 PATH。
- 推荐使用内置 Tesseract 和中英文语言包的 Docker 镜像，宿主机无需安装 OCR。
- 保留直接运行时的可选 TESSERACT_CMD 配置，并增加路径解析测试。

### 索引重试错误诊断

- 重试失败时前端显示服务端错误详情，后端记录索引异常堆栈和文档 ID。
- 无可索引文本时返回明确提示。

### 上传文档预览

- 上传列表新增预览对话框。图片和 PDF 在浏览器内显示，Word、Excel、Markdown 和文本展示提取文本。
- 新增 GET /api/documents/{id}/preview，复用文档归属校验并记录查阅。
- 旧版 DOC、XLS 文本预览依赖 LibreOffice。文档相关 12 项测试、前端 5 项测试及构建通过。

### 忘记密码

- 登录页新增忘记密码对话框，支持通过邮箱或手机号定位账号，完成新密码、确认密码和验证码校验；重置成功后回填账号并清空旧登录密码。
- 验证码接口新增 reset_password 用途，验证码发送到账号绑定邮箱。账号不存在时返回相同提示且不发送邮件，避免通过响应判断账号是否注册。
- 新增 POST /api/auth/password-resets，复用五分钟有效期、最多五次错误和单次使用机制，使用 Argon2id 保存新密码。弱密码校验不会消耗验证码，登录验证码不能用于重置密码。
- 新增 PasswordResetDialog.vue、重置邮件文案及接口测试，更新前端和运行文档，无需数据库迁移。
- 后端 57 项测试、前端 5 项测试及生产构建通过。测试使用模拟邮件和内存数据库，未向真实邮箱发送测试邮件；构建仅有已有的大包体积提示。

### 多提供商模型设置与分模型统计

- 新增 /settings/models 页面，支持 DeepSeek、OpenAI、Gemini 提供商及模型选择，按用户保存偏好、更新或清除 API Key，并可恢复项目默认 DeepSeek。
- 新增 GET、PUT、DELETE /api/users/me/model-settings 及独立凭据删除接口。新增 user_model_preferences 和 user_model_credentials 表；API Key 使用由 JWT_SECRET 派生的 Fernet 密钥加密保存，接口仅返回掩码，用户之间凭据隔离。
- 新增统一模型工厂，问答、流式问答和操作分析报告均读取当前用户配置。未保存偏好时完全回退到项目 DEEPSEEK_API_KEY 和 DEEPSEEK_MODEL，显式选择 DeepSeek 时也可使用项目凭据。
- model_usage 新增 provider、model 字段，统计接口保留总输入输出 Token 并增加每个模型的输入、输出和总 Token，账户统计页新增分模型明细表。
- 新增 langchain-openai、langchain-google-genai 和 cryptography 依赖及 010_model_settings.sql；当前 PostgreSQL 已应用该迁移，/ready 返回 200，既有用量记录默认归为 deepseek-chat。
- 后端 66 项测试、前端 5 项测试及生产构建通过，三家模型客户端均通过实际构造检查。测试使用模拟模型响应，未调用真实第三方模型或消耗用户 API Key。

### 语音输入

- 问答页支持麦克风录音、停止上传和转写文字回填。
- 新增录音表迁移和转写接口，使用兼容 OpenAI 的音频转写服务。
- 新增语音接口测试，前端构建及 5 项测试通过。真实语音服务及浏览器麦克风尚待联调。

### 语音输入兼容提示

- 浏览器不支持直接录音时，语音输入按钮打开音频文件选择器。
- 新增上传音频入口，复用服务端转写流程。前端构建通过。

### 语音上传故障处理

- 已对当前配置的 PostgreSQL 执行 011 迁移，创建录音表及索引。
- 扩展 MP3、MPEG、MPGA、FLAC 文件扩展名支持，增加录音表就绪检查。
- 语音接口模拟测试通过。当前未配置语音转写 URL，真实转写需配置服务。

### sherpa-onnx 本地语音识别

- 使用 SenseVoice INT8 模型进行本地推理，移除外部转写接口配置。
- FFmpeg 解码浏览器录音和音频文件，Docker 挂载模型目录。
- 模型文件需单独下载，部署步骤见 docs/VOICE.md。

### 聊天语音消息

- 语音转写后直接发起问答，聊天消息关联录音，支持播放和展开转写。
- 新增 012 迁移，已在当前数据库执行。聊天测试及前端构建通过。

### 项目文档同步

- 更新 README、项目设计、运行与 Docker 指南中的语音问答说明。
- 语音指南补充 INT8 模型下载、目录挂载及 011、012 迁移步骤。

### React Native 客户端

- 新增 mobile 目录，使用 Expo、TypeScript、原生组件及 SF Symbols。
- 接入账户、问答、语音、文档、统计与设置接口。
- TypeScript 检查、流式解析测试及 iOS Metro 导出通过。真机视觉和录音联调待验收。

### Web 日期时间范围选择

- 通用时间筛选改用 Element Plus DatePicker 的 datetimerange。
- 保留当天、一周、当月、半年快捷项，支持自定义起止日期时间。
- 列表和账户统计统一传递 ISO 时间边界。前端 6 项测试及构建通过。

### 对话上下文压缩

- 新增历史摘要、最近消息窗口和失败回退，普通及流式问答共用。
- 保留 PostgreSQL 原始消息，摘要调用计入模型用量。
- 支持环境变量与 Docker 配置，使用说明见 CONTEXT_COMPRESSION.md。
- 后端 73 项测试通过，真实模型摘要效果与延迟尚待联调。

### 环境配置注释

- 为后端实际 .env、后端模板、Docker 模板及移动端环境配置补充中文变量说明。
- 补齐实际后端 .env 的上下文压缩配置，保留已有配置值。

### 后端使用文档

- 完善 backend/README.md，补充本地启动、迁移、模型配置、文档导入及测试说明。

### 本地数据库初始化

- 创建配置的业务数据库，按顺序执行全部 SQL 迁移并初始化 LangGraph Checkpoint。

### Web 时间筛选清除

- 共用时间选择器支持清空，清空后文档、会话操作记录和账户统计查询不限制时间。
- 保留默认当天和时间范围有效性校验。

### REST 资源路径统一

- 合并文档列表，通过 source 查询参数区分来源。
- 查阅记录和会话操作记录使用独立资源路径，同步 Web 和移动端调用。
- 保留流式问答、索引重建和运维接口路径。

### Web 事件浏览器指纹

- 启用页面统计后，事件附带浏览器标识哈希，使用浏览器标识、语言、时区和屏幕尺寸生成。
- 浏览器不支持 Web Crypto 时仍上报事件。部署需执行 013_browser_fingerprint.sql。
- Web 事件增加操作系统和设备类型，部署需执行 014_activity_device_info.sql。
- 已在当前 PostgreSQL 执行 014 和 013，确认 os、device、browser_fingerprint 字段存在。

### 图片放大预览

- Web 头像和文档图片使用 Element Plus Image 预览。
- React Native 头像和文档图片使用共享查看器，支持缩放和关闭。

### Web 与 React Native 多语言

- 支持简体中文、繁体中文、英文和日文，默认简体中文。
- 登录页和登录后均可切换语言。Web 使用本地存储，移动端使用 Secure Store 保存选择。
- 共享文案位于 shared/i18n/messages.json。新增界面文案时同步补充翻译。
- 用户内容及服务端返回的未收录消息保持原样。
- 修复登录后 Web 固定顶栏遮挡语言入口，登录页、业务顶栏及预览和重置对话框均提供切换。
- 移动端使用安全区域内的语言按钮及分页选择界面，预览页面也可切换。按钮和选项支持换行，避免长文本挤出屏幕。

### API 时间格式

- 会话、消息、文档及查阅记录的时间统一输出 UTC ISO 8601 毫秒格式，例如 `2026-12-27T04:30:45.123Z`。
- 无时区时间按 UTC 处理。生日保留日期格式，数据库时间类型保持不变。

### 日志环境区分

- 支持 ENVIRONMENT 控制项目日志级别，补充模板、Compose 配置及测试。
