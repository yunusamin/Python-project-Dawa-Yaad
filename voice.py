"""Text-to-speech engines (Edge TTS with gTTS fallback) for Urdu and English."""

from abc import ABC, abstractmethod
import asyncio
import tempfile

import edge_tts
from gtts import gTTS

from models import Medicine


class VoiceEngine(ABC):
    """Abstract base class for text-to-speech engines."""

    @abstractmethod
    async def speak(self, text: str, language: str = "ur") -> str:
        """Convert text to speech, save as an MP3 file, and return the file path."""
        raise NotImplementedError


class EdgeTTSVoice(VoiceEngine):
    """High-quality neural voice using Microsoft Edge TTS."""

    VOICES = {
        "ur": "ur-PK-UzmaNeural",
        "en": "en-US-AriaNeural",
    }

    async def speak(self, text: str, language: str = "ur") -> str:
        lang_key = "ur" if language.lower().startswith("ur") else "en"
        voice_name = self.VOICES[lang_key]

        # Create a temporary .mp3 file path
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            output_path = tmp.name

        communicate = edge_tts.Communicate(text=text, voice=voice_name)
        await communicate.save(output_path)
        return output_path


class GTTSVoice(VoiceEngine):
    """Fallback text-to-speech engine using Google Text-to-Speech (gTTS)."""

    async def speak(self, text: str, language: str = "ur") -> str:
        lang_key = "ur" if language.lower().startswith("ur") else "en"

        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            output_path = tmp.name

        # gTTS is synchronous, so run it in a background thread to keep async non-blocking
        def _save_audio() -> None:
            tts = gTTS(text=text, lang=lang_key)
            tts.save(output_path)

        await asyncio.to_thread(_save_audio)
        return output_path


async def speak_with_fallback(text: str, language: str = "ur") -> str:
    """Try EdgeTTSVoice first; if it fails, fall back to GTTSVoice."""
    try:
        return await EdgeTTSVoice().speak(text, language)
    except Exception as err:
        print(f"[voice] EdgeTTSVoice failed ({err}), falling back to GTTSVoice.")
        return await GTTSVoice().speak(text, language)


def build_reminder_text(medicine: Medicine, language: str = "ur") -> str:
    """Build a short, elderly-friendly reminder sentence in Urdu or English."""
    is_urdu = language.lower().startswith("ur")

    if is_urdu:
        sentence = f"دوائی لینے کا وقت ہو گیا ہے۔ براہِ کرم {medicine.name} کی خوراک {medicine.dose} لے لیں۔"
        if medicine.instructions:
            sentence += f" ہدایت: {medicine.instructions}۔"
        return sentence

    sentence = f"It is time for your medicine. Please take {medicine.name}, {medicine.dose}."
    if medicine.instructions:
        sentence += f" Note: {medicine.instructions}."
    return sentence
