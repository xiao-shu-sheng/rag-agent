from uuid import UUID

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek
from langchain_chroma import Chroma
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Overwrite
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ChatSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    deepseek_api_key: SecretStr
    deepseek_model: str = "deepseek-chat"


def retrieve(store: Chroma, question: str, user_id: UUID):
    return store.similarity_search(question, k=3, filter={
        "$or": [{"source": "default"},
                {"$and": [{"source": "upload"}, {"owner_id": str(user_id)}]}],
    })


def build_graph(model, documents: list, checkpointer=None, on_usage=None):
    context = "\n\n".join(
        f"[{i}] {doc.metadata.get('name', '')} {doc.metadata.get('location', '')}\n{doc.page_content}"
        for i, doc in enumerate(documents, 1)
    )

    def respond(state: MessagesState):
        response = model.invoke([
            SystemMessage(content="根据提供的资料回答问题，标注来源编号。资料不足时明确说明。\n资料：\n" + context),
            *state["messages"],
        ])
        if on_usage:
            on_usage(getattr(response, "usage_metadata", None))
        return {"messages": [AIMessage(content=response.content)]}

    graph = StateGraph(MessagesState)
    graph.add_node("respond", respond)
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)
    return graph.compile(checkpointer=checkpointer)


def answer_question(model, question: str, history: list, documents: list,
                    *, checkpointer=None, thread_id: str | None = None, on_usage=None) -> str:
    compiled = build_graph(model, documents, checkpointer, on_usage)
    config = {"configurable": {"thread_id": thread_id}} if checkpointer else None
    # The chat table is authoritative if a previous checkpoint outlived a failed commit.
    messages = [*history, HumanMessage(content=question)]
    result = compiled.invoke(
        {"messages": Overwrite(messages) if checkpointer else messages}, config=config,
    )
    return str(result["messages"][-1].content)


def stream_answer(model, question: str, history: list, documents: list, *,
                  checkpointer=None, thread_id: str | None = None, on_usage=None):
    compiled = build_graph(model, documents, checkpointer, on_usage)
    config = {"configurable": {"thread_id": thread_id}} if checkpointer else None
    messages = [*history, HumanMessage(content=question)]
    inputs = {"messages": Overwrite(messages) if checkpointer else messages}
    for mode, payload in compiled.stream(inputs, config=config, stream_mode=["messages", "values"]):
        if mode == "messages":
            message, metadata = payload
            if metadata.get("langgraph_node") == "respond" and isinstance(message, AIMessageChunk) and isinstance(message.content, str):
                if message.content:
                    yield "delta", message.content
        elif mode == "values" and payload.get("messages"):
            last = payload["messages"][-1]
            if isinstance(last, AIMessage):
                yield "answer", str(last.content)


def create_chat_model():
    settings = ChatSettings()
    return ChatDeepSeek(model=settings.deepseek_model, api_key=settings.deepseek_api_key)
