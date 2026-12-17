"""DawaYaad (دوا یاد) — Streamlit UI matching the hackathon design with Caregiver & Elderly modes."""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

from pydantic import ValidationError
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from models import Medicine
from reminders import upcoming_reminders
from storage import ScheduleManager
from translations import TRANSLATIONS
from vision import read_medicine_image
from voice import build_reminder_text, speak_with_fallback

# Page configuration
st.set_page_config(
    page_title="DawaYaad | دوا یاد",
    page_icon="💊",
    layout="centered",
)


def init_session_state() -> None:
    """Initialize required keys in st.session_state once."""
    if "manager" not in st.session_state:
        st.session_state.manager = ScheduleManager("schedules.json")
    if "lang_code" not in st.session_state:
        st.session_state.lang_code = "en"
    if "role" not in st.session_state:
        st.session_state.role = "elderly"
    if "draft_medicine" not in st.session_state:
        st.session_state.draft_medicine = None
    if "reminders_active" not in st.session_state:
        st.session_state.reminders_active = False
    if "already_fired" not in st.session_state:
        st.session_state.already_fired = set()
    if "taken_doses" not in st.session_state:
        st.session_state.taken_doses = set()
    if "latest_reminder_text" not in st.session_state:
        st.session_state.latest_reminder_text = None
    if "latest_audio_bytes" not in st.session_state:
        st.session_state.latest_audio_bytes = None


def apply_dawai_styles(is_urdu: bool, is_elderly: bool) -> None:
    """Apply DawaYaad teal/mint hackathon theme, plus RTL & Noto Nastaliq Urdu for Urdu mode."""
    direction = "rtl" if is_urdu else "ltr"
    align = "right" if is_urdu else "left"
    font_family = "'Noto Nastaliq Urdu', serif" if is_urdu else "'Inter', 'Segoe UI', sans-serif"
    base_size = "21px" if is_elderly else "16px"
    btn_size = "1.25rem" if is_elderly else "1.05rem"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;700&display=swap');

        .stApp {{
            background-color: #FFFFFF;
            direction: {direction};
            text-align: {align};
            font-family: {font_family} !important;
        }}
        html, body, [class*="css"] {{
            font-size: {base_size};
            font-family: {font_family} !important;
            color: #0F172A;
            {"line-height: 2.1;" if is_urdu else ""}
        }}

        /* Mint-bordered cards matching the hackathon prototype */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            border: 1.5px solid #80E5D5 !important;
            border-radius: 16px !important;
            background-color: #FFFFFF !important;
            box-shadow: 0 2px 12px rgba(0, 123, 110, 0.06) !important;
            padding: 1rem !important;
        }}

        /* Primary teal buttons (#007B6E) */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {{
            background-color: #007B6E !important;
            border-color: #007B6E !important;
            color: #FFFFFF !important;
            border-radius: 12px !important;
            font-size: {btn_size} !important;
            font-weight: 600 !important;
            padding: 0.7rem 1.2rem !important;
            width: 100%;
            font-family: {font_family} !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: #006257 !important;
            border-color: #006257 !important;
        }}

        /* Secondary outline buttons */
        .stButton > button[kind="secondary"],
        .stFormSubmitButton > button[kind="secondary"] {{
            background-color: #F0FDFA !important;
            border: 1.5px solid #80E5D5 !important;
            color: #007B6E !important;
            border-radius: 12px !important;
            font-size: {btn_size} !important;
            font-weight: 600 !important;
            padding: 0.6rem 1rem !important;
            width: 100%;
            font-family: {font_family} !important;
        }}

        /* Large green "I took it" button inside .took-it-btn wrapper */
        .took-it-btn .stButton > button {{
            background-color: #16A34A !important;
            border-color: #16A34A !important;
            color: #FFFFFF !important;
            font-size: 1.5rem !important;
            padding: 1rem 1.5rem !important;
            border-radius: 14px !important;
        }}
        .took-it-btn .stButton > button:hover {{
            background-color: #15803D !important;
            border-color: #15803D !important;
        }}

        /* Header logo & card text helpers */
        .dy-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding-bottom: 6px;
        }}
        .dy-badge {{
            background-color: #007B6E;
            color: #FFFFFF;
            font-weight: 700;
            font-size: 1.2rem;
            width: 46px;
            height: 46px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            font-family: 'Inter', sans-serif !important;
        }}
        .dy-title {{
            font-size: 1.5rem;
            font-weight: 700;
            color: #0F172A;
            margin: 0;
            line-height: 1.3;
        }}
        .dy-tagline {{
            font-size: 0.88rem;
            color: #64748B;
            margin: 0;
        }}
        .dy-center {{
            text-align: center;
        }}
        .dy-time-big {{
            font-size: 2.6rem;
            font-weight: 800;
            color: #0F172A;
            letter-spacing: 1px;
            font-family: 'Inter', sans-serif !important;
            margin: 0.25rem 0;
        }}
        .dy-count-pill {{
            display: inline-block;
            background-color: #ECFDF5;
            color: #007B6E;
            border: 1px solid #80E5D5;
            border-radius: 999px;
            padding: 2px 12px;
            font-weight: 700;
            font-size: 0.9rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def play_voice_reminder(medicine: Medicine, language: str) -> None:
    """Generate and store voice audio + text for a medicine reminder."""
    text = build_reminder_text(medicine, language)
    mp3_path = asyncio.run(speak_with_fallback(text, language))
    st.session_state.latest_reminder_text = text
    st.session_state.latest_audio_bytes = Path(mp3_path).read_bytes()


def get_next_medicine(
    medicines: list[Medicine],
    now: datetime,
    taken_doses: set[tuple[str, str]],
) -> Optional[tuple[Medicine, str]]:
    """Return the next (Medicine, 'HH:MM') dose not yet marked as taken."""
    all_slots: list[tuple[str, Medicine]] = []
    for med in medicines:
        for time_str in med.times:
            if (med.name, time_str) not in taken_doses:
                all_slots.append((time_str, med))

    if not all_slots:
        return None

    all_slots.sort(key=lambda item: item[0])
    current_hhmm = now.strftime("%H:%M")

    for time_str, med in all_slots:
        if time_str >= current_hhmm:
            return (med, time_str)
    first_time, first_med = all_slots[0]
    return (first_med, first_time)


init_session_state()
manager: ScheduleManager = st.session_state.manager
lang_code: str = st.session_state.lang_code
t = TRANSLATIONS[lang_code]
is_elderly_mode = st.session_state.role == "elderly"

apply_dawai_styles(is_urdu=(lang_code == "ur"), is_elderly=is_elderly_mode)

# ------------------------------------------------------------------------------
# TOP HEADER BAR: DY Logo + DawaYaad + Caregiver/Elderly Switch + Language Toggle
# ------------------------------------------------------------------------------
col_brand, col_switches = st.columns([1.15, 1.35])

with col_brand:
    st.markdown(
        f"""
        <div class="dy-header">
            <div class="dy-badge">DY</div>
            <div>
                <div class="dy-title">{t["app_name"]}</div>
                <div class="dy-tagline">{t["tagline"]}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_switches:
    sw_col1, sw_col2, sw_col3 = st.columns([1.1, 1.0, 0.9])
    with sw_col1:
        if st.button(
            t["caregiver_role"],
            type="primary" if not is_elderly_mode else "secondary",
            key="switch_caregiver",
        ):
            st.session_state.role = "caregiver"
            st.rerun()
    with sw_col2:
        if st.button(
            t["elderly_role"],
            type="primary" if is_elderly_mode else "secondary",
            key="switch_elderly",
        ):
            st.session_state.role = "elderly"
            st.rerun()
    with sw_col3:
        toggle_label = "اردو" if lang_code == "en" else "English"
        if st.button(toggle_label, type="secondary", key="toggle_lang"):
            st.session_state.lang_code = "ur" if lang_code == "en" else "en"
            st.rerun()

# Safety banner
st.warning(t["not_medical_advice"])

saved_medicines = manager.list_all()

# ==============================================================================
# CAREGIVER PANEL
# ==============================================================================
if not is_elderly_mode:
    with st.container(border=True):
        st.subheader(t["scan_header"])
        st.caption(t["scan_subtitle"])

        col_photo, col_audio = st.columns(2)
        with col_photo:
            input_method = st.radio(
                t["input_method_label"],
                options=[t["upload_option"], t["camera_option"]],
                horizontal=True,
            )
            uploaded_image = None
            if input_method == t["upload_option"]:
                uploaded_image = st.file_uploader(
                    t["upload_label"],
                    type=["jpg", "jpeg", "png", "webp"],
                )
            else:
                uploaded_image = st.camera_input(t["camera_label"])

        with col_audio:
            recorded_audio = st.audio_input(t["audio_label"])

        if uploaded_image is not None:
            if st.button(t["read_photo_btn"], type="primary"):
                with st.spinner(t["reading_spinner"]):
                    try:
                        image_bytes = uploaded_image.getvalue()
                        mime_type = uploaded_image.type or "image/jpeg"
                        audio_bytes = (
                            recorded_audio.getvalue() if recorded_audio is not None else None
                        )
                        audio_mime = (
                            (recorded_audio.type or "audio/wav")
                            if recorded_audio is not None
                            else "audio/wav"
                        )
                        scanned_med = asyncio.run(
                            read_medicine_image(
                                image_bytes,
                                mime_type,
                                audio_bytes=audio_bytes,
                                audio_mime_type=audio_mime,
                            )
                        )
                        st.session_state.draft_medicine = scanned_med
                        st.success(t["scan_success"])
                    except Exception as err:
                        st.error(f"{t['scan_error']} {err}")

    # Editable confirmation form (nothing is saved until Confirm)
    if st.session_state.draft_medicine is not None:
        draft: Medicine = st.session_state.draft_medicine
        with st.container(border=True):
            st.subheader(t["review_header"])
            with st.form("confirm_medicine_form"):
                name = st.text_input(t["med_name_label"], value=draft.name)
                dose = st.text_input(t["dose_label"], value=draft.dose)
                times_per_day = st.number_input(
                    t["times_per_day_label"],
                    min_value=1,
                    max_value=6,
                    value=draft.times_per_day,
                    step=1,
                )
                times_str = st.text_input(
                    t["times_label"],
                    value=", ".join(draft.times),
                )
                instructions = st.text_input(
                    t["instructions_label"],
                    value=draft.instructions or "",
                )

                col_confirm, col_cancel = st.columns(2)
                confirm_clicked = col_confirm.form_submit_button(
                    t["confirm_btn"], type="primary"
                )
                cancel_clicked = col_cancel.form_submit_button(
                    t["discard_btn"], type="secondary"
                )

            if confirm_clicked:
                try:
                    parsed_times = [item.strip() for item in times_str.split(",") if item.strip()]
                    confirmed_med = Medicine(
                        name=name.strip(),
                        dose=dose.strip(),
                        times_per_day=int(times_per_day),
                        times=parsed_times,
                        instructions=instructions.strip() or None,
                    )
                    manager.add(confirmed_med)
                    st.session_state.draft_medicine = None
                    st.success(f"{t['saved_msg']} {confirmed_med.name}!")
                    st.rerun()
                except ValidationError as err:
                    st.error(f"{t['form_error']}\n{err}")

            if cancel_clicked:
                st.session_state.draft_medicine = None
                st.rerun()

    # Saved medicines card with count pill and Delete buttons
    with st.container(border=True):
        hdr_col1, hdr_col2 = st.columns([4, 1])
        with hdr_col1:
            st.subheader(t["saved_header"])
        with hdr_col2:
            st.markdown(
                f"<div style='text-align:center; padding-top:8px;'>"
                f"<span class='dy-count-pill'>{len(saved_medicines)}</span></div>",
                unsafe_allow_html=True,
            )

        if not saved_medicines:
            st.info(t["no_medicines"])
        else:
            for idx, med in enumerate(saved_medicines):
                with st.container(border=True):
                    col_info, col_del = st.columns([3, 1])
                    with col_info:
                        st.markdown(f"**{med.name}** — {med.dose}")
                        st.write(
                            f"{t['times_prefix']} {', '.join(med.times)} "
                            f"({med.times_per_day} {t['per_day_suffix']})"
                        )
                        if med.instructions:
                            st.write(f"{t['notes_prefix']} {med.instructions}")
                    with col_del:
                        if st.button(
                            t["delete_btn"], key=f"delete_med_{idx}", type="secondary"
                        ):
                            manager.delete(idx)
                            st.rerun()

# ==============================================================================
# ELDERLY PANEL (Simple, huge fonts, big buttons)
# ==============================================================================
else:
    now = datetime.now()

    # Card 1: Current Time
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="dy-center">
                <div style="color:#64748B; font-size:0.9rem; font-weight:600;">
                    {t["current_time_label"]}
                </div>
                <div class="dy-time-big">{now.strftime("%I:%M:%S %p")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Card 2: Next Medicine & large green "I took it" button
    next_dose = get_next_medicine(saved_medicines, now, st.session_state.taken_doses)
    with st.container(border=True):
        st.markdown(
            f"<div class='dy-center'><h2>💊 {t['next_medicine_header']}</h2></div>",
            unsafe_allow_html=True,
        )
        if not saved_medicines:
            st.info(t["no_medicines"])
        elif next_dose is None:
            st.success(f"🎉 {t['all_done_msg']}")
        else:
            next_med, next_time = next_dose
            st.markdown(
                f"""
                <div class="dy-center" style="padding: 0.5rem 0 1rem 0;">
                    <div style="font-size:2.1rem; font-weight:800; color:#007B6E;">
                        {next_med.name}
                    </div>
                    <div style="font-size:1.4rem; font-weight:600; color:#1E293B;">
                        {next_med.dose}
                    </div>
                    <div style="font-size:1.4rem; color:#0F172A; margin-top:0.4rem;">
                        ⏰ {t["time_label"]}: <strong>{next_time}</strong>
                    </div>
                    {f"<div style='font-size:1.1rem; color:#64748B; margin-top:0.3rem;'>{next_med.instructions}</div>" if next_med.instructions else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div class="took-it-btn">', unsafe_allow_html=True)
            if st.button(f"✅ {t['took_it_btn']}", key="elderly_took_it"):
                dose_key = (next_med.name, next_time)
                st.session_state.taken_doses.add(dose_key)
                st.session_state.already_fired.add(dose_key)
                st.success(f"{t['took_it_success']} ({next_med.name} — {next_time})")
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    # Card 3: Voice Reminders (Start / Stop + Test + Auto-play)
    with st.container(border=True):
        st.markdown(
            f"<div class='dy-center'><p style='font-size:1.1rem;'>{t['voice_prompt_title']}</p></div>",
            unsafe_allow_html=True,
        )
        col_start, col_test = st.columns(2)
        with col_start:
            if not st.session_state.reminders_active:
                if st.button(t["start_reminders_btn"], type="primary", key="start_rem"):
                    st.session_state.reminders_active = True
                    st.rerun()
            else:
                if st.button(t["stop_reminders_btn"], type="secondary", key="stop_rem"):
                    st.session_state.reminders_active = False
                    st.rerun()

        with col_test:
            if st.button(t["test_reminder_btn"], type="secondary", key="test_rem"):
                sample_med = (
                    next_dose[0]
                    if next_dose is not None
                    else (
                        saved_medicines[0]
                        if saved_medicines
                        else Medicine(
                            name="Panadol",
                            dose="1 tablet",
                            times_per_day=1,
                            times=["09:00"],
                            instructions="Take after meals",
                        )
                    )
                )
                with st.spinner(t["voice_spinner"]):
                    play_voice_reminder(sample_med, lang_code)

        if st.session_state.reminders_active:
            st.success(f"🟢 {t['reminders_on']}")
            st_autorefresh(interval=10000, key="dawai_yaad_autorefresh")

            for med, time_str in upcoming_reminders(
                saved_medicines, datetime.now(), st.session_state.already_fired
            ):
                st.session_state.already_fired.add((med.name, time_str))
                play_voice_reminder(med, lang_code)

        if st.session_state.latest_audio_bytes is not None:
            st.info(f"🗣️ {st.session_state.latest_reminder_text}")
            st.audio(st.session_state.latest_audio_bytes, format="audio/mp3", autoplay=True)
