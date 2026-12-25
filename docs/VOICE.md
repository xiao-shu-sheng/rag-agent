# 本地语音识别

问答页支持麦克风录音和音频文件上传。录音保存至 PostgreSQL，服务端通过 sherpa-onnx SenseVoice 离线转写。转写文字用于生成回答，音频作为聊天消息展示。音频不会发送到外部识别服务，转写文本会用于现有问答流程。

## 准备模型

参考 [sherpa-onnx 官方模型文档](https://k2-fsa.github.io/sherpa/onnx/sense-voice/export.html) 和 [模型仓库](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17)。以下示例下载约 239 MB 的 INT8 模型及词表。

```powershell
New-Item -ItemType Directory -Force models/sense-voice
$base = "https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/6a65851692da9706cbddfac66ea9b96ebb1dee21"
Invoke-WebRequest -Uri "$base/model.int8.onnx" -OutFile models/sense-voice/model.int8.onnx
Invoke-WebRequest -Uri "$base/tokens.txt" -OutFile models/sense-voice/tokens.txt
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

录音停止或上传音频后，服务端转写并使用文本生成回答。聊天中保留音频消息，可播放并展开查看转写。历史会话也可播放。已有数据库需按顺序执行尚未运行的 migrations/011_voice_recordings.sql 和 migrations/012_message_voice.sql。
