# 💊 Medicine Reminder (Pakistan Elderly Care Demo)

An Agentic AI & Python demo built with Streamlit to help elderly users in Pakistan manage their daily medicine schedules with photo scanning, Urdu/English voice reminders, and an AI assistant.

---

## 🩺 Problem

Many elderly patients in Pakistan take multiple medicines daily and struggle with:
- Small English text on medicine boxes and handwritten prescriptions.
- Remembering exact dosage times throughout the day.
- Navigating complex apps that are not designed for older adults or Urdu speakers.

---

## ✨ Features

- **Photo & Camera Scanning:** Upload a medicine box/prescription photo or take one with the camera; Gemini Vision extracts the medicine name, dose, frequency, and times.
- **Confirm Before Saving:** Extracted details appear in editable form fields so nothing is saved until the user clicks **Confirm & Save**.
- **Saved Schedule Management:** View all saved medicines and delete entries anytime (`schedules.json`).
- **Urdu & English Voice Reminders:** Plays clear spoken reminders (`ur-PK-UzmaNeural` / `en-US-AriaNeural` via `edge-tts`, with automatic `gTTS` fallback).
- **Live Auto-Reminders & Test Button:** Checks due doses every 10 seconds using `streamlit-autorefresh` and includes a **Test Reminder Now** button.
- **AI Assistant Chat:** Natural-language chat powered by Gemini function calling (`read_medicine_image_tool`, `save_schedule_tool`, `speak_reminder_tool`), showing which tools the agent called.
- **Safety Banner:** Prominent *"Not medical advice"* notice at the top of the app.

---

## 🧠 Python Concepts by File

| File | Python Concept(s) |
| :--- | :--- |
| `models.py` | Pydantic `BaseModel`, `Field` constraints, `@field_validator`, `@model_validator` |
| `decorators.py` | Custom decorators (`@retry`, `@timer`, `@log_calls`), `functools.wraps`, `inspect.iscoroutinefunction` for sync & `async` support |
| `vision.py` | `async`/`await` with `google-genai` (`client.aio`), structured JSON output, environment & secrets loading (`python-dotenv`, `st.secrets`) |
| `storage.py` | OOP encapsulation (private `self._medicines`), JSON file persistence (`pathlib.Path`, `json`), missing-file handling |
| `reminders.py` | Generator functions (`yield`), `datetime` formatting, `set` membership checks |
| `voice.py` | Abstract Base Classes (`ABC`, `@abstractmethod`), inheritance/polymorphism (`EdgeTTSVoice`, `GTTSVoice`), `asyncio.to_thread` fallback |
| `agent.py` | Tool definitions with type hints & docstrings, `dataclasses`, Gemini function-calling loop |
| `app.py` | Streamlit UI, `st.session_state`, `st.form`, `st.chat_message`, `streamlit-autorefresh`, `asyncio.run` |

---

## 🚀 Setup Steps

1. **Activate your virtual environment** (Windows PowerShell):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

2. **Install dependencies** (if not already installed):
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure your Gemini API key:**
   - Copy `.env.example` to `.env`:
     ```powershell
     Copy-Item .env.example .env
     ```
   - Open `.env` and replace `your_key_here` with your real `GEMINI_API_KEY`.

4. **Run the Streamlit app:**
   ```powershell
   streamlit run app.py
   ```

---

## ⚠️ Limitations

- **Not Medical Advice:** AI extraction from photos or prescriptions can make mistakes; users must always verify details against their doctor's prescription.
- **Browser Tab Must Stay Open:** Reminders rely on `streamlit-autorefresh` polling every 10 seconds while the browser tab is open and active.
- **Browser Autoplay Policies:** Some browsers block `autoplay=True` audio until the user has interacted with the page (e.g., clicking a button).
- **Internet Required for AI & TTS:** Gemini Vision, Gemini function calling, `edge-tts`, and `gTTS` require an active internet connection.
- **Single-User Local Storage:** Schedules are stored locally in `schedules.json` without user authentication or multi-device sync.
