
from planner.services.rag.embedding_service import embed_text
from planner.services.rag.vector_store import get_vector_collection


# Maximum allowed cosine distance.
# Lower values indicate more relevant results.
MAX_DISTANCE = 0.40


def retrieve_relevant_documents(
    query: str,
    top_k: int = 3,
) -> list[dict]:
    """
    Retrieve relevant knowledge chunks using semantic search.

    Chunks exceeding MAX_DISTANCE are excluded.
    """

    if not isinstance(query, str):
        raise TypeError("Query must be a string.")

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if (
        not isinstance(top_k, int)
        or isinstance(top_k, bool)
        or top_k <= 0
    ):
        raise ValueError("top_k must be a positive integer.")

    collection = get_vector_collection()

    total_documents = collection.count()

    if total_documents == 0:
        return []

    query_embedding = embed_text(
        query.strip(),
        task_type="RETRIEVAL_QUERY",
    )

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_documents),
        include=["documents", "metadatas", "distances"],
    )

    retrieved_documents = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for content, metadata, distance in zip(
        documents,
        metadatas,
        distances,
    ):
        if distance is None or distance > MAX_DISTANCE:
            continue

        retrieved_documents.append({
            "content": content,
            "metadata": metadata or {},
            "distance": distance,
        })

    return retrieved_documents
