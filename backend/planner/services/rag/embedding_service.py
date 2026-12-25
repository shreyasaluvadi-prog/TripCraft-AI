
import os

from google import genai
from google.genai import types


EMBEDDING_MODEL = "gemini-embedding-001"
OUTPUT_DIMENSIONALITY = 768


def get_embedding_client():
    """
    Create a Gemini client using the API key from backend/.env.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    return genai.Client(api_key=api_key)


def embed_text(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
    """
    Convert one text into an embedding vector.
    """

    if not isinstance(text, str):
        raise TypeError("Text must be a string.")

    if not text.strip():
        raise ValueError("Text cannot be empty.")

    if task_type not in {"RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"}:
        raise ValueError("Invalid embedding task type.")

    client = get_embedding_client()

    try:
        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=text.strip(),
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=OUTPUT_DIMENSIONALITY,
            ),
        )

        if not response.embeddings:
            raise RuntimeError("Gemini returned no embeddings.")

        values = response.embeddings[0].values

        if not values:
            raise RuntimeError("Gemini returned an empty embedding.")

        return list(values)

    except Exception as error:
        raise RuntimeError(
            f"Could not generate text embedding: {error}"
        ) from error


def embed_texts(
    texts: list[str],
    task_type: str = "RETRIEVAL_DOCUMENT",
) -> list[list[float]]:
    """
    Generate embeddings for multiple text chunks.
    """

    if not isinstance(texts, list):
        raise TypeError("Texts must be provided as a list.")

    if not texts:
        return []

    return [
        embed_text(text, task_type=task_type)
        for text in texts
    ]
