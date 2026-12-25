# 对话上下文压缩

普通问答和 SSE 流式问答共用历史压缩逻辑。历史字符数超过阈值时，使用当前会话选择的模型摘要较早消息，并保留最近消息。原始消息仍保存在 PostgreSQL，历史页面可完整查看。发送给 LangGraph 的消息使用摘要和最近窗口。

## 配置

在 backend/.env 或 Docker 的 .env.docker 中设置以下变量，修改后重启后端。Docker Compose 会传递这些变量。

```dotenv
CONTEXT_COMPRESSION_ENABLED=true
CONTEXT_TRIGGER_CHARS=12000
CONTEXT_RECENT_MESSAGES=6
CONTEXT_RECENT_CHARS=6000
CONTEXT_SUMMARY_CHARS=1500
CONTEXT_SUMMARY_CHUNK_CHARS=8000
CONTEXT_SUMMARY_MAX_CHARS=32000
```

- 字符数达到阈值后触发压缩。最近消息同时受条数和字符预算限制。
- 摘要按块生成，最多处理较早历史末尾指定字符数。更早内容可能被省略。
- 摘要调用会增加模型用量和首字延迟。当前每次请求重新生成摘要，没有持久化摘要缓存。
- 摘要调用失败时使用有长度限制的最近消息继续问答。
- 字符预算用于近似控制输入长度，不能保证满足模型的精确 Token 上限。检索资料和当前问题仍单独加入上下文。

设置 CONTEXT_COMPRESSION_ENABLED=false 可关闭历史压缩。
