import google.generativeai as genai
from google.api_core import exceptions as google_api_exceptions

from calm_companion.core import config

_api_key = config.GEMINI_API_KEY
if _api_key:
    genai.configure(api_key=_api_key)

_model_id = config.GEMINI_MODEL
model = genai.GenerativeModel(_model_id) if _api_key else None


class GeminiUpstreamError(Exception):
    """Maps Google Generative Language API failures to HTTP-friendly errors."""

    def __init__(self, status_code: int, detail: str, error_code: str | None = None):
        self.status_code = status_code
        self.detail = detail
        self.error_code = error_code
        super().__init__(detail)


def generate_response(prompt: str) -> str:
    if not model:
        raise GeminiUpstreamError(
            503,
            "GEMINI_API_KEY is not set. Add it to your .env file.",
            error_code="missing_api_key",
        )
    try:
        response = model.generate_content(prompt)
    except google_api_exceptions.ResourceExhausted as e:
        raise GeminiUpstreamError(
            429,
            "Gemini API quota or rate limit reached. Wait and retry, try another GEMINI_MODEL "
            "(e.g. gemini-2.5-flash), use a new API key/project, or enable billing. "
            "See https://ai.google.dev/gemini-api/docs/rate-limits",
            error_code="quota_exceeded",
        ) from e
    except google_api_exceptions.NotFound as e:
        raise GeminiUpstreamError(
            502,
            f'Model "{_model_id}" is not available for this API key. Set GEMINI_MODEL to a '
            "model returned by genai.list_models() (e.g. gemini-2.0-flash).",
            error_code="model_not_found",
        ) from e
    except google_api_exceptions.InvalidArgument as e:
        raise GeminiUpstreamError(
            400,
            (getattr(e, "message", None) or str(e))[:500],
            error_code="invalid_argument",
        ) from e
    except google_api_exceptions.GoogleAPICallError as e:
        raise GeminiUpstreamError(
            502,
            (getattr(e, "message", None) or str(e))[:500],
            error_code="gemini_api_error",
        ) from e

    text = getattr(response, "text", None) or ""
    if not text.strip() and response.candidates:
        parts = []
        for part in response.candidates[0].content.parts:
            if hasattr(part, "text") and part.text:
                parts.append(part.text)
        text = "".join(parts)
    if not text.strip():
        raise GeminiUpstreamError(
            502,
            "Gemini returned an empty response.",
            error_code="empty_response",
        )
    return text
