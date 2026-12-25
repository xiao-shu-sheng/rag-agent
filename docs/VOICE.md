# 本地语音识别

问答页支持麦克风录音和音频文件上传。录音保存至 PostgreSQL，服务端通过 sherpa-onnx SenseVoice 离线转写，文字回填输入框。音频不会发送到外部识别服务。

## 准备模型

从 [sherpa-onnx 官方模型文档](https://k2-fsa.github.io/sherpa/onnx/sense-voice/export.html) 获取 SenseVoice 模型。以下为 PowerShell 示例，下载包包含完整模型，体积约 1.1 GB。

```powershell
Invoke-WebRequest -Uri "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17.tar.bz2" -OutFile sense-voice.tar.bz2
tar -xf sense-voice.tar.bz2
New-Item -ItemType Directory -Force models/sense-voice
Copy-Item sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/model.int8.onnx, sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tokens.txt models/sense-voice/
```

上述命令在项目根目录执行。模型目录被 Git 忽略，请在部署机器单独准备。

## Docker

根目录 models/sense-voice 下应包含 model.int8.onnx 和 tokens.txt。镜像包含 FFmpeg，Compose 只读挂载模型目录。

```powershell
docker compose --env-file .env.docker up -d --build
```

## 本地后端

安装 FFmpeg 并加入 PATH。在 backend/.env 设置模型的绝对路径，例如

```dotenv
SHERPA_MODEL_DIR=C:/learn/rag-agent/models/sense-voice
SHERPA_NUM_THREADS=2
FFMPEG_CMD=ffmpeg
```

已有数据库执行一次 migrations/011_voice_recordings.sql。启动后端后在问答页测试。浏览器录音需要 HTTPS 或 localhost。单次录音上限 10 MB、5 分钟。

## 聊天消息

录音停止或上传音频后，服务端转写并使用文本生成回答。聊天中保留音频消息，可播放并展开查看转写。历史会话也可播放。已有数据库需要执行 migrations/012_message_voice.sql。
