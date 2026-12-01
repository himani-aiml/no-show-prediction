# 🩺 Clinic Front-Desk Triage: Appointment No-Show Predictor

> **An end-to-end Machine Learning & interactive Streamlit web application that predicts medical appointment no-shows and guides clinic staff through practical, cost-aware scheduling decisions.**

---

## 👋 Welcome! What Is This Project About?

Imagine running a busy neighborhood clinic. Every morning, doctors and nurses prepare for scheduled patients—only for **1 in 5 patients** to never show up. That empty chair means wasted doctor time and another sick patient who couldn't get an appointment.

On the flip side, if a clinic blindly double-books every slot, two patients show up at the same time, causing long queues and frustration.

**This project solves that real-world scheduling dilemma** in two parts:

1. **The Brain (Machine Learning Pipeline):** Trained on **110,527 real medical appointments** from Brazilian public health clinics to spot patterns behind missed visits.
2. **The Experience (Interactive Visual-Novel Web App):** Instead of a dry spreadsheet or boring form, receptionists interact with **Nurse Maya**, a front-desk guide who asks 9 quick questions one by one and gives a clear, actionable recommendation at the end.

Whether you are a **student** learning your first ML workflow, a **recruiter/HR** reviewing practical engineering skills, or a **senior developer** inspecting model trade-offs, this guide walks you through everything step by step.

---

## ✨ Key Highlights (At a Glance)

- **Real-World Imbalanced Dataset:** 110,527 records (`~20.2%` no-show rate) cleaned and engineered with a custom `wait_days` feature.
- **Metric-Driven Model Selection:** Chose **Random Forest** over Logistic Regression not for raw accuracy, but for **80.91% Recall** (`0.7222` ROC-AUC)—prioritizing catching missed appointments.
- **Business-Aware Threshold (`0.50`):** Paired predictions with a **waiting list + morning confirmation call** workflow so false alarms don't disrupt clinic operations.
- **Engaging Visual-Novel UI:** Built in Python with **Streamlit**, featuring a custom SVG character portrait, cached model inference (`@st.cache_resource`), and a 9-step conversational check-in flow.

---

## 🗺️ How the System Works (Step-by-Step)

```
┌─────────────────────────┐     ┌──────────────────────────┐     ┌──────────────────────────┐
│  1. Raw Clinic Data     │ ──▶│  2. Feature Engineering │ ──▶│  3. Model & Threshold   │
│  110,527 Appointments   │     │  Clean ages, encode flags│     │  Random Forest (0.50 cut)│
└─────────────────────────┘     │  & compute `wait_days`   │     └────────────┬─────────────┘
                                └──────────────────────────┘                  │
                                                                              ▼
┌──────────────────────────┐     ┌──────────────────────────┐     ┌──────────────────────────┐
│  5. Actionable Plan      │ ◀── |  4. Nurse Maya Web App  │ ◀── │  Saved Artifact          │
│  Waitlist + Morning Call │     │  9-step interactive UI   │     │  `model.pkl` (Joblib)    │
└──────────────────────────┘     └──────────────────────────┘     └──────────────────────────┘
```

### Step 1: Understanding the Data & Feature Engineering

We analyzed **110,527 medical booking records**. During exploration, one insight stood out above everything else: **time between booking and appointment (`wait_days`)** is the strongest predictor of whether a patient shows up.

- **Top Predictive Signals (Feature Importance):**
  1. `wait_days` (**74.44%**) — Longer waits between booking and visit sharply increase no-show risk.
  2. `Age` (**14.15%**) — Attendance patterns vary noticeably across age groups.
  3. `SMS_received` (**5.87%**) — Reminder messages shift attendance behavior.
  4. Clinical & social indicators (`Scholarship`, `Hipertension`, `Diabetes`, `Alcoholism`, `Handcap`, `Gender`) make up the remaining context.

### Step 2: Why We Didn't Just Chase "Accuracy"

In an imbalanced dataset where ~80% of patients show up, a lazy model that guesses _"Everyone will attend"_ gets **80% accuracy** while catching **zero** no-shows!

Instead, we evaluated models on **Recall** (how many real no-shows we catch) and **ROC-AUC** (overall ranking ability):

| Model                      |  Accuracy  | Recall (No-Show) |  ROC-AUC   | Decision                                        |
| :------------------------- | :--------: | :--------------: | :--------: | :---------------------------------------------- |
| Logistic Regression        |   66.41%   |      55.57%      |   0.6640   | Misses nearly half of actual no-shows           |
| Decision Tree              |   58.86%   |      80.37%      |   0.7191   | Strong recall, slightly lower AUC               |
| **Random Forest (Chosen)** | **58.60%** |    **80.91%**    | **0.7222** | **Best balance of Recall (`80.91%`) & ROC-AUC** |

### Step 3: Practical Clinic Economics (Threshold = `0.50`)

On the held-out test set (`4,463` actual no-shows):

- **True Positives (Caught No-Shows):** `3,611` (`80.91%` Recall)
- **False Negatives (Missed No-Shows):** `852`
- **False Positives (Flagged, but Patient Attended):** `8,299` (`30.32%` Precision)
- **True Negatives (Correctly Cleared):** `9,343`

**How we handle false alarms safely:** Because `30.32%` precision means roughly 2 out of 3 flagged patients might still show up, the clinic **never cancels their slot automatically**. Instead, Nurse Maya places a backup patient on a **waiting list** and makes a **quick morning confirmation call** before reassigning the doctor's time.

---

## 🎮 Inside the Web App: Meet Nurse Maya

Instead of overwhelming users with 9 raw database fields, `app.py` turns triage into a guided, full-screen clinic reception experience:

1. **One Clue at a Time:** Nurse Maya greets you and asks 9 straightforward questions (Age, Gender, Days since booking, Reminder SMS, Welfare support, Hypertension, Diabetes, Alcoholism, and Handicap level).
2. **Live Patient Log:** A clipboard HUD in the corner tracks your entries in real time.
3. **Instant Risk Verdict & Follow-Up Plan:** Once all 9 clues are entered, the cached Random Forest model computes the probability in milliseconds and Nurse Maya tells you whether she'll follow up with a morning confirmation call or keep the slot as normal.

---

## 🚀 Quickstart: Run It on Your Machine in 3 Minutes

### Prerequisites

- **Python 3.10 – 3.13** recommended _(see Troubleshooting below if you are on Python 3.14+)_
- `pip` package manager

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. Create a Virtual Environment (Recommended)

```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Launch the Web App

```bash
streamlit run app.py
```

Your browser will automatically open **`http://localhost:8501`**. Walk through Nurse Maya's 9 questions and test how changing `wait_days` or `SMS_received` shifts the prediction!

---

## 📁 Project Structure

```text
├── app.py                  # Full-screen Streamlit visual-novel web application
├── model.pkl               # Trained Random Forest classifier serialized with Joblib
├── requirements.txt        # Python dependencies (streamlit, pandas, scikit-learn, joblib)
├── notebook/               # Google Colab / Jupyter notebook for EDA, training & plots
└── README.md               # Project documentation & setup guide
```

---

## 🛠️ Engineering Challenges & How They Were Solved

Real software rarely runs without friction on the first try. Here are two practical issues encountered and resolved during development:

1. **Python 3.14 Source-Build Error for Pinned `scikit-learn`:**
   - _Issue:_ Installing an older pinned version (`scikit-learn==1.6.1`) on a newer Python 3.14 environment triggered `pip` to compile Cython/C++ extensions from source via Meson, failing due to the absence of a local C/C++ compiler (`cl`/`gcc`).
   - _Solution:_ Installed a pre-built wheel compatible with the local Python runtime and synchronized `requirements.txt` so environment setup remains fast and compiler-free.
2. **Transitive Runtime Dependencies (`packaging` & `six`) & Streamlit Performance:**
   - _Issue:_ Launching Streamlit in a fresh Windows environment surfaced missing transitive dependencies (`packaging` and `six` required by `pandas`/`dateutil`), and loading `model.pkl` on every widget rerun added unnecessary latency.
   - _Solution:_ Explicitly verified and installed missing runtime packages, wrapped model loading in `@st.cache_resource` for instant sub-millisecond predictions across all 9 dialogue steps, and kept all HTML rendering inside unified, self-contained blocks.

---

## 🔮 Future Roadmap

- **Live Calendar & SMS Integration:** Connect predictions directly to clinic booking software and automated WhatsApp/SMS reminder triggers.
- **Cost-Sensitive Threshold Slider:** Allow clinic administrators to adjust the `0.50` threshold dynamically based on daily doctor availability and call-center staff capacity.
- **Patient History Features:** Incorporate historical no-show rates per patient, appointment time-of-day, and clinic distance to boost precision while preserving high recall.

---

## 👩‍💻 Author & Acknowledgements

- **Developer:** Himani _(B.Tech CSE – AI & ML, DAV Institute of Engineering and Technology)_
- **Training & Mentorship:** Completed as part of Data Science & Machine Learning training with **YBI Foundation** under the guidance of **Dr. Alok Yadav**.
- **Dataset:** Kaggle Medical Appointment No-Shows Dataset.

```

Just replace `<your-username>/<your-repo-name>` with your actual GitHub repo link before pushing `README.md`, `app.py`, `model.pkl`, and `requirements.txt`. If you'd like to customize the author handle or add a screenshot preview at the top of the README once you capture `Fig. 7`, let me know!
```
