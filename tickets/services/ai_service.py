import httpx
from google import genai
from google.genai import errors, types
from django.conf import settings
from pydantic import BaseModel, ValidationError


# Custom AI Exception
class AIServiceError(Exception):
    pass


# Initialize Gemini Client
def get_gemini_client():

    if not settings.GEMINI_API_KEY:
        raise ValueError("Gemini API key is not configured.")

    client = genai.Client(
        api_key=settings.GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=20000,
            retry_options=types.HttpRetryOptions(
                attempts=3,
                initial_delay=1.0,
                exp_base=2,
                max_delay=10.0,
                jitter=1.0,
                http_status_codes=[500, 502, 503, 504]
            )
        )
    )

    return client


# Generate AI Text Response
def generate_ai_response(prompt):

    try:

        client = get_gemini_client()

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt
        )

        return response.text

    except httpx.TimeoutException as e:
        raise AIServiceError(
            "AI service request timed out."
        ) from e

    except errors.APIError as e:
        raise AIServiceError(
            "AI service is currently unavailable."
        ) from e


# Structured Response Schema
class TicketSummary(BaseModel):

    summary: str


# Generate Structured AI Response
def generate_structured_response(prompt, schema):

    try:

        client = get_gemini_client()

        response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema
            )
        )

        if not response.text:
            raise AIServiceError("Empty AI response.")

        result = schema.model_validate_json(response.text)

        return result.model_dump()

    except httpx.TimeoutException as e:
        raise AIServiceError(
            "AI service request timed out."
        ) from e

    except errors.APIError as e:
        raise AIServiceError(
            "AI service is currently unavailable."
        ) from e

    except ValidationError as e:
        raise AIServiceError(
            "Invalid AI response format."
        ) from e