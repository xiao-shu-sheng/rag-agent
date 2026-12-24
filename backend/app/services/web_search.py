import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen

from langchain_core.documents import Document
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class SearchSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    serp_api_key: SecretStr | None = None


class WebSearchError(RuntimeError):
    pass


def search_web(query: str, limit: int = 3) -> list[Document]:
    key = SearchSettings().serp_api_key
    if not key or not key.get_secret_value():
        raise WebSearchError("未配置联网搜索")
    params = urlencode({"engine": "google", "q": query, "api_key": key.get_secret_value()})
    try:
        with urlopen("https://serpapi.com/search.json?" + params, timeout=15) as response:
            data = json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError):
        raise WebSearchError("联网搜索服务暂不可用") from None
    if data.get("error"):
        raise WebSearchError("联网搜索服务返回错误")
    documents = []
    for result in data.get("organic_results", []):
        link = result.get("link", "")
        if urlparse(link).scheme not in {"http", "https"}:
            continue
        snippet = result.get("snippet", "")
        if not snippet:
            continue
        documents.append(Document(page_content=snippet, metadata={
            "source": "web", "name": result.get("title", "网页"),
            "location": "联网搜索", "url": link,
        }))
        if len(documents) >= limit:
            break
    return documents
