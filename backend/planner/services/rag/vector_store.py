
from pathlib import Path

import chromadb


# Store the vector database inside the planner app.
CHROMA_DB_DIR = (
    Path(__file__).resolve().parents[2] / "chroma_db"
)

COLLECTION_NAME = "tripcraft_travel_knowledge"


def get_vector_collection():
    """
    Connect to the persistent ChromaDB database
    and return the travel knowledge collection.
    """

    CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(CHROMA_DB_DIR)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    return collection


def store_documents(
    documents: list[dict],
    embeddings: list[list[float]],
):
    """
    Replace existing chunks for each source document
    and store the newly generated chunks.
    """

    if len(documents) != len(embeddings):
        raise ValueError(
            "Documents and embeddings must have equal lengths."
        )

    if not documents:
        return 0

    collection = get_vector_collection()

    # Group new chunks by their source filename.
    grouped_documents = {}

    for document, embedding in zip(documents, embeddings):
        content = document.get("content")
        metadata = document.get("metadata", {})

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Document content cannot be empty.")

        if not isinstance(metadata, dict):
            raise ValueError("Document metadata must be a dictionary.")

        source = metadata.get("source")

        if not isinstance(source, str) or not source.strip():
            raise ValueError("Document source is required.")

        grouped_documents.setdefault(source, []).append(
            {
                "content": content,
                "embedding": embedding,
                "metadata": metadata,
            }
        )

    total_stored = 0

    # Replace old chunks source by source.
    for source, source_chunks in grouped_documents.items():

        existing = collection.get(
            where={"source": source},
            include=[],
        )

        existing_ids = existing.get("ids", [])

        # Remove old chunks belonging to this source.
        if existing_ids:
            collection.delete(ids=existing_ids)

        new_ids = [
            f"{source}_{index}"
            for index in range(len(source_chunks))
        ]

        collection.add(
            ids=new_ids,
            documents=[
                chunk["content"]
                for chunk in source_chunks
            ],
            embeddings=[
                chunk["embedding"]
                for chunk in source_chunks
            ],
            metadatas=[
                chunk["metadata"]
                for chunk in source_chunks
            ],
        )

        total_stored += len(new_ids)

    return total_stored
