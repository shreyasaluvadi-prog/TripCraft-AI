
from django.test import SimpleTestCase

from planner.services.rag.document_loader import load_text_documents


class DocumentLoaderTests(SimpleTestCase):

    def test_load_text_documents(self):
        documents = load_text_documents()

        self.assertGreater(len(documents), 0)

        self.assertIn(
            "hyderabad_travel.txt",
            [
                document["metadata"]["source"]
                for document in documents
            ],
        )

    def test_document_structure(self):
        documents = load_text_documents()

        for document in documents:
            self.assertIn("content", document)
            self.assertIn("metadata", document)
            self.assertTrue(document["content"])
