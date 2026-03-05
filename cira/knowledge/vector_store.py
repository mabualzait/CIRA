"""
Vector store abstraction — provides a unified interface over ChromaDB and pgvector.

Switch between backends via the VECTOR_STORE environment variable.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from cira.config import VectorStoreBackend, settings
from cira.llm.provider import get_embeddings
from cira.logging import get_logger

logger = get_logger(__name__)

# Default collection name for regulatory documents
DEFAULT_COLLECTION = "regulatory_docs"


def get_vector_store(
    collection_name: str = DEFAULT_COLLECTION,
) -> VectorStore:
    """
    Create and return a vector store instance based on the configured backend.

    Args:
        collection_name: Name of the collection / namespace within the store.

    Returns:
        A LangChain-compatible VectorStore instance.
    """
    embeddings = get_embeddings()
    backend = settings.vector_store

    if backend == VectorStoreBackend.CHROMA:
        import chromadb
        from langchain_community.vectorstores import Chroma

        persist_dir = str(settings.chroma_persist_dir)
        logger.info(
            "Initializing ChromaDB vector store",
            persist_dir=persist_dir,
            collection=collection_name,
        )
        return Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=persist_dir,
        )

    elif backend == VectorStoreBackend.PGVECTOR:
        from langchain_community.vectorstores import PGVector

        if not settings.pgvector_connection_string:
            raise ValueError(
                "pgvector requires PGVECTOR_CONNECTION_STRING to be set"
            )
        logger.info(
            "Initializing pgvector store", collection=collection_name
        )
        return PGVector(
            connection_string=settings.pgvector_connection_string,
            collection_name=collection_name,
            embedding_function=embeddings,
        )

    else:
        raise ValueError(f"Unsupported vector store backend: {backend}")


def similarity_search(
    query: str,
    k: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
) -> list[Document]:
    """
    Run a similarity search against the knowledge base.

    Args:
        query: The natural-language query.
        k: Number of results to return.
        collection_name: Collection to search.

    Returns:
        A list of relevant Document objects with metadata.
    """
    store = get_vector_store(collection_name)
    results = store.similarity_search(query, k=k)
    logger.info(
        "Similarity search completed",
        query=query[:80],
        results_count=len(results),
    )
    return results


def add_documents(
    documents: list[Document],
    collection_name: str = DEFAULT_COLLECTION,
) -> None:
    """
    Add documents to the vector store.

    Args:
        documents: List of LangChain Document objects to store.
        collection_name: Target collection name.
    """
    store = get_vector_store(collection_name)
    store.add_documents(documents)
    logger.info(
        "Documents added to vector store",
        count=len(documents),
        collection=collection_name,
    )
