import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services.speech import SpeechError, transcribe


class SpeechTests(unittest.TestCase):
    def test_decode_with_local_recognizer(self):
        stream = SimpleNamespace(accept_waveform=lambda rate, samples: self.assertEqual(rate, 16000),
                                 result=SimpleNamespace(text="你好"))
        recognizer = SimpleNamespace(create_stream=lambda: stream, decode_stream=lambda s: None)
        with patch("app.services.speech.subprocess.run",
                   return_value=SimpleNamespace(stdout=b"\x00\x00\x00\x00")), \
             patch("app.services.speech.get_recognizer", return_value=recognizer):
            self.assertEqual(transcribe(b"audio"), "你好")

    def test_missing_ffmpeg(self):
        with patch("app.services.speech.subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaises(SpeechError) as error:
                transcribe(b"audio")
            self.assertEqual(error.exception.status, 503)
