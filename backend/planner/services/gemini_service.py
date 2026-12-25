
import os
import time

from google import genai
from google.genai import types
from google.genai import errors


MAX_RETRIES = 2
RETRY_DELAY = 2



def generate_gemini_response(prompt: str) -> str:
    """
    Generate a response using Gemini.

    Retries temporary API failures with a short delay
    and checks whether the generated response was truncated.
    """

    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=60000,
        ),
    )

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt.strip(),
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=1800,
                ),
            )

            candidates = response.candidates or []

            if not candidates:
                raise RuntimeError(
                    "Gemini did not return a response candidate."
                )

            finish_reason = candidates[0].finish_reason
            answer = response.text

            if finish_reason == types.FinishReason.MAX_TOKENS:
                raise RuntimeError(
                    "Gemini response was truncated because "
                    "the output token limit was reached."
                )

            if not answer or not answer.strip():
                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return answer.strip()

        except errors.ServerError as exc:
            if exc.code not in (500, 502, 503, 504):
                raise RuntimeError(
                    f"Gemini API error: {exc}"
                ) from exc

            if attempt == MAX_RETRIES:
                raise RuntimeError(
                    f"Gemini service unavailable after "
                    f"{MAX_RETRIES + 1} attempts: {exc}"
                ) from exc

            time.sleep(RETRY_DELAY * (attempt + 1))

        except Exception as exc:
            raise RuntimeError(
                f"Gemini API error: {exc}"
            ) from exc
