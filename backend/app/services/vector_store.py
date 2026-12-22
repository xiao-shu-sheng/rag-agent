from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from pydantic_settings import BaseSettings, SettingsConfigDict


class VectorSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    embedding_model: str = "bge-m3"
    chroma_path: str = "./chroma_db"
    chroma_collection: str = "rag_documents"


def create_vector_store() -> Chroma:
    settings = VectorSettings()
    embeddings = OllamaEmbeddings(
        model=settings.embedding_model, base_url=settings.ollama_base_url,
    )
    return Chroma(
        collection_name=settings.chroma_collection,
        persist_directory=settings.chroma_path,
        embedding_function=embeddings,
    )
