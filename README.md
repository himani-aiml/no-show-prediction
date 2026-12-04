# 🩺 Clinic Front-Desk Triage: Appointment No-Show Predictor

> **An end-to-end Machine Learning & interactive Streamlit web application that predicts medical appointment no-shows and guides clinic staff through practical, cost-aware scheduling decisions.**

**🔗 Live app:** https://no-show-prediction-trespfb6cf7benw9ut98du.streamlit.app/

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
- **Leakage-Aware Evaluation:** Patient-wise split, 5-fold cross-validation, hyper-parameter tuning and a group-wise fairness check (see Step 4).
- **Engaging Visual-Novel UI:** Built in Python with **Streamlit**, featuring a custom SVG character portrait, cached model loading (`@st.cache_resource`), and a 9-step conversational check-in flow.
- **Deployed:** Live on Streamlit Community Cloud, with the code on GitHub.

---

## 🗺️ How the System Works (Step-by-Step)

```
┌─────────────────────────┐     ┌──────────────────────────┐     ┌──────────────────────────┐
│  1. Raw Clinic Data     │ ──▶ │  2. Feature Engineering  │ ──▶ │  3. Model & Threshold    │
│  110,527 Appointments   │     │  Clean ages, encode flags│     │  Random Forest (0.50 cut)│
└─────────────────────────┘     │  & compute `wait_days`   │     └────────────┬─────────────┘
                                └──────────────────────────┘                  │
                                                                              ▼
┌──────────────────────────┐     ┌──────────────────────────┐     ┌──────────────────────────┐
│  5. Actionable Plan      │ ◀── │  4. Nurse Maya Web App   │ ◀── │  Saved Artifact          │
│  Waitlist + Morning Call │     │  9-step interactive UI   │     │  `model.pkl` (Joblib)    │
└──────────────────────────┘     └──────────────────────────┘     └──────────────────────────┘
```

### Step 1: Understanding the Data & Feature Engineering

We analyzed **110,527 medical booking records**. During exploration, one insight stood out above everything else: **time between booking and appointment (`wait_days`)** is the strongest predictor of whether a patient shows up.

- **Top Predictive Signals (Feature Importance):**
  1. `wait_days` (**74.44%**) — Longer waits between booking and visit sharply increase no-show risk.
  2. `Age` (**14.15%**) — Attendance patterns vary noticeably across age groups.
  3. `SMS_received` (**5.87%**) — SMS and no-shows are linked in this data. This is a pattern, not proof of cause: reminders are probably sent mostly for appointments booked far ahead, which are missed more often anyway.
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

**How we handle false alarms safely:** Because `30.32%` precision means about 7 out of 10 flagged patients might still show up, the clinic **never cancels their slot automatically**. Instead, Nurse Maya places a backup patient on a **waiting list** and makes a **quick morning confirmation call** before reassigning the doctor's time.

### Step 4: Advanced Evaluation (Version 2)

The first version used one random split. Because a patient can have several appointments (the data has **62,298 patients for 110,521 appointments**), the same patient could appear in both train and test, which can make results look better than they are. In the second part of the notebook (`project.ipynb`) I:

- **Split patient-wise** (`StratifiedGroupKFold`), so no patient is in both train and test. The notebook checks this: patients in both parts = **0**. Train rows: 88,920, test rows: 21,601, no-show share 20.18% / 20.24%.
- Ran **5-fold cross-validation** to check that the results are stable (mean ± std).
- **Tuned** the Random Forest with `RandomizedSearchCV` (12 combinations, scored on PR-AUC).
- Added a fourth model, **Hist Gradient Boosting**, for comparison.
- Checked **Precision-Recall curves** and **calibration**.
- Checked recall and precision **by gender and age group** (fairness check).

**Results on the patient-wise test set (threshold 0.50):**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 0.6619 | 0.3143 | 0.5675 | 0.4045 | 0.6638 | 0.2976 |
| Decision Tree | 0.5807 | 0.3030 | 0.8246 | 0.4432 | 0.7199 | 0.3463 |
| Random Forest | 0.5845 | 0.3039 | 0.8156 | 0.4428 | 0.7245 | 0.3565 |
| Hist Gradient Boosting | 0.5759 | 0.3017 | 0.8337 | 0.4431 | 0.7279 | 0.3585 |
| **Random Forest (tuned)** | 0.5812 | 0.3042 | 0.8307 | 0.4453 | 0.7272 | 0.3592 |

A model with no skill gets a PR-AUC equal to the no-show share, which is **0.2024** here, so all models are clearly above guessing.

**Best settings found by tuning:** `n_estimators=300`, `max_depth=10`, `min_samples_leaf=10`, `max_features="sqrt"` (best cross-validated PR-AUC: 0.3561).

**5-fold patient-wise cross-validation (mean ± std, threshold 0.50):**

| Model | Recall | Precision | F1 | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 0.560 ± 0.014 | 0.318 ± 0.008 | 0.406 ± 0.009 | 0.667 ± 0.004 | 0.300 ± 0.007 |
| Decision Tree | 0.793 ± 0.018 | 0.304 ± 0.002 | 0.440 ± 0.002 | 0.719 ± 0.005 | 0.342 ± 0.004 |
| **Random Forest** | **0.802 ± 0.009** | 0.305 ± 0.003 | 0.442 ± 0.003 | 0.726 ± 0.003 | 0.356 ± 0.005 |
| Hist Gradient Boosting | 0.819 ± 0.009 | 0.304 ± 0.003 | 0.443 ± 0.003 | 0.727 ± 0.003 | 0.357 ± 0.005 |

**Threshold table for the tuned Random Forest (patient-wise test set):**

| Threshold | Recall | Precision | Share of appointments flagged |
| :---: | :---: | :---: | :---: |
| 0.30 | 0.9366 | 0.2759 | 68.7% |
| 0.40 | 0.9234 | 0.2830 | 66.0% |
| **0.50** | **0.8307** | **0.3042** | **55.3%** |
| 0.60 | 0.5515 | 0.3443 | 32.4% |

**Fairness check (tuned Random Forest, threshold 0.50):**

| Group | Appointments | Real no-show rate | Flagged share | Recall | Precision |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Female | 14,203 | 0.204 | 0.566 | 0.843 | 0.303 |
| Male | 7,398 | 0.200 | 0.528 | 0.807 | 0.306 |
| Age 0–17 | 5,394 | 0.221 | 0.595 | 0.879 | 0.326 |
| Age 18–40 | 6,579 | 0.235 | 0.655 | 0.937 | 0.337 |
| Age 41–60 | 5,682 | 0.184 | 0.580 | 0.830 | 0.263 |
| Age 61+ | 3,946 | 0.149 | 0.285 | **0.452** | 0.236 |

**What I learned:**

- After splitting patient-wise, the results stayed almost the same as the first version (Random Forest recall 0.8156 and ROC-AUC 0.7245, compared with 0.8091 and 0.7222 before). Repeated patients did not inflate my results in a noticeable way.
- The small ± values show that the results are stable across folds.
- Tuning and Hist Gradient Boosting gave only tiny gains (ROC-AUC from 0.7245 to 0.7272 and 0.7279, within the ± range). The performance seems limited by the nine features, not by the choice of algorithm.
- Precision stayed near 0.30 for all strong models, so the model is best used to prioritise confirmation calls, not to make decisions on its own.
- Gender makes almost no difference, but the model is much weaker for patients aged 61+ (recall 0.452 against 0.83–0.94 for other groups). One threshold for everybody is not equally good for every group. I did not test the reason.

> The deployed app still uses the first Random Forest (`model.pkl`), because the improvements are too small to justify changing a working app.

---

## 🎮 Inside the Web App: Meet Nurse Maya

Instead of overwhelming users with 9 raw database fields, `app.py` turns triage into a guided, full-screen clinic reception experience:

1. **One Clue at a Time:** Nurse Maya greets you and asks 9 straightforward questions (Age, Gender, Days since booking, Reminder SMS, Welfare support, Hypertension, Diabetes, Alcoholism, and Handicap level).
2. **Live Patient Log:** A clipboard HUD in the corner tracks your entries in real time.
3. **Instant Risk Verdict & Follow-Up Plan:** Once all 9 clues are entered, the cached Random Forest model computes the probability and Nurse Maya tells you whether she'll follow up with a morning confirmation call or keep the slot as normal.

---

## 🚀 Quickstart: Run It on Your Machine in 3 Minutes

### Prerequisites

- **Python 3.10 – 3.13** recommended _(see Engineering Challenges below if you are on Python 3.14+)_
- `pip` package manager

### 1. Clone the Repository

```bash
git clone https://github.com/himani-aiml/no-show-prediction.git
cd no-show-prediction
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
├── .streamlit/
│   └── config.toml
├── .gitignore
├── KaggleV2-May-2016.csv
├── LICENSE
├── README.md
├── app.py
├── model.pkl
├── project.ipynb
└── requirements.txt
```

---

## ⚠️ Limitations

- The data comes from clinics in Brazil (file dated May 2016), so results may not hold for clinics in India today.
- The model was not tested in a real clinic.
- Precision is about 30%, and about 54% of all appointments get flagged at threshold 0.50, which may be more confirmation calls than a small clinic can make.
- Feature importance and the SMS pattern show what the model uses, not what causes a no-show.
- Patient history (earlier no-shows) is not used yet.
- Recall is much lower for patients aged 61+ (0.452) than for other age groups, so the risk score should only be used to decide whom to call, never to refuse an appointment.

---

## 🛠️ Engineering Challenges & How They Were Solved

Real software rarely runs without friction on the first try. Here are practical issues encountered and resolved during development:

1. **Python 3.14 Source-Build Error for Pinned `scikit-learn`:**
   - _Issue:_ Installing an older pinned version (`scikit-learn==1.6.1`) on a newer Python 3.14 environment triggered `pip` to compile Cython/C++ extensions from source via Meson, failing due to the absence of a local C/C++ compiler (`cl`/`gcc`).
   - _Solution:_ Installed a pre-built wheel compatible with the local Python runtime, and kept `requirements.txt` pinned to the version used to train the model. The deployed app uses Python 3.12.
2. **Transitive Runtime Dependencies (`packaging` & `six`) & Streamlit Performance:**
   - _Issue:_ Launching Streamlit in a fresh Windows environment surfaced missing transitive dependencies (`packaging` and `six` required by `pandas`/`dateutil`), and loading `model.pkl` on every widget rerun added unnecessary latency.
   - _Solution:_ Explicitly verified and installed the missing packages, and wrapped model loading in `@st.cache_resource` so the model is loaded only once across all 9 dialogue steps.
3. **Deployment Failed Because `model.pkl` Was Not on GitHub:**
   - _Issue:_ The first Streamlit Cloud deployment failed with `FileNotFoundError`, because the model file had not been uploaded to the repository.
   - _Solution:_ Uploaded `model.pkl` to the repository root. The app then started and ran correctly.

---

## 🔮 Future Roadmap

- **Live Calendar & SMS Integration:** Connect predictions directly to clinic booking software and automated WhatsApp/SMS reminder triggers.
- **Cost-Sensitive Threshold Slider:** Allow clinic administrators to adjust the `0.50` threshold dynamically based on daily doctor availability and call-center staff capacity.
- **Patient History Features:** Incorporate historical no-show counts per patient (carefully, to avoid leaking the answer), appointment time-of-day, and clinic distance to boost precision while preserving high recall.
- **Deploy the Tuned Model:** Test the tuned Random Forest (and Hist Gradient Boosting) further, then replace `model.pkl` in the live app if it proves better.
- **Group-Aware Thresholds:** Check a separate threshold, or extra review, for older patients, where recall is lower.
- **Batch Scoring:** Let a clinic upload a day's appointments as a CSV file and score them all at once.

---

## 👩‍💻 Author & Acknowledgements

- **Developer:** Himani _(B.Tech CSE – AI & ML, DAV Institute of Engineering and Technology)_
- **Training & Mentorship:** Completed as part of Data Science & Machine Learning training with **YBI Foundation** under the guidance of **Dr. Alok Yadav**.
- **Dataset:** Kaggle Medical Appointment No-Shows Dataset.
- **Live Link:** https://no-show-prediction-trespfb6cf7benw9ut98du.streamlit.app/
- **GitHub:** https://github.com/himani-aiml/no-show-prediction
