"""Agentic assistant using Gemini function calling to coordinate vision, storage, and voice."""

import asyncio
from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types
import streamlit as st

from models import Medicine
from storage import ScheduleManager
from vision import read_medicine_image
from voice import build_reminder_text, speak_with_fallback

load_dotenv()

GEMINI_MODEL = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = """
You are a helpful Medicine Reminder assistant for elderly users in Pakistan.
Use the available tools when the user asks you to read an uploaded medicine photo,
save a medicine schedule, or play/speak a reminder.
Always reply in simple, warm, beginner-friendly language.
"""


# --- Tool definitions (docstrings & type hints are used by Gemini for function calling) ---

def read_medicine_image_tool() -> dict:
    """Read the currently uploaded medicine photo and extract name, dose, times_per_day, times, and instructions."""
    # Placeholder body for schema generation; actual execution happens in run_agent.
    return {}


def save_schedule_tool(
    name: str,
    dose: str,
    times_per_day: int,
    times: list[str],
    instructions: str = "",
) -> str:
    """Save a medicine to the user's schedule. Requires name, dose, times_per_day (1-6), and times (HH:MM list)."""
    return ""


def speak_reminder_tool(
    name: str,
    dose: str,
    language: str = "ur",
    instructions: str = "",
) -> str:
    """Generate a spoken voice reminder in Urdu ('ur') or English ('en') for the given medicine."""
    return ""


@dataclass
class AgentResult:
    """Holds the agent's final reply, the list of tools it called, and any generated audio."""

    reply: str
    tools_called: list[str] = field(default_factory=list)
    audio_bytes: Optional[bytes] = None


def _get_api_key() -> str:
    """Get GEMINI_API_KEY from .env or Streamlit secrets."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY")
        except Exception:
            api_key = None
    if not api_key or api_key == "your_key_here":
        raise ValueError("GEMINI_API_KEY is missing. Set it in .env or Streamlit secrets.")
    return api_key


def run_agent(
    user_message: str,
    manager: ScheduleManager,
    language: str = "ur",
    image_bytes: Optional[bytes] = None,
    mime_type: str = "image/jpeg",
) -> AgentResult:
    """Run Gemini function calling so the model decides which tools to invoke."""
    client = genai.Client(api_key=_get_api_key())
    tools_called: list[str] = []
    latest_audio_bytes: Optional[bytes] = None

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        tools=[read_medicine_image_tool, save_schedule_tool, speak_reminder_tool],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    contents: list[types.Content] = [
        types.Content(role="user", parts=[types.Part.from_text(text=user_message)])
    ]

    # Allow up to 5 tool-calling rounds before returning the final response
    for _ in range(5):
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=config,
        )

        if response.candidates and response.candidates[0].content:
            contents.append(response.candidates[0].content)

        # If Gemini did not request any tool calls, we have the final answer
        if not response.function_calls:
            return AgentResult(
                reply=response.text or "Done!",
                tools_called=tools_called,
                audio_bytes=latest_audio_bytes,
            )

        # Execute each tool requested by Gemini and send the results back
        response_parts: list[types.Part] = []
        for fn_call in response.function_calls:
            fn_name = fn_call.name
            args = dict(fn_call.args or {})
            tools_called.append(fn_name)

            try:
                if fn_name == "read_medicine_image_tool":
                    if not image_bytes:
                        tool_output = {"error": "No photo uploaded yet. Ask the user to upload or take a photo."}
                    else:
                        med = asyncio.run(read_medicine_image(image_bytes, mime_type))
                        tool_output = med.model_dump()

                elif fn_name == "save_schedule_tool":
                    med = Medicine(
                        name=str(args["name"]),
                        dose=str(args["dose"]),
                        times_per_day=int(args["times_per_day"]),
                        times=[str(t) for t in args["times"]],
                        instructions=str(args.get("instructions", "")).strip() or None,
                    )
                    manager.add(med)
                    tool_output = f"Saved {med.name} ({med.dose}) at {', '.join(med.times)}."

                elif fn_name == "speak_reminder_tool":
                    chosen_lang = str(args.get("language") or language)
                    med = Medicine(
                        name=str(args["name"]),
                        dose=str(args["dose"]),
                        times_per_day=1,
                        times=["09:00"],
                        instructions=str(args.get("instructions", "")).strip() or None,
                    )
                    sentence = build_reminder_text(med, chosen_lang)
                    mp3_path = asyncio.run(speak_with_fallback(sentence, chosen_lang))
                    latest_audio_bytes = Path(mp3_path).read_bytes()
                    tool_output = f"Spoke reminder: {sentence}"

                else:
                    tool_output = f"Unknown tool: {fn_name}"

            except Exception as err:
                tool_output = f"Tool error: {err}"

            response_parts.append(
                types.Part.from_function_response(
                    name=fn_name,
                    response={"result": tool_output},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

    return AgentResult(
        reply="I finished running the tools for your request.",
        tools_called=tools_called,
        audio_bytes=latest_audio_bytes,
    )
