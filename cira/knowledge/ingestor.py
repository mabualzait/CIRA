"""
Document ingestion pipeline — parses files from the knowledge base directory
and loads them into the vector store.

Supported formats: PDF, DOCX, TXT, JSON, CSV, Markdown.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

from cira.config import settings
from cira.knowledge.vector_store import add_documents
from cira.logging import get_logger

logger = get_logger(__name__)

# File extension → loader mapping
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".json", ".csv", ".md"}

# Default chunking parameters
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


def _load_file(file_path: Path) -> list[Document]:
    """
    Load a single file and return a list of Document objects.

    Args:
        file_path: Path to the file to load.

    Returns:
        List of Document objects.
    """
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        try:
            from langchain_community.document_loaders import PyMuPDFLoader

            loader = PyMuPDFLoader(str(file_path))
        except ImportError:
            from langchain_community.document_loaders import PDFPlumberLoader

            loader = PDFPlumberLoader(str(file_path))

    elif suffix == ".docx":
        from langchain_community.document_loaders import Docx2txtLoader

        loader = Docx2txtLoader(str(file_path))

    elif suffix == ".txt" or suffix == ".md":
        from langchain_community.document_loaders import TextLoader

        loader = TextLoader(str(file_path), encoding="utf-8")

    elif suffix == ".json":
        from langchain_community.document_loaders import JSONLoader

        loader = JSONLoader(
            file_path=str(file_path),
            jq_schema=".",
            text_content=False,
        )

    elif suffix == ".csv":
        from langchain_community.document_loaders import CSVLoader

        loader = CSVLoader(str(file_path))

    else:
        logger.warning("Unsupported file type, skipping", path=str(file_path))
        return []

    docs = loader.load()

    # Enrich metadata
    for doc in docs:
        doc.metadata["source_file"] = file_path.name
        doc.metadata["source_path"] = str(file_path)
        doc.metadata["file_type"] = suffix

    return docs


def _chunk_documents(
    documents: list[Document],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[Document]:
    """Split documents into chunks for embedding."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    logger.info(
        "Documents chunked",
        input_docs=len(documents),
        output_chunks=len(chunks),
    )
    return chunks


def ingest_directory(
    directory: Optional[Path] = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    collection_name: str = "regulatory_docs",
) -> int:
    """
    Ingest all supported files from a directory into the vector store.

    Args:
        directory: Path to scan. Defaults to KNOWLEDGE_BASE_DIR from config.
        chunk_size: Size of text chunks for embedding.
        chunk_overlap: Overlap between consecutive chunks.
        collection_name: Target collection in the vector store.

    Returns:
        Number of chunks ingested.
    """
    directory = directory or settings.knowledge_base_dir

    if not directory.exists():
        logger.error("Knowledge base directory does not exist", path=str(directory))
        raise FileNotFoundError(f"Directory not found: {directory}")

    # Discover files
    files = [
        f
        for f in directory.rglob("*")
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not files:
        logger.warning("No supported files found in knowledge base", path=str(directory))
        return 0

    logger.info(
        "Starting ingestion",
        directory=str(directory),
        file_count=len(files),
    )

    # Load all files
    all_docs: list[Document] = []
    for file_path in files:
        try:
            docs = _load_file(file_path)
            all_docs.extend(docs)
            logger.info("File loaded", path=file_path.name, pages=len(docs))
        except Exception as e:
            logger.error("Failed to load file", path=str(file_path), error=str(e))

    if not all_docs:
        logger.warning("No documents loaded from any file")
        return 0

    # Chunk and store
    chunks = _chunk_documents(all_docs, chunk_size, chunk_overlap)
    add_documents(chunks, collection_name=collection_name)

    logger.info(
        "Ingestion complete",
        total_files=len(files),
        total_chunks=len(chunks),
        collection=collection_name,
    )
    return len(chunks)


def ingest_file(
    file_path: Path,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    collection_name: str = "regulatory_docs",
) -> int:
    """
    Ingest a single file into the vector store.

    Args:
        file_path: Path to the file.
        chunk_size: Size of text chunks.
        chunk_overlap: Overlap between chunks.
        collection_name: Target collection.

    Returns:
        Number of chunks ingested.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    docs = _load_file(file_path)
    if not docs:
        return 0

    chunks = _chunk_documents(docs, chunk_size, chunk_overlap)
    add_documents(chunks, collection_name=collection_name)

    logger.info(
        "Single file ingested",
        file=file_path.name,
        chunks=len(chunks),
    )
    return len(chunks)
