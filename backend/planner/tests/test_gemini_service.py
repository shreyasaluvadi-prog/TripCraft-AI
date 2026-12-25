
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase
from google.genai import errors

from planner.services.gemini_service import (
    generate_gemini_response,
)


class GeminiServiceTests(SimpleTestCase):

    @patch("planner.services.gemini_service.genai.Client")
    def test_successful_gemini_response(self, mock_client):
        mock_client.return_value.models.generate_content.return_value = (
            MagicMock(text="Hello from Gemini.")
        )

        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "test-api-key"},
        ):
            result = generate_gemini_response("Hello")

        self.assertEqual(result, "Hello from Gemini.")
        self.assertEqual(
            mock_client.return_value.models.generate_content.call_count,
            1,
        )

    @patch("planner.services.gemini_service.time.sleep")
    @patch("planner.services.gemini_service.genai.Client")
    def test_retry_then_success(
        self,
        mock_client,
        mock_sleep,
    ):
        generate_content = (
            mock_client.return_value.models.generate_content
        )

        generate_content.side_effect = [
            errors.ServerError(
                503,
                {"error": {"message": "Temporary unavailable"}},
            ),
            MagicMock(text="Gemini recovered."),
        ]

        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "test-api-key"},
        ):
            result = generate_gemini_response("Hello")

        self.assertEqual(result, "Gemini recovered.")
        self.assertEqual(generate_content.call_count, 2)
        self.assertEqual(mock_sleep.call_count, 1)

    @patch("planner.services.gemini_service.time.sleep")
    @patch("planner.services.gemini_service.genai.Client")
    def test_failure_after_maximum_retries(
        self,
        mock_client,
        mock_sleep,
    ):
        generate_content = (
            mock_client.return_value.models.generate_content
        )

        generate_content.side_effect = errors.ServerError(
            503,
            {"error": {"message": "Service unavailable"}},
        )

        with patch.dict(
            "os.environ",
            {"GEMINI_API_KEY": "test-api-key"},
        ):
            with self.assertRaisesRegex(
                RuntimeError,
                "Gemini service unavailable",
            ):
                generate_gemini_response("Hello")

        self.assertEqual(generate_content.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)

    def test_missing_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(
                ValueError,
                "GEMINI_API_KEY is missing",
            ):
                generate_gemini_response("Hello")

    def test_empty_prompt(self):
        with self.assertRaisesRegex(
            ValueError,
            "Prompt cannot be empty",
        ):
            generate_gemini_response("   ")
