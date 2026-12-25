
from unittest.mock import patch

from django.test import SimpleTestCase

from planner.services.chat.chat_service import generate_rag_response


class ChatServiceTests(SimpleTestCase):

    @patch(
        "planner.services.chat.chat_service.generate_gemini_response"
    )
    @patch(
        "planner.services.chat.chat_service.retrieve_relevant_documents",
        return_value=[],
    )
    def test_fallback_when_no_relevant_documents(
        self,
        mock_retrieval,
        mock_gemini,
    ):
        result = generate_rag_response(
            "Explain neural network backpropagation."
        )

        self.assertEqual(result["mode"], "FALLBACK")
        self.assertEqual(result["retrieved_chunks"], 0)
        self.assertEqual(result["sources"], [])
        self.assertIn(
            "couldn't find relevant information",
            result["answer"],
        )

        mock_gemini.assert_not_called()

    @patch(
        "planner.services.chat.chat_service.generate_gemini_response",
        return_value="Charminar is a historic monument.",
    )
    @patch(
        "planner.services.chat.chat_service.retrieve_relevant_documents",
        return_value=[
            {
                "content": "Charminar is a historic monument in Hyderabad.",
                "metadata": {
                    "source": "hyderabad_travel.txt",
                },
                "distance": 0.28,
            },
            {
                "content": "Laad Bazaar is near Charminar.",
                "metadata": {
                    "source": "hyderabad_travel.txt",
                },
                "distance": 0.31,
            },
        ],
    )
    def test_rag_response_with_relevant_documents(
        self,
        mock_retrieval,
        mock_gemini,
    ):
        result = generate_rag_response(
            "What can I explore near Charminar?"
        )

        self.assertEqual(result["mode"], "RAG")
        self.assertEqual(result["retrieved_chunks"], 2)
        self.assertEqual(
            result["sources"],
            ["hyderabad_travel.txt"],
        )
        self.assertEqual(
            result["answer"],
            "Charminar is a historic monument.",
        )

        mock_gemini.assert_called_once()

    def test_empty_question(self):
        with self.assertRaises(ValueError):
            generate_rag_response("   ")

    def test_invalid_question_type(self):
        with self.assertRaises(TypeError):
            generate_rag_response(None)
