from langchain_core.language_models.chat_models import BaseChatModel
from langchain_deepseek import ChatDeepSeek
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from app.services.model_settings import ModelConfigurationError, ModelSelection


def create_chat_model(selection: ModelSelection) -> BaseChatModel:
    api_key = selection.api_key.get_secret_value() if selection.api_key is not None else ""
    if not api_key:
        if selection.is_default:
            raise ModelConfigurationError(503, "项目默认 DeepSeek API Key 未配置")
        raise ModelConfigurationError(400, "当前模型缺少 API Key，请先在模型设置中配置")
    if selection.provider == "deepseek":
        return ChatDeepSeek(model=selection.model, api_key=api_key)
    if selection.provider == "openai":
        return ChatOpenAI(model=selection.model, api_key=api_key)
    if selection.provider == "gemini":
        return ChatGoogleGenerativeAI(model=selection.model, google_api_key=api_key)
    raise ModelConfigurationError(400, "已保存的模型提供商无效，请重新配置")
