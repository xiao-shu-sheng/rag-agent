from uuid import UUID

from langchain_chroma import Chroma
from langchain_core.documents import Document as TextDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.database.documents import Document
from app.services.document_parser import DocumentParseError, parse_document


def split_document(document: Document) -> list[TextDocument]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=80)
    parts = parse_document(document.name, document.content)
    chunks: list[TextDocument] = []
    for part in parts:
        if not part.text.strip():
            continue
        for text in splitter.split_text(part.text):
            chunks.append(TextDocument(page_content=text, metadata={
                "document_id": str(document.id),
                "name": document.name,
                "location": part.location,
                "source": document.source,
                "owner_id": str(document.owner_id) if document.owner_id else "",
                "chunk_index": len(chunks),
            }))
    return chunks


def index_document(document: Document, store: Chroma) -> int:
    if document.id is None:
        raise ValueError("文档须先保存到数据库")
    chunks = split_document(document)
    if not chunks:
        raise DocumentParseError("文档没有可索引的文本，请检查文件内容")
    ids = [f"{document.id}:{i}" for i in range(len(chunks))]
    previous = store.get(where={"document_id": str(document.id)})["ids"]
    store.add_documents(chunks, ids=ids)
    obsolete = sorted(set(previous) - set(ids))
    if obsolete:
        store.delete(ids=obsolete)
    return len(chunks)
