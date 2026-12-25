
from pathlib import Path


KNOWLEDGE_BASE_DIR = (
    Path(__file__).resolve().parents[2] / "knowledge_base"
)


def load_text_documents():
    """
    Load all TXT documents from the knowledge base.

    Returns:
        list[dict]: Loaded document content and metadata.
    """

    documents = []

    if not KNOWLEDGE_BASE_DIR.exists():
        return documents

    for file_path in KNOWLEDGE_BASE_DIR.glob("*.txt"):

        try:
            content = file_path.read_text(encoding="utf-8").strip()

            if not content:
                continue

            documents.append({
                "content": content,
                "metadata": {
                    "source": file_path.name,
                    "file_type": "txt",
                },
            })

        except (OSError, UnicodeDecodeError) as error:
            print(
                f"Could not load {file_path.name}: {error}"
            )

    return documents
