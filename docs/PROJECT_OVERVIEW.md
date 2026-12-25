# RAG Agent 项目说明

## 1. 项目目标

开发一个前后端分离、支持多用户和持久化会话的 RAG Agent 智能知识库系统。

项目采用 Python FastAPI 提供后端接口，Vue 3 实现前端页面。采用模块化设计，方便后续增加知识库管理、流式输出和多 Agent 功能。

## 2. 技术选型

### 后端

- Python
- FastAPI
- LangChain
- LangGraph
- DeepSeek API
- Ollama
- BGE-M3 Embedding
- Chroma
- PostgreSQL
- Redis

### 前端

- Vue 3
- Vite
- JavaScript
- Element Plus
- Pinia
- Vue Router
- Axios

## 3. 系统架构

Vue 3 前端通过 HTTP API 与 FastAPI 后端通信。

FastAPI 负责用户认证、会话管理、聊天接口、Agent 调度和知识库检索。

LangGraph 负责 Agent 执行和会话上下文管理。

前端不得直接访问数据库或模型服务。

## 4. 数据存储规划

### PostgreSQL（5432）

负责持久化存储：

- 用户信息
- 会话信息
- 聊天消息
- LangGraph Checkpoint
- 知识库文档元数据
- 文档原文、查阅记录、语音录音及转写结果

### Redis（6379）

负责临时数据和缓存：

- 知识库检索结果缓存
- 请求限流
- 会话并发控制
- 临时状态

Redis 不作为聊天记录的唯一存储。

### Chroma

负责知识库向量存储和相似度检索。

使用 Ollama 的 BGE-M3 模型进行文本向量化。

## 5. 会话管理

每个用户可以创建多个聊天会话。

每个会话具有独立的 UUID，并使用该 UUID 作为 LangGraph thread_id。

后端必须验证会话所属用户，防止不同用户访问彼此的聊天记录。

聊天记录和 LangGraph Checkpoint 分别持久化到 PostgreSQL。

语音输入通过浏览器录音或文件上传提交到后端。FFmpeg 将音频解码为单声道 16 kHz 数据，sherpa-onnx SenseVoice 在本地转写。聊天消息关联录音，历史会话可播放音频并查看转写。转写文本进入常规 RAG 问答流程，回答通过 SSE 输出。部署和模型准备见 [语音指南](VOICE.md)。

## 6. 初始知识库

使用现有 Markdown 菜谱文档：

output/laofangu_50_meat_dishes_2.md

使用 RecursiveCharacterTextSplitter 切分文档：

- chunk_size：400
- chunk_overlap：80

使用 BGE-M3 生成向量，存入 Chroma。

检索时默认返回 3 个相关文档片段。

## 7. 开发阶段

### 第一阶段：基础前后端分离

- FastAPI 接口服务
- Vue 3 前端项目
- 用户注册与登录
- 创建聊天会话
- 历史会话列表
- RAG Agent 问答
- PostgreSQL 聊天记录持久化
- LangGraph Checkpoint 持久化

### 第二阶段：会话管理

- 删除会话
- 修改会话标题
- 完善多用户隔离
- Redis 缓存
- 会话并发控制
- 异常处理

### 第三阶段：知识库管理

- 文档上传
- PDF、Word、Markdown 解析
- 文档切片与向量化
- 文档删除
- 知识库管理页面
- 检索来源展示

### 第四阶段：功能增强

- SSE 流式输出
- Agent 工具调用过程展示
- 多知识库切换
- Docker 部署
- 多实例运行

## 8. 当前开发原则

项目按阶段逐步实现，每个阶段完成后应能够独立运行和测试。

优先保证功能正确、结构清晰、便于学习和维护。

暂时不引入不必要的复杂架构。

不再使用 Streamlit，所有页面展示由 Vue 3 负责。

实际开发进度以项目代码和 DEVELOPMENT_PLAN.md 为准。
