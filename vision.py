"""Reads medicine packaging or prescriptions using Gemini Vision."""

import os
from typing import Optional
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError
import streamlit as st

from decorators import retry, timer
from models import Medicine

# Load environment variables from .env file (for local development)
load_dotenv()

# Gemini Flash model for fast image-to-JSON extraction
GEMINI_MODEL = "gemini-2.5-flash"

VISION_PROMPT = """
You are helping an elderly patient in Pakistan read their medicine box or prescription.
An optional spoken audio note (in Urdu or English, e.g. "take this after breakfast and dinner") may also be included.
Combine the image and any spoken audio instructions to extract the medicine details and return ONLY a JSON object with these exact keys:
- "name": string, medicine name (e.g., "Panadol")
- "dose": string, dosage per intake (e.g., "500mg" or "1 tablet")
- "times_per_day": integer from 1 to 6
- "times": list of 24-hour "HH:MM" strings whose length equals "times_per_day" (e.g., ["08:00", "20:00"]).
  If exact times are not written or spoken, pick sensible default times (e.g., 1/day -> ["09:00"], 2/day -> ["09:00", "21:00"], 3/day -> ["08:00", "14:00", "20:00"]).
- "instructions": string or null (e.g., "Take after meals")
"""


def _get_api_key() -> str:
    """Get GEMINI_API_KEY from environment (.env) or Streamlit secrets."""
    api_key = os.getenv("GEMINI_API_KEY")

    # Fall back to st.secrets when deployed on Streamlit Cloud
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            api_key = None

    if not api_key or api_key == "your_key_here":
        raise ValueError(
            "GEMINI_API_KEY is missing. Set it in your .env file or Streamlit secrets."
        )
    return api_key


@timer
@retry(times=3, delay=2)
async def read_medicine_image(
    image_bytes: bytes,
    mime_type: str,
    audio_bytes: Optional[bytes] = None,
    audio_mime_type: str = "audio/wav",
) -> Medicine:
    """Send a medicine image (and optional spoken audio) to Gemini Flash and parse into Medicine."""
    if not image_bytes:
        raise ValueError("No image data provided.")

    client = genai.Client(api_key=_get_api_key())

    # Build the image part and optionally attach the caregiver's spoken audio note
    image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
    contents: list = [VISION_PROMPT, image_part]
    if audio_bytes:
        contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime_type))

    response = await client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        ),
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response for the medicine image.")

    # Validate the JSON string against our Pydantic Medicine model
    try:
        return Medicine.model_validate_json(response.text)
    except ValidationError as err:
        raise ValueError(
            f"Could not parse a valid medicine schedule from the image: {err}"
        ) from err
