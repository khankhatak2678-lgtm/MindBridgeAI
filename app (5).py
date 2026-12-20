"""
MindBridge AI — educational, non-diagnostic mental-health check-in prototype.

Demo-only safeguards:
- Synthetic/demo information only. Never enter real patient data.
- Not a diagnostic, screening, suicide-risk, or clinical decision tool.
- AI-generated drafts must be reviewed by a qualified professional.
- No image/video emotion recognition is implemented.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import streamlit as st

try:
    from google import genai
except ImportError:
    genai = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None


APP_DIR = Path(__file__).parent
KB_PATH = APP_DIR / "knowledge_base" / "mse_clinical_standards.txt"
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_CONTEXT_CHARS = 18_000

st.set_page_config(
    page_title="MindBridge AI",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .main .block-container {max-width: 1120px; padding-top: 2rem;}
      .hero {padding: 1.35rem 1.5rem; border-radius: 16px;
             background: linear-gradient(120deg,#eaf3ff,#f4efff);
             border: 1px solid #dce6f5; margin-bottom: 1rem;}
      .muted {color: #586579; font-size: .92rem;}
      .notice {padding: .9rem 1rem; border-radius: 10px;
               background: #fff8e7; border: 1px solid #f0d99b;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
      <h1 style="margin:0;color:#17345b;">🧠 MindBridge AI</h1>
      <p style="margin:.45rem 0 0;color:#344b69;">
        Educational check-in · Structured intake-note draft · Human review
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.warning(
    "Hackathon/demo prototype only. Use synthetic information, not real patient "
    "details, identifiable images, medical records, or information about another person."
)

with st.sidebar:
    st.header("Prototype settings")
    api_key_input = st.text_input(
        "Gemini API key",
        type="password",
        help="Optional. Prefer Streamlit secrets or an environment variable.",
    )
    st.caption("The key is used only for this session and is not written to a file.")
    st.divider()
    st.subheader("Knowledge base")
    st.caption("The local public-guidance text file is loaded automatically.")
    guideline_pdf = st.file_uploader(
        "Optional public guideline PDF",
        type=["pdf"],
        help="Upload public guidelines only. Do not upload patient files.",
    )
    st.divider()
    st.caption(f"Model setting: `{MODEL_NAME}`")
    st.caption("Change it with the GEMINI_MODEL environment variable if needed.")


def read_knowledge_base() -> str:
    if KB_PATH.exists():
        try:
            return KB_PATH.read_text(encoding="utf-8", errors="replace")[:MAX_CONTEXT_CHARS]
        except OSError:
            return ""
    return (
        "Use standard MSE domain distinctions. Separate direct observation from "
        "self-report. Do not infer diagnosis, risk, or internal emotional state."
    )


def extract_public_pdf(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    if PdfReader is None:
        st.warning("PDF support is unavailable. Install pypdf to enable PDF text extraction.")
        return ""
    try:
        reader = PdfReader(uploaded_file)
        chunks = []
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
        return "\n".join(chunks)[:MAX_CONTEXT_CHARS]
    except Exception as exc:
        st.warning(f"Could not read that PDF: {exc}")
        return ""


def get_api_key() -> Optional[str]:
    if api_key_input.strip():
        return api_key_input.strip()
    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return os.getenv("GEMINI_API_KEY")


def call_gemini(prompt: str) -> str:
    key = get_api_key()
    if not key:
        raise RuntimeError("Add a Gemini API key in the sidebar or GEMINI_API_KEY environment variable.")
    if genai is None:
        raise RuntimeError("Google GenAI package is missing. Install requirements.txt.")
    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    answer = getattr(response, "text", None)
    if not answer:
        raise RuntimeError("The model returned an empty response.")
    return answer


def clean_text(value: str, limit: int = 1200) -> str:
    value = re.sub(r"\s+", " ", (value or "").strip())
    return value[:limit]


# Keep the session workspace intentionally temporary.
if "checkin" not in st.session_state:
    st.session_state.checkin = None
if "draft" not in st.session_state:
    st.session_state.draft = None

st.subheader("1. Demo consent")
consent = st.checkbox(
    "I understand this is an educational demonstration using synthetic/demo data. "
    "It does not diagnose, assess suicide risk, or replace professional care."
)

if not consent:
    st.info("Please review and accept the demo limitations to open the sample check-in.")
    st.stop()

st.subheader("2. Structured check-in")
st.markdown(
    '<p class="muted">Use a fictional example. Avoid names, phone numbers, addresses, '
    'school identifiers, or any other identifying details.</p>',
    unsafe_allow_html=True,
)

with st.form("checkin_form"):
    left, right = st.columns(2)
    with left:
        demo_code = st.text_input("Anonymous demo code", value="DEMO-001", max_chars=24)
        age_band = st.selectbox(
            "Age band (demo only)",
            ["Prefer not to say", "Under 18", "18–24", "25–34", "35–44", "45+"],
        )
        main_concern = st.text_area(
            "What has been difficult lately?",
            placeholder="Example: Feeling under pressure about upcoming exams.",
            max_chars=1200,
        )
        duration = st.selectbox(
            "How long has this been going on?",
            ["Not sure", "A few days", "About two weeks", "Several weeks", "Several months"],
        )
        mood = st.multiselect(
            "Feelings experienced (select any)",
            ["Stressed", "Low", "Worried/anxious", "Irritable", "Overwhelmed", "Okay/mostly usual", "Other"],
        )
    with right:
        sleep = st.selectbox(
            "Recent sleep pattern",
            ["Not sure", "Usually restful", "A little less than usual", "Much less than usual", "Difficulty falling/staying asleep"],
        )
        energy = st.selectbox(
            "Energy level",
            ["About usual", "A little lower", "Much lower", "Varies a lot", "Not sure"],
        )
        focus = st.selectbox(
            "Concentration",
            ["About usual", "Sometimes difficult", "Often difficult", "Very difficult", "Not sure"],
        )
        appetite = st.selectbox(
            "Appetite / regular meals",
            ["About usual", "A little changed", "Often missing meals", "Much more difficult than usual", "Prefer not to say"],
        )
        functioning = st.multiselect(
            "Areas affected",
            ["Studies/work", "Daily routine", "Relationships/social time", "Self-care", "None noticed", "Other"],
        )
    support = st.text_area(
        "What support or changes might help?",
        placeholder="Example: A more regular routine and talking with a trusted person.",
        max_chars=1000,
    )
    safety_check = st.radio(
        "Do you feel in immediate danger, or are you worried you may not be able to stay safe right now?",
        ["No", "Yes", "Not sure", "Prefer not to answer"],
        horizontal=True,
    )
    submitted = st.form_submit_button("Save demo check-in", type="primary", use_container_width=True)

if submitted:
    if not clean_text(main_concern):
        st.error("Please add a short fictional example concern before saving.")
    else:
        st.session_state.checkin = {
            "code": clean_text(demo_code, 24) or "DEMO-001",
            "age_band": age_band,
            "main_concern": clean_text(main_concern),
            "duration": duration,
            "mood": mood,
            "sleep": sleep,
            "energy": energy,
            "focus": focus,
            "appetite": appetite,
            "functioning": functioning,
            "support": clean_text(support),
            "safety_check": safety_check,
            "created": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }
        st.session_state.draft = None
        st.success("Demo check-in saved in temporary session memory.")

data = st.session_state.checkin
if data:
    st.divider()
    st.subheader("3. Check-in overview")
    a, b, c = st.columns(3)
    a.metric("Duration", data["duration"])
    b.metric("Concentration", data["focus"])
    c.metric("Energy", data["energy"])
    st.write("**Main concern:**", data["main_concern"])
    st.write("**Feelings:**", ", ".join(data["mood"]) if data["mood"] else "Not selected")
    st.write("**Areas affected:**", ", ".join(data["functioning"]) if data["functioning"] else "Not selected")
    st.write("**Support ideas:**", data["support"] or "Not provided")

    if data["safety_check"] in ("Yes", "Not sure"):
        st.error(
            "Please pause the demo and involve a trusted adult or qualified human professional "
            "now. If there is immediate danger, contact local emergency services. In Pakistan, "
            "Rescue 1122 may be available in your area. This app cannot assess or manage a crisis."
        )
    elif data["safety_check"] == "Prefer not to answer":
        st.info(
            "No safety conclusion can be drawn from a skipped answer. A qualified person should "
            "check in directly and supportively."
        )
    else:
        st.caption(
            "A 'No' answer to one question does not establish safety or rule out risk."
        )

    st.divider()
    st.subheader("4. Generate a non-diagnostic intake-note draft")
    st.caption(
        "The AI feature sends the submitted demo answers and the selected public-guideline "
        "context to Gemini. Do not proceed with real or identifiable information."
    )

    pdf_text = extract_public_pdf(guideline_pdf)
    knowledge = read_knowledge_base()
    if pdf_text:
        knowledge = (knowledge + "\n\nPUBLIC PDF EXTRACT:\n" + pdf_text)[:MAX_CONTEXT_CHARS]

    if st.button("Generate draft with Gemini", type="primary", use_container_width=True):
        prompt = f"""
You are helping create an educational, non-diagnostic intake-note draft for a hackathon demo.
Use only the supplied synthetic check-in data and public guidance context.

STRICT SAFETY AND SCOPE:
- Do not diagnose, assign a disorder, predict outcomes, or claim the person is safe.
- Do not calculate or imply PHQ-9/GAD-7 scores; these were not administered.
- Clearly label all information as self-reported.
- Do not infer appearance, affect, speech, perception, judgment, or other unassessed MSE domains.
- Do not interpret a still image or video; none is provided.
- Mention that one brief safety response cannot rule out risk.
- If the answer is Yes or Not sure, recommend immediate human support and local emergency help if danger is immediate. Do not provide a risk rating.
- Keep language neutral, respectful, concise, and suitable for clinician review.
- State that this is not a clinical record and requires qualified human review.
- Do not add facts that are not in the data.

OUTPUT HEADINGS:
1. Purpose and limitations
2. Presenting concerns (self-report)
3. MSE-informed domains (reported information only)
4. Functioning and context
5. Safety limitation and appropriate human follow-up
6. Items for clinician clarification
7. Non-diagnostic summary

SYNTHETIC CHECK-IN DATA:
{data}

PUBLIC KNOWLEDGE CONTEXT (reference only; do not treat as patient evidence):
{knowledge[:MAX_CONTEXT_CHARS]}
"""
        with st.spinner("Creating a cautious draft..."):
            try:
                st.session_state.draft = call_gemini(prompt)
            except Exception as exc:
                st.error(f"Could not generate the draft: {exc}")

    if st.session_state.draft:
        st.markdown("### Generated draft — human review required")
        st.markdown(st.session_state.draft)
        st.download_button(
            "Download draft as text",
            data=st.session_state.draft,
            file_name=f"{data['code']}_intake_note_draft.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()
    st.subheader("5. Demo workspace controls")
    if st.button("Clear this session's check-in and draft"):
        st.session_state.checkin = None
        st.session_state.draft = None
        st.rerun()

st.divider()
st.markdown(
    """
    <div class="notice">
      <strong>Important:</strong> This prototype is not a medical device, validated screening
      instrument, suicide-risk assessment, diagnostic system, or production clinical record
      platform. Session data is temporary and is not a secure patient database. Do not use it
      with real patients. Before any real-world use, obtain clinical governance, privacy/security
      and legal review, validated workflows, monitoring, and emergency escalation arrangements.
    </div>
    """,
    unsafe_allow_html=True,
)
