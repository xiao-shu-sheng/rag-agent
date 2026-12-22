# 日志

启动 FastAPI 后，日志输出到终端和 `backend/logs/api.log`。文件达到 5 MB 时轮转，保留 5 份备份。日志目录已加入 Git 忽略规则。

每次 HTTP 请求记录方法、路由模板、状态码、耗时及 JSON 返回摘要。摘要保留状态、时间、数量等字段，列表最多展示前三项摘要。文件下载、聊天正文、个人资料和令牌不会作为返回内容写入。

查看实时日志

```powershell
Get-Content backend/logs/api.log -Wait -Tail 50
```

业务模块可以使用 Python 标准库的 `logging.getLogger(__name__)` 记录项目日志。请勿记录密码、验证码、邮件授权码、令牌或原始文档。

当前文件轮转适合单进程开发。多进程部署应使用统一日志采集服务，避免多个进程同时轮转同一文件。
