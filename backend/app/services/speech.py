from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile
from threading import Lock

import numpy as np
from pydantic_settings import BaseSettings, SettingsConfigDict
import sherpa_onnx


class SpeechSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    sherpa_model_dir: str = "models/sense-voice"
    sherpa_num_threads: int = 2
    ffmpeg_cmd: str = "ffmpeg"


class SpeechError(RuntimeError):
    def __init__(self, message: str, status: int = 503):
        super().__init__(message)
        self.status = status


_decode_lock = Lock()


@lru_cache
def get_recognizer():
    settings = SpeechSettings()
    root = Path(settings.sherpa_model_dir)
    model, tokens = root / "model.int8.onnx", root / "tokens.txt"
    if not model.is_file() or not tokens.is_file():
        raise SpeechError("缺少 sherpa-onnx SenseVoice 模型，请检查 SHERPA_MODEL_DIR")
    try:
        return sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=str(model), tokens=str(tokens), use_itn=True,
            num_threads=settings.sherpa_num_threads,
        )
    except Exception as exc:
        raise SpeechError("sherpa-onnx 模型加载失败") from exc


def transcribe(content: bytes) -> str:
    settings = SpeechSettings()
    try:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "audio"
            source.write_bytes(content)
            result = subprocess.run(
                [settings.ffmpeg_cmd, "-nostdin", "-v", "error", "-i", str(source),
                 "-t", "301", "-f", "f32le", "-ac", "1", "-ar", "16000", "pipe:1"],
                capture_output=True, timeout=60, check=True,
            )
    except FileNotFoundError as exc:
        raise SpeechError("未找到 FFmpeg，请安装并配置 FFmpeg") from exc
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise SpeechError("音频解码失败，请检查文件格式", 400) from exc
    samples = np.frombuffer(result.stdout, dtype="<f4")
    if not samples.size or samples.size > 300 * 16000:
        raise SpeechError("音频为空或超过 5 分钟", 400)
    with _decode_lock:
        recognizer = get_recognizer()
        stream = recognizer.create_stream()
        stream.accept_waveform(16000, samples)
        recognizer.decode_stream(stream)
        return stream.result.text.strip()
