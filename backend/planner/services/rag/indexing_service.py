
from planner.services.rag.document_loader import load_text_documents
from planner.services.rag.text_splitter import split_text
from planner.services.rag.embedding_service import embed_texts
from planner.services.rag.vector_store import store_documents


def index_knowledge_base():
    """
    Load, split, embed and store all travel knowledge documents.
    """

    source_documents = load_text_documents()

    if not source_documents:
        return {
            "status": "empty",
            "documents_loaded": 0,
            "chunks_created": 0,
            "chunks_stored": 0,
        }

    chunks = []

    for document in source_documents:
        text_chunks = split_text(
            document["content"],
            chunk_size=500,
            overlap=50,
        )

        for chunk in text_chunks:
            chunks.append({
                "content": chunk,
                "metadata": document["metadata"].copy(),
            })

    if not chunks:
        return {
            "status": "empty",
            "documents_loaded": len(source_documents),
            "chunks_created": 0,
            "chunks_stored": 0,
        }

    embeddings = embed_texts(
        [chunk["content"] for chunk in chunks],
        task_type="RETRIEVAL_DOCUMENT",
    )

    stored_count = store_documents(chunks, embeddings)

    return {
        "status": "success",
        "documents_loaded": len(source_documents),
        "chunks_created": len(chunks),
        "chunks_stored": stored_count,
    }
