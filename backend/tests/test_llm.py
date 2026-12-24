import unittest
from unittest.mock import patch

from pydantic import SecretStr

from app.services.llm import create_chat_model
from app.services.model_settings import ModelConfigurationError, ModelSelection


class ChatModelFactoryTests(unittest.TestCase):
    def test_provider_models_are_created_through_one_factory(self) -> None:
        with (
            patch("app.services.llm.ChatDeepSeek") as deepseek,
            patch("app.services.llm.ChatOpenAI") as openai,
            patch("app.services.llm.ChatGoogleGenerativeAI") as gemini,
        ):
            create_chat_model(ModelSelection("deepseek", "deepseek-chat", SecretStr("deepseek-key")))
            create_chat_model(ModelSelection("openai", "gpt-4o-mini", SecretStr("openai-key")))
            create_chat_model(ModelSelection("gemini", "gemini-2.5-flash", SecretStr("gemini-key")))

        self.assertEqual(deepseek.call_args.kwargs, {"model": "deepseek-chat", "api_key": "deepseek-key"})
        self.assertEqual(openai.call_args.kwargs, {"model": "gpt-4o-mini", "api_key": "openai-key"})
        self.assertEqual(
            gemini.call_args.kwargs,
            {"model": "gemini-2.5-flash", "google_api_key": "gemini-key"},
        )

    def test_missing_user_and_default_keys_have_actionable_errors(self) -> None:
        with self.assertRaises(ModelConfigurationError) as user_error:
            create_chat_model(ModelSelection("openai", "gpt-4o", None))
        self.assertEqual(user_error.exception.status_code, 400)
        with self.assertRaises(ModelConfigurationError) as default_error:
            create_chat_model(ModelSelection("deepseek", "deepseek-chat", None, is_default=True))
        self.assertEqual(default_error.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
