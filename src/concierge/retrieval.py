"""Vector-store retrieval over the synthetic banking knowledge base."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

KB_DIR = Path(__file__).parent / "kb"


def _make_embeddings() -> OpenAIEmbeddings:
    # Embeddings must go directly to OpenAI. The LangSmith gateway only
    # allow-lists chat completions, not /embeddings, so when BASE_URL /
    # OPENAI_BASE_URL point at the gateway (as they do for the chat model in
    # graph.py) a default embeddings client inherits OPENAI_BASE_URL and gets a
    # 403/501 from the gateway. Pin the embeddings endpoint to OpenAI directly.
    # The credential has to be a real OpenAI key too: in gateway deployments
    # OPENAI_API_KEY is overloaded with the LangSmith key, which api.openai.com
    # rejects with a 401.
    api_key = os.getenv("OPENAI_EMBEDDINGS_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "No OpenAI credential available for embeddings. Set "
            "OPENAI_EMBEDDINGS_API_KEY to a real OpenAI API key (sk-...)."
        )
    if api_key.startswith("lsv2_"):
        raise RuntimeError(
            "Embeddings credential is a LangSmith key (lsv2_...), which cannot "
            "authenticate against api.openai.com. Set OPENAI_EMBEDDINGS_API_KEY "
            "to a real OpenAI API key (sk-...)."
        )
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        base_url="https://api.openai.com/v1",
        api_key=api_key,
    )


def _load_kb_documents() -> list[Document]:
    docs: list[Document] = []
    for md_path in sorted(KB_DIR.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        docs.append(
            Document(
                page_content=text,
                metadata={"source": md_path.name, "topic": md_path.stem},
            )
        )
    return docs


@lru_cache(maxsize=1)
def get_vector_store() -> InMemoryVectorStore:
    docs = _load_kb_documents()
    splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
    chunks = splitter.split_documents(docs)
    embeddings = _make_embeddings()
    return InMemoryVectorStore.from_documents(chunks, embeddings)


def retrieve(query: str, k: int = 4) -> list[Document]:
    return get_vector_store().similarity_search(query, k=k)
