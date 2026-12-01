'''import streamlit as st
import joblib
import pandas as pd

model = joblib.load("model.pkl")

THRESHOLD = 0.5

st.title("Appointment No-Show Risk Predictor")

age = st.number_input("Age", min_value=0, max_value=115, value=30)
gender = st.selectbox("Gender", ["Female", "Male"])
scholarship = st.checkbox("Enrolled in welfare program")
hypertension = st.checkbox("Hypertension")
diabetes = st.checkbox("Diabetes")
alcoholism = st.checkbox("Alcoholism")
handcap = st.number_input("Handcap level", min_value=0, max_value=4, value=0)
sms = st.checkbox("Reminder SMS sent")
wait_days = st.number_input("Days between booking and appointment", min_value=0, max_value=200, value=5)

row = pd.DataFrame(
    [[age, 1 if gender == "Female" else 0, int(scholarship), int(hypertension),
      int(diabetes), int(alcoholism), handcap, int(sms), wait_days]],
    columns=["Age","Gender","Scholarship","Hipertension","Diabetes",
             "Alcoholism","Handcap","SMS_received","wait_days"],
)

if st.button("Check risk"):
    risk = model.predict_proba(row)[0][1]
    st.write(f"No-show risk: {risk:.0%}")

    if risk >= THRESHOLD:
        st.warning("High risk: put a patient on the waiting list and confirm by phone this morning.")
    else:
        st.success("Low risk.")'''

















import joblib
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="City Care Clinic — Visual Novel Triage",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource
def load_model():
    return joblib.load("model.pkl")


model = load_model()
THRESHOLD = 0.50

st.markdown(
    """<style>
header[data-testid="stHeader"], footer, #MainMenu {
    visibility: hidden;
    height: 0;
}
.stApp {
    background: radial-gradient(circle at top, #252a40 0%, #141724 100%);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}
.block-container {
    padding: 1rem 2rem 1.5rem 2rem !important;
    max-width: 1220px !important;
}
.vn-scene {
    position: relative;
    width: 100%;
    height: 360px;
    border-radius: 18px 18px 0 0;
    border: 3px solid #6b4c35;
    border-bottom: none;
    background:
        radial-gradient(circle at 22% 28%, rgba(255, 248, 231, 0.9) 0%, rgba(255, 248, 231, 0) 42%),
        linear-gradient(180deg, #dce8e4 0%, #efe6d8 64%, #c9b59c 64%, #b39b7d 100%);
    overflow: hidden;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
}
.clinic-window {
    position: absolute;
    top: 34px;
    left: 54px;
    width: 210px;
    height: 135px;
    background: linear-gradient(180deg, #b8dce8 0%, #e4f1f5 100%);
    border: 5px solid #7c5c43;
    border-radius: 8px;
    box-shadow: inset 0 0 18px rgba(255,255,255,0.7);
}
.clinic-window::after {
    content: "";
    position: absolute;
    left: 50%;
    top: 0;
    width: 4px;
    height: 100%;
    background: #7c5c43;
}
.clinic-board {
    position: absolute;
    top: 44px;
    right: 54px;
    width: 220px;
    background: #faf3e8;
    border: 3px solid #7c5c43;
    border-radius: 10px;
    padding: 10px 14px;
    color: #2c211b;
    font-size: 0.84rem;
    box-shadow: 0 6px 14px rgba(0,0,0,0.12);
}
.hud-bar {
    position: absolute;
    top: 14px;
    left: 18px;
    display: flex;
    gap: 10px;
    z-index: 5;
}
.hud-chip {
    background: rgba(35, 25, 20, 0.86);
    color: #fdf6ec;
    border: 1.5px solid #d4a373;
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.2px;
}
.character-stage {
    position: absolute;
    bottom: -6px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 3;
}
.vn-dialogue {
    background: linear-gradient(180deg, #fdf8f0 0%, #f4eadc 100%);
    border: 3px solid #6b4c35;
    border-radius: 0 0 18px 18px;
    padding: 20px 28px 18px 28px;
    color: #231914;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.5);
    margin-bottom: 14px;
}
.vn-nameplate {
    display: inline-block;
    background: #2a6f68;
    color: #ffffff;
    font-weight: 700;
    font-size: 0.92rem;
    padding: 4px 16px;
    border-radius: 8px;
    margin-bottom: 10px;
    letter-spacing: 0.3px;
}
.vn-text {
    font-size: 1.15rem;
    line-height: 1.55;
    color: #231914;
    font-weight: 500;
    margin: 0;
}
.vn-followup-warn {
    margin-top: 12px;
    background: #f9e3d4;
    border-left: 5px solid #c85a32;
    padding: 10px 14px;
    border-radius: 8px;
    color: #4a1c0b;
    font-size: 0.98rem;
    font-weight: 600;
}
.vn-followup-safe {
    margin-top: 12px;
    background: #d9efe9;
    border-left: 5px solid #2a6f68;
    padding: 10px 14px;
    border-radius: 8px;
    color: #103834;
    font-size: 0.98rem;
    font-weight: 600;
}
div[data-testid="stNumberInput"] label,
div[data-testid="stRadio"] > label {
    color: #f5ebe0 !important;
    font-weight: 600 !important;
    font-size: 0.98rem !important;
}
div[data-testid="stRadio"] div[role="radiogroup"] label {
    background: #262b40;
    border: 1.5px solid #525b7a;
    padding: 8px 18px;
    border-radius: 10px;
    color: #f8fafc !important;
    margin-right: 10px;
}
div[data-testid="stButton"] button[kind="primary"] {
    background: #c85a32 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    padding: 0.55rem 1.2rem !important;
}
div[data-testid="stButton"] button[kind="primary"]:hover {
    background: #b04a25 !important;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: #2a3047 !important;
    color: #f1f5f9 !important;
    border: 1.5px solid #64748b !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.2rem !important;
}
</style>""",
    unsafe_allow_html=True,
)

defaults = {
    "q_step": 1,
    "age": 25,
    "gender": "Female",
    "wait_days": 5,
    "sms": "Yes",
    "scholarship": "No",
    "hypertension": "No",
    "diabetes": "No",
    "alcoholism": "No",
    "handcap": 0,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

step = st.session_state.q_step
total_q = 9

NURSE_SVG = (
    '<svg width="260" height="295" viewBox="0 0 260 295" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M68 115 C58 175, 62 235, 76 268 L184 268 C198 235, 202 175, 192 115 Z" fill="#3b261d"/>'
    '<path d="M52 295 C56 232, 86 206, 130 206 C174 206, 204 232, 208 295 Z" fill="#f8fafc" stroke="#cbd5e1" stroke-width="2.5"/>'
    '<path d="M104 208 L130 258 L156 208 Z" fill="#2a6f68"/>'
    '<path d="M96 212 C92 248, 108 268, 130 268 C152 268, 168 248, 164 212" fill="none" stroke="#334155" stroke-width="5" stroke-linecap="round"/>'
    '<circle cx="130" cy="272" r="9" fill="#94a3b8" stroke="#334155" stroke-width="3"/>'
    '<rect x="116" y="176" width="28" height="34" rx="10" fill="#f6c7a9"/>'
    '<path d="M84 114 C84 74, 176 74, 176 114 C176 158, 156 184, 130 184 C104 184, 84 158, 84 114 Z" fill="#fde0cc"/>'
    '<ellipse cx="101" cy="144" rx="10" ry="5" fill="#f4978e" opacity="0.55"/>'
    '<ellipse cx="159" cy="144" rx="10" ry="5" fill="#f4978e" opacity="0.55"/>'
    '<ellipse cx="109" cy="128" rx="7.5" ry="9" fill="#1e293b"/>'
    '<ellipse cx="151" cy="128" rx="7.5" ry="9" fill="#1e293b"/>'
    '<circle cx="111.5" cy="125" r="2.6" fill="#ffffff"/>'
    '<circle cx="153.5" cy="125" r="2.6" fill="#ffffff"/>'
    '<path d="M98 114 Q109 109 119 114" fill="none" stroke="#3b261d" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M141 114 Q151 109 162 114" fill="none" stroke="#3b261d" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M120 154 Q130 163 140 154" fill="none" stroke="#b5524c" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M80 118 C82 72, 178 72, 180 118 C168 96, 152 94, 138 112 C128 96, 114 96, 102 114 C94 100, 86 104, 80 118 Z" fill="#4a3025"/>'
    '<path d="M94 76 L104 48 L156 48 L166 76 Z" fill="#ffffff" stroke="#cbd5e1" stroke-width="2"/>'
    '<rect x="126" y="55" width="8" height="16" rx="1.5" fill="#c85a32"/>'
    '<rect x="122" y="59" width="16" height="8" rx="1.5" fill="#c85a32"/>'
    "</svg>"
)

questions = {
    1: (
        "Nurse Maya • Question 1 of 9",
        "\"Welcome to City Care Clinic! I'm Nurse Maya. Let's check this appointment together—first, how old is the patient?\"",
    ),
    2: (
        "Nurse Maya • Question 2 of 9",
        "\"Got it. And what gender is listed on the patient's registration card?\"",
    ),
    3: (
        "Nurse Maya • Question 3 of 9",
        "\"Let me glance at the calendar... how many days are there between the booking date and the appointment date?\"",
    ),
    4: (
        "Nurse Maya • Question 4 of 9",
        "\"Did our desk send a reminder SMS to this patient before their visit?\"",
    ),
    5: (
        "Nurse Maya • Question 5 of 9",
        "\"Next check on the form: is the patient enrolled in a welfare support program (Scholarship)?\"",
    ),
    6: (
        "Nurse Maya • Question 6 of 9",
        "\"Looking at the medical notes now—does the patient have Hypertension?\"",
    ),
    7: (
        "Nurse Maya • Question 7 of 9",
        "\"What about Diabetes—is that marked on their chart?\"",
    ),
    8: (
        "Nurse Maya • Question 8 of 9",
        "\"Almost through the chart! Is Alcoholism noted on the patient's record?\"",
    ),
    9: (
        "Nurse Maya • Question 9 of 9",
        "\"Final detail before I calculate the risk—what handicap level (0 to 4) is recorded?\"",
    ),
}

hud_status = f"Clue {step} of {total_q}" if step <= total_q else "Check-In Complete"
board_summary = (
    f"<strong>Patient Log</strong><br>"
    f"Age: {st.session_state.age} • {st.session_state.gender}<br>"
    f"Wait Gap: {st.session_state.wait_days} days<br>"
    f"Reminder SMS: {st.session_state.sms}"
)

if step <= total_q:
    speaker, line = questions[step]
    dialogue_html = (
        f'<div class="vn-dialogue">'
        f'<div class="vn-nameplate">{speaker}</div>'
        f'<p class="vn-text">{line}</p>'
        f"</div>"
    )
else:
    row = pd.DataFrame(
        [
            [
                st.session_state.age,
                1 if st.session_state.gender == "Female" else 0,
                1 if st.session_state.scholarship == "Yes" else 0,
                1 if st.session_state.hypertension == "Yes" else 0,
                1 if st.session_state.diabetes == "Yes" else 0,
                1 if st.session_state.alcoholism == "Yes" else 0,
                st.session_state.handcap,
                1 if st.session_state.sms == "Yes" else 0,
                st.session_state.wait_days,
            ]
        ],
        columns=[
            "Age",
            "Gender",
            "Scholarship",
            "Hipertension",
            "Diabetes",
            "Alcoholism",
            "Handcap",
            "SMS_received",
            "wait_days",
        ],
    )
    risk = float(model.predict_proba(row)[0][1])

    if risk >= THRESHOLD:
        dialogue_html = (
            f'<div class="vn-dialogue">'
            f'<div class="vn-nameplate">Nurse Maya • Triage Result</div>'
            f'<p class="vn-text">"Thank you for going through all nine details with me! Our model estimates a <strong>{risk:.0%} no-show risk</strong> for this slot (above our 50% threshold)."</p>'
            f'<div class="vn-followup-warn">📣 "I\'ll notify you later! I\'m adding a backup patient to the waiting list and will give both of you a quick confirmation call in the morning before locking in the doctor\'s schedule. Take care!"</div>'
            f"</div>"
        )
    else:
        dialogue_html = (
            f'<div class="vn-dialogue">'
            f'<div class="vn-nameplate">Nurse Maya • Triage Result</div>'
            f'<p class="vn-text">"Thank you for answering everything! This booking shows a <strong>{risk:.0%} no-show risk</strong> (below our 50% threshold), so attendance looks reliable."</p>'
            f'<div class="vn-followup-safe">🌿 "No extra follow-up call needed from my side—your slot is confirmed as normal, and I\'ll only notify you if anything changes. Have a wonderful day!"</div>'
            f"</div>"
        )

full_html = (
    f'<div class="vn-scene">'
    f'<div class="hud-bar">'
    f'<span class="hud-chip">🏥 City Care Reception</span>'
    f'<span class="hud-chip">{hud_status}</span>'
    f'<span class="hud-chip">Random Forest • Threshold 0.50</span>'
    f"</div>"
    f'<div class="clinic-window"></div>'
    f'<div class="clinic-board">{board_summary}</div>'
    f'<div class="character-stage">{NURSE_SVG}</div>'
    f"</div>"
    f"{dialogue_html}"
)

st.markdown(full_html, unsafe_allow_html=True)

if step == 1:
    st.session_state.age = st.number_input("Enter patient age (years)", 0, 115, st.session_state.age)
elif step == 2:
    st.session_state.gender = st.radio(
        "Select gender", ["Female", "Male"], index=0 if st.session_state.gender == "Female" else 1, horizontal=True
    )
elif step == 3:
    st.session_state.wait_days = st.number_input(
        "Enter days between booking and appointment", 0, 250, st.session_state.wait_days
    )
elif step == 4:
    st.session_state.sms = st.radio(
        "Was a reminder SMS sent?", ["Yes", "No"], index=0 if st.session_state.sms == "Yes" else 1, horizontal=True
    )
elif step == 5:
    st.session_state.scholarship = st.radio(
        "Enrolled in welfare program?",
        ["No", "Yes"],
        index=0 if st.session_state.scholarship == "No" else 1,
        horizontal=True,
    )
elif step == 6:
    st.session_state.hypertension = st.radio(
        "Hypertension on record?",
        ["No", "Yes"],
        index=0 if st.session_state.hypertension == "No" else 1,
        horizontal=True,
    )
elif step == 7:
    st.session_state.diabetes = st.radio(
        "Diabetes on record?",
        ["No", "Yes"],
        index=0 if st.session_state.diabetes == "No" else 1,
        horizontal=True,
    )
elif step == 8:
    st.session_state.alcoholism = st.radio(
        "Alcoholism on record?",
        ["No", "Yes"],
        index=0 if st.session_state.alcoholism == "No" else 1,
        horizontal=True,
    )
elif step == 9:
    st.session_state.handcap = st.number_input("Enter handicap level (0 to 4)", 0, 4, st.session_state.handcap)

col1, col2, _ = st.columns([1.4, 1.4, 4.2])
if step <= total_q:
    with col1:
        label = "1. Next question" if step < total_q else "1. Complete check-in"
        if st.button(label, type="primary", use_container_width=True):
            st.session_state.q_step += 1
            st.rerun()
    with col2:
        if step > 1 and st.button("2. Previous question", use_container_width=True):
            st.session_state.q_step -= 1
            st.rerun()
else:
    with col1:
        if st.button("1. New patient check-in", type="primary", use_container_width=True):
            for k, v in defaults.items():
                st.session_state[k] = v
            st.rerun()
    with col2:
        if st.button("2. Edit last answer", use_container_width=True):
            st.session_state.q_step = total_q
            st.rerun()