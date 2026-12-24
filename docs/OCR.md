# 图片文字识别

图片导入使用 Tesseract OCR 提取文字。照片中没有可识别文字时无法建立文本索引。

## 推荐使用 Docker

后端镜像在构建时安装 Tesseract、英文及简体中文语言包。宿主机无需安装 OCR 程序，也无需配置 Windows 路径。镜像内通过 PATH 查找可执行文件。

在项目根目录按 README 配置 .env.docker 后执行

```powershell
docker compose --env-file .env.docker up -d --build
docker compose --env-file .env.docker exec backend tesseract --list-langs
```

语言列表应包含 eng 和 chi_sim。容器随镜像提供运行环境，部署到其他机器时可重新构建镜像或使用已发布的兼容镜像。

## 直接在宿主机运行后端

此方式需要本机安装 Tesseract 并将其加入 PATH。也可在 backend/.env 中显式设置可选路径

```dotenv
TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe
OCR_LANGUAGES=chi_sim+eng
```

仅识别英文时可将 OCR_LANGUAGES 设为 eng。修改配置后重启后端。上传失败后可在上传列表重试索引。
