# 本地启动与测试

## 准备

安装 Python 3.12.10 或更新版本、uv、Node.js、PostgreSQL、Redis 和 Ollama。图片识别需要 Tesseract 及语言包，旧版 DOC/XLS 转换需要 LibreOffice。

在项目根目录打开 PowerShell。

```powershell
Set-Location backend
if (!(Test-Path .env)) { Copy-Item .env.example .env }
uv sync
```

根据本机环境编辑 `.env`，填写数据库连接、Redis 地址、模型服务地址、DeepSeek API Key 和 QQ SMTP 配置。已有 `.env` 时保留原文件。

注册、登录和忘记密码验证码通过 QQ 邮箱发送。`QQ_EMAIL` 是发件邮箱，`QQ_EMAIL_AUTH_CODE` 是 QQ 邮箱开启 SMTP 服务后生成的授权码，不是 QQ 密码；`QQ_SMTP_HOST` 通常为 `smtp.qq.com`，`QQ_SMTP_PORT` 通常为 `465`。请勿提交真实 `.env`。

启动 PostgreSQL、Redis 和 Ollama，准备 BGE-M3 模型。

```powershell
ollama pull bge-m3
```

## 数据库

先创建空的业务数据库。以下命令中的用户名和数据库名替换为本机值。对新库按顺序执行，已有库只执行尚未执行的脚本。

```powershell
Get-ChildItem migrations/*.sql | Sort-Object Name | ForEach-Object {
    psql -h localhost -U postgres -d rag_agent -v ON_ERROR_STOP=1 -f $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "迁移失败" }
}
uv run python -m app.init_checkpoints
```

psql 的连接参数需指向与 `.env` 相同的数据库。脚本没有自动迁移版本记录，切勿对已有库重复执行全部脚本。

## 启动

在 backend 目录运行

```powershell
uv run uvicorn app.main:app --reload
```

另开终端，在项目根目录运行

```powershell
Set-Location frontend
npm ci
npm run dev
```

打开 http://localhost:5173 。在账户中心进入文档管理或知识库问答。后端存活接口为 http://localhost:8000/health ，数据库与迁移就绪接口为 http://localhost:8000/ready 。如果 `/ready` 返回 503，应先检查数据库连接和未执行的迁移，再使用业务接口。

## 导入默认文档

在 backend 目录运行，路径替换为现有文件的实际位置。

```powershell
uv run python -m app.import_document "C:\path\to\recipe.md"
```

相同绝对路径再次导入会使用数据库中的原文重新索引。源文件更新后暂需作为新文档导入。

## 测试

在 backend 目录运行

```powershell
uv run python -m unittest discover -s tests
```

在 frontend 目录运行

```powershell
npm test
npm run build
```

手工联调可上传 Markdown，等待索引完成，再创建会话提问。检查回答来源、刷新后的历史、会话改名和删除记录。自动测试主要使用模拟模型和 SQLite，真实服务需按上述步骤单独验证。
