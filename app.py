import html
import joblib
import pandas as pd
import streamlit as st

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
.vn-scene {position: relative; width: 100%; height: 360px; border-radius: 18px 18px 0 0;
  border: 3px solid #6b4c35; border-bottom: none;
  background: radial-gradient(circle at 22% 28%, rgba(255,248,231,0.9) 0%, rgba(255,248,231,0) 42%),
              linear-gradient(180deg, #dce8e4 0%, #efe6d8 64%, #c9b59c 64%, #b39b7d 100%);
  overflow: hidden; box-shadow: 0 12px 32px rgba(0,0,0,0.45);}
.clinic-window {position: absolute; top: 34px; left: 54px; width: 210px; height: 135px;
  background: linear-gradient(180deg, #b8dce8 0%, #e4f1f5 100%); border: 5px solid #7c5c43;
  border-radius: 8px; box-shadow: inset 0 0 18px rgba(255,255,255,0.7);}
.clinic-window::after {content: ""; position: absolute; left: 50%; top: 0; width: 4px; height: 100%; background: #7c5c43;}
.clinic-board {position: absolute; top: 44px; right: 54px; width: 250px; background: #faf3e8;
  border: 3px solid #7c5c43; border-radius: 10px; padding: 10px 14px; color: #2c211b;
  font-size: 0.84rem; box-shadow: 0 6px 14px rgba(0,0,0,0.12);}
.hud-bar {position: absolute; top: 14px; left: 18px; display: flex; gap: 10px; z-index: 5; flex-wrap: wrap; max-width: 80%;}
.hud-chip {background: rgba(35,25,20,0.86); color: #fdf6ec; border: 1.5px solid #d4a373;
  padding: 5px 12px; border-radius: 999px; font-size: 0.8rem; font-weight: 600;}
.character-stage {position: absolute; bottom: -6px; left: 50%; transform: translateX(-50%); z-index: 3;}
.vn-dialogue {background: linear-gradient(180deg, #fdf8f0 0%, #f4eadc 100%); border: 3px solid #6b4c35;
  border-radius: 0 0 18px 18px; padding: 20px 28px 18px 28px; color: #231914;
  box-shadow: 0 16px 36px rgba(0,0,0,0.5); margin-bottom: 14px;}
.vn-nameplate {display: inline-block; background: #2a6f68; color: #fff; font-weight: 700; font-size: 0.92rem;
  padding: 4px 16px; border-radius: 8px; margin-bottom: 10px;}
.vn-text {font-size: 1.15rem; line-height: 1.55; color: #231914; font-weight: 500; margin: 0;}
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


scenes = ["welcome", "emergency"]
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
d_name = html.escape(dept["name"])
LINES = {
    "welcome": "Welcome to City Care Clinic! I'm Nurse Maya. I'll ask what the front desk normally asks, so the doctor is ready before you walk in. First, who is the patient?",
    "emergency": "A quick safety check before anything else.",
    "visit": "Have we met before? Past visits help me plan your appointment better.",
    "reason": "What brings you in today? Choose the closest area, or just type it in your own words.",
    "basics": "Thank you. Now a little about the problem itself.",
    "safety": "Almost there. A few safety questions every doctor wants answered first.",
    "conditions": "Now your health background. These help the doctor, and they also help me estimate the risk of a missed visit.",
    "booking": "Last part: the booking details for this appointment.",
}
if isinstance(scene, tuple):
    line = f"Now a few questions the {html.escape(dept['doctor'])} usually asks first, so the consultation can start straight on the point."
elif scene == "result":
    line = ""
else:
    line = LINES[scene]
if scene == "reason" and route_note:
    line += " " + html.escape(route_note)

hud = f"Scene {step + 1} of {len(scenes)}" if scene != "result" else "Check-in complete"
board = (f"<strong>Patient log</strong><br>{age} yrs • {html.escape(gender)}<br>"
         f"Area: {html.escape(dept['name'])}<br>{html.escape(MODEL_TAG)}")

if scene == "result":
    risk = risk_for()
    tier = T.risk_tier(risk)
    top = T.top_level(flags)
    if top == "emergency":
        body = ('<p class="vn-text">"Thank you. Some of your answers need <strong>urgent attention</strong>. '
                'I am alerting the doctor now. Please do not wait in the normal queue."</p>'
                f'<div class="vn-warn">Emergency: tell the front desk now, or call {T.EMERGENCY_NUMBER}.</div>')
    elif risk >= THRESHOLD:
        body = (f'<p class="vn-text">"Thank you! Your details are ready for the {html.escape(dept["doctor"])}. '
                f'The estimated no-show risk for this slot is <strong>{risk:.0%}</strong> ({tier.lower()}, above our 50% line)."</p>'
                '<div class="vn-warn">I will add a backup patient to the waiting list and confirm by phone before the visit.</div>')
    else:
        body = (f'<p class="vn-text">"Thank you! Your details are ready for the {html.escape(dept["doctor"])}. '
                f'The estimated no-show risk for this slot is <strong>{risk:.0%}</strong> ({tier.lower()}), so attendance looks reliable."</p>'
                '<div class="vn-safe">Your slot is confirmed as normal. I will contact you only if something changes.</div>')
    dialogue = f'<div class="vn-dialogue"><div class="vn-nameplate">Nurse Maya • Check-in result</div>{body}</div>'
else:
    plate = f"Nurse Maya • {hud}"
    dialogue = f'<div class="vn-dialogue"><div class="vn-nameplate">{plate}</div><p class="vn-text">"{line}"</p></div>'

st.markdown(
    f'<div class="vn-scene"><div class="hud-bar"><span class="hud-chip">🏥 City Care Reception</span>'
    f'<span class="hud-chip">{hud}</span><span class="hud-chip">{dept["icon"]} {d_name}</span></div>'
    f'<div class="clinic-window"></div><div class="clinic-board">{board}</div>'
    f'<div class="character-stage">{NURSE_SVG}</div></div>{dialogue}',
    unsafe_allow_html=True,
)

# alerts are shown on every scene once something serious is reported
if scene != "result":
    for f in flags:
        if f["level"] in ("emergency", "urgent"):
            st.markdown(f'<div class="alert alert-{f["level"]}">{html.escape(f["msg"])}</div>', unsafe_allow_html=True)
    if any(f["level"] == "emergency" for f in flags):
        st.markdown(f'<div class="alert alert-emergency">If this is an emergency, tell the front desk now or call {T.EMERGENCY_NUMBER}.</div>', unsafe_allow_html=True)

# ------------------------------------------------------------------ scene bodies
if scene == "welcome":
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
        label = "1. Next" if step < total - 1 else "1. Finish check-in"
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
