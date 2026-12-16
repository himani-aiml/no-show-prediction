import html
import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import stage
import triage as T
from features import BASE, DEFAULT_META, engineer, load_meta

st.set_page_config(page_title="City Care Clinic: Smart Check-in", page_icon="🩺",
                   layout="wide", initial_sidebar_state="collapsed")

THRESHOLD = 0.50
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
PARTS = ["Morning (before 12 noon)", "Afternoon (12 to 5 pm)", "Evening (after 5 pm)"]
TRAVEL = ["Less than 15 minutes", "15 to 30 minutes", "30 to 60 minutes", "More than 60 minutes"]


@st.cache_resource
def load_everything():
    model = joblib.load("model.pkl")
    meta = load_meta("meta.json") or DEFAULT_META
    return model, {**DEFAULT_META, **meta}


model, meta = load_everything()
MODEL_COLS = list(getattr(model, "feature_names_in_", BASE))
USES_TIME = "appt_dow" in MODEL_COLS
USES_HISTORY = "prev_appts" in MODEL_COLS
MODEL_TAG = f"Model: {len(MODEL_COLS)} features"

# ------------------------------------------------------------------ look and feel
st.markdown(
    """<style>
header[data-testid="stHeader"], footer, #MainMenu {visibility: hidden; height: 0;}
.stApp {background: radial-gradient(circle at top, #252a40 0%, #141724 100%);
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;}
.block-container {padding: 1rem 2rem 1.5rem 2rem !important; max-width: 1220px !important;}
.vn-safe {margin-top: 12px; background: #d9efe9; border-left: 5px solid #2a6f68; padding: 10px 14px;
  border-radius: 8px; color: #103834; font-size: 0.98rem; font-weight: 600;}
.vn-warn {margin-top: 12px; background: #f9e3d4; border-left: 5px solid #c85a32; padding: 10px 14px;
  border-radius: 8px; color: #4a1c0b; font-size: 0.98rem; font-weight: 600;}
.alert {border-radius: 12px; padding: 12px 16px; margin: 0 0 10px 0; font-size: 1rem; font-weight: 600;}
.alert-emergency {background: #7f1d1d; color: #fff; border: 2px solid #fca5a5;}
.alert-urgent {background: #f9e3d4; color: #4a1c0b; border-left: 6px solid #c85a32;}
.alert-note {background: #e8eef7; color: #1e293b; border-left: 6px solid #64748b;}
.panel {background: #1d2236; border: 1.5px solid #3b4468; border-radius: 14px; padding: 14px 18px; color: #f1f5f9;}
div[data-testid="stNumberInput"] label, div[data-testid="stRadio"] > label, div[data-testid="stSlider"] label,
div[data-testid="stSelectbox"] label, div[data-testid="stTextInput"] label {
  color: #f5ebe0 !important; font-weight: 600 !important; font-size: 0.98rem !important;}
div[data-testid="stRadio"] div[role="radiogroup"] label {background: #262b40; border: 1.5px solid #525b7a;
  padding: 8px 18px; border-radius: 10px; color: #f8fafc !important; margin-right: 10px;}
div[data-testid="stButton"] button[kind="primary"] {background: #c85a32 !important; color: #fff !important;
  border: none !important; border-radius: 10px !important; font-weight: 700 !important;}
div[data-testid="stButton"] button[kind="secondary"] {background: #2a3047 !important; color: #f1f5f9 !important;
  border: 1.5px solid #64748b !important; border-radius: 10px !important; font-weight: 600 !important;}
</style>""",
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------ state
if "ans" not in st.session_state:
    st.session_state.ans = {
        "age": 25, "gender": "Female", "visit_type": "New patient", "prev_appts": 0, "prev_noshows": 0,
        "area": "general", "free_text": "", "Hipertension": "No", "Diabetes": "No", "Alcoholism": "No",
        "Handcap": 0, "appt_day": "Wednesday", "book_part": PARTS[0], "wait_days": 5, "SMS": "Yes",
        "Scholarship": "No", "travel": TRAVEL[1], "allergy_detail": "", "meds_detail": "",
    }
if "step" not in st.session_state:
    st.session_state.step = 0
ans = st.session_state.ans


def yes(v):
    return 1 if v == "Yes" else 0


def ask(qdef):
    """Draw one question widget and store the answer."""
    qid, kind = qdef["id"], qdef["kind"]
    cur = ans.get(qid, qdef["default"])
    key = f"w_{qid}"
    if kind == "scale":
        ans[qid] = st.slider(qdef["text"], qdef["lo"], qdef["hi"], int(cur if cur is not None else qdef["default"]), key=key)
    else:
        opts = qdef["options"]
        idx = opts.index(cur) if cur in opts else 0
        if len(opts) > 4:
            ans[qid] = st.selectbox(qdef["text"], opts, index=idx, key=key)
        else:
            ans[qid] = st.radio(qdef["text"], opts, index=idx, horizontal=True, key=key)


# ------------------------------------------------------------------ derived values
age, gender = int(ans["age"]), ans["gender"]
if ans["area"] not in {k for k, _ in T.department_options(age, gender)}:
    ans["area"] = "general"          # e.g. gender was changed after choosing a women's-health area
dept_key, route_note = T.route_department(age, gender, ans["area"])
dept = T.DEPARTMENTS[dept_key]
FEMALE_FERTILE = gender == "Female" and 12 <= age <= 50

qs_all = dept["questions"]
dept_groups = [qs_all[i:i + 3] for i in range(0, len(qs_all), 3)]


def visible_group(g):
    return [x for x in g if T.visible(x, ans)]


scenes = ["greet", "welcome", "emergency"]
if USES_HISTORY:
    scenes.append("visit")
scenes += ["reason", "basics"]
scenes += [("dept", i) for i, g in enumerate(dept_groups) if visible_group(g)]
scenes += ["safety", "conditions", "booking", "result"]

step = min(st.session_state.step, len(scenes) - 1)
scene = scenes[step]
total = len(scenes) - 1


def build_rows(waits):
    """One row per value in `waits`; everything else comes from the answers."""
    base = {
        "Age": age, "Gender": 1 if gender == "Female" else 0, "Scholarship": yes(ans["Scholarship"]),
        "Hipertension": yes(ans["Hipertension"]), "Diabetes": yes(ans["Diabetes"]),
        "Alcoholism": yes(ans["Alcoholism"]), "Handcap": int(ans["Handcap"]), "SMS_received": yes(ans["SMS"]),
        "appt_dow": DAYS.index(ans["appt_day"]), "sched_part": PARTS.index(ans["book_part"]),
        "prev_appts": int(ans["prev_appts"]) if ans["visit_type"] == "Returning patient" else 0,
        "prev_noshows": min(int(ans["prev_noshows"]), int(ans["prev_appts"])) if ans["visit_type"] == "Returning patient" else 0,
    }
    return engineer(pd.DataFrame([{**base, "wait_days": int(w)} for w in waits]), meta)[MODEL_COLS]


def risks_for(waits):
    return [float(p) for p in model.predict_proba(build_rows(waits))[:, 1]]


def risk_for(wait=None):
    return risks_for([ans["wait_days"] if wait is None else wait])[0]


profile = {
    "age": age, "gender": gender, "visit_type": ans["visit_type"], "Hipertension": yes(ans["Hipertension"]),
    "Diabetes": yes(ans["Diabetes"]), "Alcoholism": yes(ans["Alcoholism"]), "Handcap": int(ans["Handcap"]),
    "wait_days": int(ans["wait_days"]),
    "prev_noshows": int(ans["prev_noshows"]) if ans["visit_type"] == "Returning patient" else 0,
}

flags = T.evaluate_flags(dept_key, ans) if step >= 1 else []

# ------------------------------------------------------------------ nurse lines
LINES = {
    "greet": "%GREETING%! Welcome to City Care Clinic. I'm Nurse Maya from the front desk. I will ask what our reception normally asks before a visit, so the doctor is ready by the time you walk in.",
    "welcome": "Let's begin with the patient. How old are they, and what gender is on the registration card?",
    "emergency": "First, a quick safety check before anything else.",
    "visit": "Have we met before? Past visits help me plan your appointment better.",
    "reason": "What brings you in today? Choose the closest area, or just type it in your own words.",
    "basics": "Thank you. Now a little about the problem itself.",
    "safety": "Almost there. A few safety questions every doctor wants answered first.",
    "conditions": "Now your health background. These help the doctor, and they also help me estimate the risk of a missed visit.",
    "booking": "Last part: the booking details for this appointment.",
}
if isinstance(scene, tuple):
    line = f"Now a few questions the {dept['doctor']} usually asks first, so the consultation can start straight on the point."
elif scene == "result":
    line = ""
else:
    line = LINES[scene]
if scene == "reason" and route_note:
    line += " " + route_note

hud = f"Scene {step + 1} of {len(scenes)}" if scene != "result" else "Check-in complete"
board = (f"<strong>Patient log</strong><br>{age} yrs &bull; {html.escape(gender)}<br>"
         f"Area: {html.escape(dept['name'])}<br>{html.escape(MODEL_TAG)}")

follow, follow_kind, rich = "", "safe", None
if scene == "result":
    risk = risk_for()
    tier = T.risk_tier(risk)
    top = T.top_level(flags)
    doc = dept["doctor"]
    if top == "emergency":
        line = "Thank you. Some of your answers need urgent attention. I am alerting the doctor now. Please do not wait in the normal queue."
        follow, follow_kind = f"Emergency: tell the front desk now, or call {T.EMERGENCY_NUMBER}.", "warn"
    elif risk >= THRESHOLD:
        line = (f"Thank you! Your details are ready for the {doc}. The estimated no-show risk for this slot is "
                f"{risk:.0%} ({tier.lower()}, above our 50% line).")
        rich = html.escape(line).replace(f"{risk:.0%}", f"<strong>{risk:.0%}</strong>", 1)
        follow, follow_kind = "I will add a backup patient to the waiting list and confirm by phone before the visit.", "warn"
    else:
        line = (f"Thank you! Your details are ready for the {doc}. The estimated no-show risk for this slot is "
                f"{risk:.0%} ({tier.lower()}), so attendance looks reliable.")
        rich = html.escape(line).replace(f"{risk:.0%}", f"<strong>{risk:.0%}</strong>", 1)
        follow, follow_kind = "Your slot is confirmed as normal. I will contact you only if something changes.", "safe"

# Maya speaks each scene once. If only another field changes (for example the age), show the finished text at once.
scene_key = str(scene)
animate = st.session_state.get("spoken") != scene_key
st.session_state["spoken"] = scene_key
plate = f"Nurse Maya \u2022 {hud}" if scene != "result" else "Nurse Maya \u2022 Check-in result"
components.html(
    stage.stage_html([f"\U0001F3E5 City Care Reception", hud, f"{dept['icon']} {dept['name']}"], board, plate,
                     line, rich=rich, follow=follow, follow_kind=follow_kind, animate=animate),
    height=560,
)

# alerts are shown on every scene once something serious is reported
if scene != "result":
    for f in flags:
        if f["level"] in ("emergency", "urgent"):
            st.markdown(f'<div class="alert alert-{f["level"]}">{html.escape(f["msg"])}</div>', unsafe_allow_html=True)
    if any(f["level"] == "emergency" for f in flags):
        st.markdown(f'<div class="alert alert-emergency">If this is an emergency, tell the front desk now or call {T.EMERGENCY_NUMBER}.</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ scene bodies
if scene == "greet":
    st.caption("Press Start when you are ready. Click on the dialogue box if you want to skip the typing.")

elif scene == "welcome":
    c1, c2 = st.columns(2)
    with c1:
        ans["age"] = st.number_input("Patient age (years)", 0, 115, int(ans["age"]), key="w_age")
    with c2:
        ans["gender"] = st.radio("Gender on the registration card", ["Female", "Male"],
                                 index=0 if ans["gender"] == "Female" else 1, horizontal=True, key="w_gender")

elif scene == "emergency":
    ask(T.EMERGENCY_CHECK)

elif scene == "visit":
    ans["visit_type"] = st.radio("Is this a new or a returning patient?", ["New patient", "Returning patient"],
                                 index=0 if ans["visit_type"] == "New patient" else 1, horizontal=True, key="w_visit")
    if ans["visit_type"] == "Returning patient":
        c1, c2 = st.columns(2)
        with c1:
            ans["prev_appts"] = st.number_input("How many earlier appointments has the patient had here?", 0, 50, int(ans["prev_appts"]), key="w_prev")
        with c2:
            ans["prev_noshows"] = st.number_input("How many of them were missed without telling us?", 0, 50, int(ans["prev_noshows"]), key="w_prevno")
        if ans["prev_noshows"] > ans["prev_appts"]:
            st.warning("Missed appointments cannot be more than the total. The app will use the total.")

elif scene == "reason":
    opts = T.department_options(age, gender)
    labels = [lab for _, lab in opts]
    keys = [k for k, _ in opts]
    cur = ans["area"] if ans["area"] in keys else keys[0]
    pick = st.selectbox("What is the problem about?", labels, index=keys.index(cur), key="w_area")
    ans["area"] = keys[labels.index(pick)]
    ans["free_text"] = st.text_input("Or describe it in your own words (English, Hindi or Hinglish)", ans["free_text"], key="w_free")
    hits = T.suggest_department(ans["free_text"], age, gender)
    if hits and hits[0][0] != ans["area"]:
        sug = T.DEPARTMENTS[hits[0][0]]
        st.info(f"This sounds like: {sug['name']}")
        if st.button(f"Use {sug['name']}", key="use_sug"):
            ans["area"] = hits[0][0]
            st.rerun()
    elif ans["free_text"] and not hits:
        st.caption("I could not match that to an area. Please choose from the list above.")

elif scene == "basics":
    for qd in T.COMMON_Q:
        ask(qd)

elif isinstance(scene, tuple):
    for qd in visible_group(dept_groups[scene[1]]):
        ask(qd)

elif scene == "safety":
    ask(T.SAFETY_Q[0])
    if ans.get("allergy") == "Yes":
        ans["allergy_detail"] = st.text_input("Which medicine?", ans["allergy_detail"], key="w_allergy_detail")
    ask(T.SAFETY_Q[1])
    if ans.get("meds") == "Yes":
        ans["meds_detail"] = st.text_input("Which medicines (names, if you know them)?", ans["meds_detail"], key="w_meds_detail")
    if FEMALE_FERTILE:
        ask(T.SAFETY_Q[2])

elif scene == "conditions":
    c1, c2 = st.columns(2)
    for col, (lab, k) in zip((c1, c2, c1, c2) , [("Hypertension (high blood pressure) on record?", "Hipertension"),
                                                 ("Diabetes on record?", "Diabetes"),
                                                 ("Alcohol use noted on the record?", "Alcoholism")]):
        with col:
            ans[k] = st.radio(lab, ["No", "Yes"], index=0 if ans[k] == "No" else 1, horizontal=True, key=f"w_{k}")
    with c2:
        ans["Handcap"] = st.number_input("Disability level on record (0 = none, up to 4)", 0, 4, int(ans["Handcap"]), key="w_hand")

elif scene == "booking":
    c1, c2 = st.columns(2)
    with c1:
        ans["wait_days"] = st.number_input("Days between booking and appointment", 0, 250, int(ans["wait_days"]), key="w_wait")
        ans["SMS"] = st.radio("Was a reminder SMS sent?", ["Yes", "No"], index=0 if ans["SMS"] == "Yes" else 1, horizontal=True, key="w_sms")
        ans["Scholarship"] = st.radio("Enrolled in a welfare programme?", ["No", "Yes"], index=0 if ans["Scholarship"] == "No" else 1, horizontal=True, key="w_schol")
    with c2:
        if USES_TIME:
            ans["appt_day"] = st.selectbox("Day of the week of the appointment", DAYS, index=DAYS.index(ans["appt_day"]), key="w_day")
            ans["book_part"] = st.selectbox("When was it booked?", PARTS, index=PARTS.index(ans["book_part"]), key="w_part")
        ans["travel"] = st.selectbox("How long does the patient take to reach the clinic?", TRAVEL, index=TRAVEL.index(ans["travel"]), key="w_travel")
        st.caption("Travel time is not used by the model. It only helps the front desk plan.")

# ------------------------------------------------------------------ result page
if scene == "result":
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown(f"#### {dept['icon']} Your visit: {dept['name']}")
        st.markdown(f"You will be seen by the **{dept['doctor']}**. Your answers go to the doctor before the visit, "
                    "so the first minutes can go straight to what matters. Please bring earlier reports and the names of your medicines.")
        for f in flags:
            st.markdown(f'<div class="alert alert-{f["level"]}">{html.escape(f["msg"])}</div>', unsafe_allow_html=True)
        st.markdown("#### Front-desk plan")
        for item in T.action_plan(risk, flags, {**profile, "age": age}, ans):
            st.markdown(f"- {item}")
    with right:
        st.markdown("#### Risk of a missed visit")
        st.progress(min(max(risk, 0.0), 1.0))
        st.markdown(f"**{risk:.0%}** estimated no-show risk ({tier}). Flag line: {THRESHOLD:.0%}.")
        st.markdown("#### What if the booking were sooner?")
        what = st.slider("Days between booking and appointment", 0, 90, int(ans["wait_days"]), key="w_whatif")
        st.markdown(f"Estimated risk at **{what} days**: **{risk_for(what):.0%}**")
        curve = pd.DataFrame({"Predicted no-show risk": risks_for(range(0, 61))},
                             index=pd.Index(range(0, 61), name="Days between booking and appointment"))
        st.line_chart(curve)
        st.caption("This is what the model learned from past appointments. It does not promise that a shorter wait will cause fewer no-shows.")

    summary = T.build_summary({**profile, "age": age}, dept_key, ans, flags, risk, route_note)
    with st.expander("Doctor's pre-visit summary", expanded=False):
        st.text(summary)
    st.download_button("Download the summary (.txt)", summary, file_name="pre_visit_summary.txt", key="dl")
    st.caption("This tool collects information and points to the right department. It does not diagnose. "
               "Nothing entered here is stored by the app; it stays only in this browser session.")

# ------------------------------------------------------------------ navigation
c1, c2, _ = st.columns([1.4, 1.4, 4.2])
if scene != "result":
    with c1:
        label = "1. Start check-in" if step == 0 else ("1. Next" if step < total - 1 else "1. Finish check-in")
        if st.button(label, type="primary", use_container_width=True, key="nav_next"):
            st.session_state.step = step + 1
            st.rerun()
    with c2:
        if step > 0 and st.button("2. Back", use_container_width=True, key="nav_back"):
            st.session_state.step = step - 1
            st.rerun()
else:
    with c1:
        if st.button("1. New patient", type="primary", use_container_width=True, key="nav_new"):
            for k in ("ans", "step"):
                st.session_state.pop(k, None)
            st.rerun()
    with c2:
        if st.button("2. Edit answers", use_container_width=True, key="nav_edit"):
            st.session_state.step = total - 1
            st.rerun()
