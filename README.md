# 🩺 Clinic Front-Desk Triage: Appointment No-Show Predictor

> **An end-to-end Machine Learning project that predicts which clinic appointments will be missed, wrapped in a talking front-desk assistant (Nurse Maya) who checks patients in, routes them to the right department and tells the clinic what to do about the risk.**

**🔗 Live app:** https://no-show-prediction-trespfb6cf7benw9ut98du.streamlit.app/

![Nurse Maya greeting a patient](assets/nurse_greeting.png)

---

## 👋 Welcome! What Is This Project About?

Imagine running a busy neighbourhood clinic. Every morning the doctors and nurses get ready for the day's patients, and then **1 in 5 of them never turns up**. That empty chair is wasted doctor time, and somewhere another sick person was told "sorry, no slots left".

The obvious fix is to double-book every slot. But then everybody turns up on the day you didn't expect, two patients stand outside one door, and the queue gets longer than before.

**This project goes for the middle path.** It tries to guess, *before* the day, which appointments are risky, and then suggests a gentle action (a waiting-list patient and a confirmation call) instead of a blunt one.

It has two parts:

1. **The Brain (Machine Learning):** a Random Forest trained on **110,521 real appointments** from Brazilian public clinics. It gives every booking a no-show risk between 0 and 1.
2. **The Experience (Streamlit web app):** instead of a boring form, you talk to **Nurse Maya**. She greets you according to the time of day, her lips move while the same words type into the dialogue box (no audio, just lip-sync), and she asks the questions a real reception asks. If you say you have an eye problem, she routes you to the eye department and asks eye-specific questions. At the end she shows the risk, a plan for the front desk and a summary for the doctor.

Whether you are a **student** learning your first ML workflow, a **recruiter** checking practical skills, or a **developer** who wants to see the trade-offs, this page walks through everything in order, including the parts that did not work.

---

## ✨ Key Highlights (At a Glance)

- **Real, imbalanced data:** 110,527 records (6 invalid ones removed), 20.19% no-shows.
- **Judged on the right metrics:** Recall, Precision, ROC-AUC and PR-AUC, not accuracy. The chosen model catches about **81% of real no-shows**.
- **Safe action after a flag:** waiting list + morning confirmation call. The model never cancels anyone.
- **Leakage-aware evaluation:** patient-wise split, 5-fold cross-validation, hyper-parameter tuning, calibration and a fairness check by gender and age.
- **Feature engineering with an ablation table:** 9 → 22 features (time, derived and patient-history features) and an honest look at which ones actually helped.
- **Triage layer:** 13 departments, about 100 department-specific questions and red-flag alerts for emergencies.
- **Animated Nurse Maya:** time-aware greeting, silent lip-sync, typing effect, click to skip.
- **Deployed:** live on Streamlit Community Cloud, code on GitHub.

---

## 🗺️ How the System Works

```
┌──────────────────────────┐   ┌───────────────────────────┐   ┌───────────────────────────┐
│ 1. Raw Clinic Data       │──▶│ 2. Feature Engineering    │──▶│ 3. Model & Threshold     │
│ 110,527 appointments     │   │ features.py: 9 → 22 cols  │   │ Random Forest (0.50 cut)  │
└──────────────────────────┘   └───────────────────────────┘   └─────────────┬─────────────┘
                                                                              │
                                                                              ▼
┌──────────────────────────┐   ┌───────────────────────────┐   ┌───────────────────────────┐
│ 5. Actionable Plan       │◀──│ 4. Nurse Maya Web App     │◀──│ Saved files              │
│ Waitlist + morning call  │   │ triage.py (rules) +       │   │ model.pkl + meta.json     │
│ + doctor summary         │   │ risk score (ML)           │   └───────────────────────────┘
└──────────────────────────┘   └───────────────────────────┘
```

Two things are kept apart on purpose: **the no-show risk comes from machine learning, the department routing and red flags come from plain rules.** More on why in the web-app section.

---

## 📊 Step 1: Understanding the Data

I used the Kaggle **Medical Appointment No Shows** dataset: 110,527 rows, 14 columns, one row per appointment. After removing 6 invalid rows (a negative age and appointments dated before their booking), 110,521 remain, from 62,298 different patients.

The first chart I drew was the split itself, and it already changes how you should judge a model: **22,319 no-shows (20.19%)** and 88,208 attended visits. A lazy tool that says "everyone will come" is right 80% of the time and catches **zero** no-shows.

Then I created one new column, `wait_days` (days between booking and appointment). It turned out to be the most important thing in the whole project:

| Waiting time | No-show rate |
| :--- | :---: |
| Same day | 4.65% |
| 1 to 7 days | 24.15% |
| 8 to 30 days | 31.72% |
| More than 30 days | 33.00% |

![No-show rate by waiting days](assets/fig3_noshow_by_wait_days.png)

Same-day patients almost always come. Book them even a few days ahead and they miss about **five times** as often.

**The SMS twist:** patients who received a reminder SMS missed *more* (27.57%) than those who did not (16.70%). That looks backwards until you think about when SMS gets sent: mostly for appointments booked far in advance, which are the risky ones anyway. So SMS and no-shows travel together here, but I do not claim SMS causes no-shows.

---

## 🧪 Step 2: Why I Didn't Just Chase "Accuracy"

I trained three models on the same 9 features (age, gender, scholarship, hypertension, diabetes, alcoholism, handicap, SMS received, wait_days) with an 80/20 split and `class_weight="balanced"`:

| Model | Accuracy | Recall (No-Show) | Precision | ROC-AUC | Decision |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Logistic Regression | 66.41% | 55.57% | 31.30% | 0.6640 | Misses nearly half of real no-shows |
| Decision Tree | 58.86% | 80.37% | 30.39% | 0.7191 | Strong recall, slightly lower AUC |
| **Random Forest (chosen)** | **58.60%** | **80.91%** | 30.32% | **0.7222** | Best recall and ROC-AUC |

Yes, the accuracy of my chosen model is *lower* than the 79.81% of the lazy "everyone attends" tool. That is deliberate: to catch no-shows the model has to flag a lot of people, and recall is what the clinic cares about.

---

## 🏥 Step 3: What Does Threshold 0.50 Mean for a Clinic?

On the test set (4,463 real no-shows):

| | Predicted: will attend | Predicted: no-show |
| :--- | :---: | :---: |
| **Actually attended** | 9,343 (correctly cleared) | 8,299 (false alarm) |
| **Actually no-show** | 852 (missed) | **3,611 (caught)** |

- **Recall 0.8091:** 3,611 of 4,463 no-shows caught.
- **Precision 0.3032:** about 7 of every 10 flagged patients still show up.
- A flagged patient is about **1.5 times** more likely to be a no-show than an average one.

So the clinic **never cancels a flagged slot automatically**. Instead:

1. Put a backup patient on a **waiting list** for that slot.
2. On the **morning of the visit**, call both patients to confirm.
3. If the first one confirms, nothing changes. If not, the backup takes the slot.

The threshold is a dial. A higher one means fewer, more accurate flags but many missed no-shows:

| Threshold | Recall | Precision | Share of appointments flagged |
| :---: | :---: | :---: | :---: |
| 0.40 | 0.9175 | 0.2846 | about 65% |
| **0.50 (used)** | **0.8091** | **0.3032** | **about 54%** |
| 0.60 | 0.5429 | 0.3430 | about 32% |
| 0.65 | 0.3491 | 0.3664 | about 19% |

---

## 🔬 Step 4: Advanced Evaluation (Notebook Part 2)

The first version used one random split. But a patient can have several appointments, so the same person could land in both train and test and make the results look better than they are. In Part 2 of `project.ipynb` I:

- **Split patient-wise** (`StratifiedGroupKFold`), so no patient is in both parts. The notebook checks this: patients in both = **0**. Train 88,920 rows, test 21,601 rows, no-show share 20.18% / 20.24%.
- Ran **5-fold cross-validation** to see whether the results are stable.
- **Tuned** the Random Forest with `RandomizedSearchCV` (12 combinations, scored on PR-AUC).
- Added a fourth model, **Hist Gradient Boosting**, to compare.
- Checked **precision-recall curves**, **calibration** and **fairness** by gender and age group.

**Results on the patient-wise test set (threshold 0.50):**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 0.6619 | 0.3143 | 0.5675 | 0.4045 | 0.6638 | 0.2976 |
| Decision Tree | 0.5807 | 0.3030 | 0.8246 | 0.4432 | 0.7199 | 0.3463 |
| Random Forest | 0.5845 | 0.3039 | 0.8156 | 0.4428 | 0.7245 | 0.3565 |
| Hist Gradient Boosting | 0.5759 | 0.3017 | 0.8337 | 0.4431 | 0.7279 | 0.3585 |
| **Random Forest (tuned)** | 0.5812 | 0.3042 | 0.8307 | 0.4453 | 0.7272 | 0.3592 |

A model with no skill gets a PR-AUC equal to the no-show share (**0.2024** here), so all models are clearly above guessing. Best tuned settings: `n_estimators=300`, `max_depth=10`, `min_samples_leaf=10`, `max_features="sqrt"`.

**5-fold patient-wise cross-validation (mean ± std):**

| Model | Recall | Precision | F1 | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 0.560 ± 0.014 | 0.318 ± 0.008 | 0.406 ± 0.009 | 0.667 ± 0.004 | 0.300 ± 0.007 |
| Decision Tree | 0.793 ± 0.018 | 0.304 ± 0.002 | 0.440 ± 0.002 | 0.719 ± 0.005 | 0.342 ± 0.004 |
| **Random Forest** | **0.802 ± 0.009** | 0.305 ± 0.003 | 0.442 ± 0.003 | 0.726 ± 0.003 | 0.356 ± 0.005 |
| Hist Gradient Boosting | 0.819 ± 0.009 | 0.304 ± 0.003 | 0.443 ± 0.003 | 0.727 ± 0.003 | 0.357 ± 0.005 |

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

- After the patient-wise split the results stayed almost the same (Random Forest recall 0.8156 and ROC-AUC 0.7245, against 0.8091 and 0.7222 before). Repeated patients did not inflate my first results in a noticeable way.
- The small ± values show the results are stable across folds.
- Tuning and Hist Gradient Boosting added only tiny gains, inside the ± range. Changing the algorithm was not going to move the score much.
- Gender makes almost no difference, but the model is **much weaker for patients aged 61+** (recall 0.452 against 0.83 to 0.94 elsewhere). One threshold is not equally good for everyone. I did not investigate the reason.

---

## 🧬 Step 5: Better Features (Notebook Part 3, the deployed model)

If the algorithm is not the bottleneck, maybe the inputs are. I rebuilt the feature set in one shared file, **`features.py`**, which both the notebook and the app import, so training and the live app can never drift apart.

| Group | Features |
| :--- | :--- |
| Original (9) | Age, Gender, Scholarship, Hipertension, Diabetes, Alcoholism, Handcap, SMS_received, wait_days |
| Time (3) | appointment weekday, booking weekday, booking time of day (morning / afternoon / evening) |
| Derived (7) | same-day flag, log of wait, wait band, age group, number of conditions, has any condition, SMS × wait |
| Patient history (3) | earlier appointments, earlier no-shows, smoothed earlier no-show rate |

History only counts appointments that happened **before** the one being predicted, otherwise the answer leaks into the input. I checked this against a brute-force calculation on random rows (0 mismatches).

**Ablation: same split, same Random Forest, only the input columns change**

| Feature set | Features | ROC-AUC | PR-AUC | Recall | Precision |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 1. Original | 9 | 0.7263 | 0.3587 | 0.8150 | 0.3070 |
| 2. + time | 12 | 0.7268 | 0.3603 | 0.8067 | 0.3067 |
| 3. + derived | 19 | 0.7275 | 0.3630 | 0.7923 | 0.3091 |
| 4. + patient history (**deployed**) | 22 | **0.7311** | **0.3634** | 0.8090 | 0.3099 |

**What I learned, honestly:**

- The gain is small, about **+0.005** in both ROC-AUC and PR-AUC. More features helped a little, not a lot. The ceiling seems to be the information in the data itself.
- **Patient history barely helped.** I expected it to be the star. It wasn't, because only about 28% of appointments have any earlier appointment from the same patient, and the file covers a short time window. The idea is sound; this dataset just cannot show it. It stays in the project because showing a feature that did not help is more honest than hiding it.
- The most-used inputs are all about waiting time and age (shuffling a feature on the test set and measuring the drop in PR-AUC):

| Feature | Drop in PR-AUC when shuffled |
| :--- | :---: |
| wait_days | 0.0282 |
| log_wait | 0.0237 |
| Age | 0.0219 |
| wait_band | 0.0186 |
| same_day | 0.0132 |
| age_group | 0.0074 |
| SMS_received | 0.0033 |

- `wait_days`, `log_wait`, `wait_band` and `same_day` are four versions of one idea, so they share the credit.
- I also tried the neighbourhood's past no-show rate. It gave the biggest jump (ROC-AUC 0.7353, PR-AUC 0.373), but I **did not deploy it**: the neighbourhood names are specific to Brazil and would not carry over to another city.

**Do the Low / Medium / High tiers mean what they say?** I checked them on test patients the model never saw:

| Tier | Appointments | Actual no-show rate | Share of all no-shows |
| :--- | :---: | :---: | :---: |
| Low (below 0.35) | 7,345 | **4.2%** | 7.0% |
| Medium (0.35 to 0.50) | 2,842 | **18.6%** | 12.1% |
| High (0.50 and above) | 11,414 | **31.0%** | 80.9% |

The real no-show rate climbs cleanly from Low to High, so the labels are honest.

> **The deployed app uses the 22-feature Random Forest** (`model.pkl` + `meta.json`). The notebook's Part 2 tables above were run on the 9-feature models, and the fairness table has not been re-run on the 22-feature model yet.

---

## 🎮 Inside the Web App: Meet Nurse Maya

![Result screen of the app](assets/nurse_result.png)

*The result scene. The numbers in this screenshot are an example, not a real patient.*

A form with 20 boxes is tiring for a receptionist and dull for a patient, so `app.py` turns check-in into a short conversation:

| Scene | What happens |
| :--- | :--- |
| **Greeting** | "Good morning / afternoon / evening", picked from your own browser clock. She talks silently: her mouth changes shape with the letters (wide for *a*, round for *o* and *u*, closed for *b*, *m*, *p*) while the same words type into the dialogue box. She blinks too. Click to skip; people with "reduce motion" turned on get the text instantly. |
| **Emergency check** | First thing, before anything else. |
| **Previous visits** | Feeds the patient-history features. |
| **Reason for visit** | Type it in your own words, even in Hinglish (*aankh*, *kaan*, *daant*), and she suggests a department. |
| **Basics** | Age and gender. |
| **Department questions** | Different questions for each department, shown in small groups. |
| **Safety questions, conditions, booking** | Warning signs, existing conditions, and how many days ahead the visit is. |
| **Result** | Risk bar and tier, red-flag alerts, a plan for the front desk, a what-if chart, and a summary for the doctor you can download as a text file. |

### 🧭 The triage layer, explained honestly

This part is **rule-based. It is not machine learning and it is not a diagnosis.**

- **13 departments:** General Medicine, Eye, ENT, Skin, Orthopaedics, Cardiology, Gastroenterology, Respiratory, Neurology, Women's Health, Dental, Mental Health and Paediatrics.
- **About 100 questions**, each shown only when an earlier answer makes it relevant.
- **Three alert levels:** emergency, urgent and note. An emergency answer (sudden loss of vision, for example) tells the patient to get emergency care straight away (112 in India).
- Young children are routed to Paediatrics automatically, and Women's Health is offered only where it applies.
- For mental-health concerns the app shows the Tele-MANAS helpline (14416).

**Why rules and not ML?** Because the no-show dataset has no symptoms in it. I cannot honestly claim a model "learned" anything about eyes or hearts from it. So the app makes only the promises it can keep: the right specialist, a doctor who is prepared, and warning signs that are not ignored. It does not promise a diagnosis or a cure, and the symptom answers never change the no-show score.

**The what-if chart:** it shows how the model's risk changes as `wait_days` changes for the same patient (SMS held fixed, for the reason in Step 1). It shows what the model learned, not proof that shortening the wait will cause fewer no-shows.

---

## 🚀 Quickstart: Run It on Your Machine

### Prerequisites

- **Python 3.10 to 3.13** (see Engineering Challenges below if you are on 3.14)
- `pip`

### 1. Clone the repository

```bash
git clone https://github.com/himani-aiml/no-show-prediction.git
cd no-show-prediction
```

### 2. Create a virtual environment (recommended)

```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Launch the app

```bash
streamlit run app.py
```

Open **http://localhost:8501**, say hello to Nurse Maya and try a same-day booking against a 30-day one.

### Re-running the notebook

`project.ipynb` needs `KaggleV2-May-2016.csv` and `features.py` in the same folder as the notebook (both are in this repo). Run it from top to bottom; Part 3 imports `features.py`.

---

## 📁 Project Structure

```text
├── .streamlit/
│   └── config.toml        app theme
├── assets/                screenshots and charts used in this README
├── .gitignore
├── KaggleV2-May-2016.csv  the dataset
├── LICENSE
├── README.md
├── app.py                 Streamlit app: scenes, result page, what-if chart
├── stage.py               Nurse Maya: animated stage, lip-sync, typing effect
├── triage.py              departments, question bank, red flags, doctor summary
├── features.py            all feature engineering, shared by notebook and app
├── model.pkl              trained Random Forest (22 features)
├── meta.json              numbers learned from training data only (overall rate, smoothing)
├── project.ipynb          Part 1 baseline, Part 2 evaluation, Part 3 new features
└── requirements.txt
```

---

## ⚠️ Limitations

- The data is from clinics in **Brazil (May 2016)**, so results may not hold for clinics in India today.
- The model was **not tested in a real clinic.**
- Precision is about 30%, and about 54% of appointments get flagged at 0.50. That may be more confirmation calls than a small clinic can make.
- Recall is much lower for patients **aged 61+** (0.452). The risk score should decide *whom to call*, never *whom to refuse*.
- Feature importance and the SMS pattern show what the model uses, not what causes a no-show.
- Patient history added very little here because most patients appear only once in this file.
- The triage questions are a structured intake demo, **not medical advice**, and they do not change the no-show score.
- The fairness table was run on the 9-feature tuned model, not on the deployed 22-feature one.

---

## 🛠️ Engineering Challenges & How They Were Solved

1. **Python 3.14 and the pinned `scikit-learn`.**
   *Issue:* installing `scikit-learn==1.6.1` on Python 3.14 made pip compile it from source, which failed because my laptop had no C/C++ compiler.
   *Fix:* I installed a pre-built version for local testing, kept `requirements.txt` pinned to the version used for training, and deployed on Python 3.12.
2. **Missing `packaging` and `six`, and a slow app.**
   *Issue:* a fresh Windows environment complained about missing packages, and reloading `model.pkl` on every click made the app sluggish.
   *Fix:* installed the packages and wrapped model loading in `@st.cache_resource`.
3. **First deployment failed with `FileNotFoundError`.**
   *Issue:* I had forgotten to upload `model.pkl` to GitHub.
   *Fix:* uploaded it to the repo root, and the app started.
4. **"My best model has lower accuracy than doing nothing."**
   *Issue:* it looked like the project had failed.
   *Fix:* understanding why (balanced weights, flag more to catch more) and switching to recall, precision and PR-AUC.
5. **My patient-history idea mostly flopped.**
   *Issue:* I expected a big jump and got +0.0004 PR-AUC.
   *Fix:* checked for leakage first, then looked at the data and found that only about 28% of appointments have any earlier visit. I kept the feature and wrote the honest result down.

---

## 🔮 Future Roadmap

- **Cost-sensitive threshold slider:** let a clinic set the 0.50 cut by how many calls its staff can make in a day.
- **Group-aware thresholds:** a separate threshold or extra review for patients aged 61+, where recall is low.
- **Deploy a tuned model:** retrain the 22-feature model with the tuned settings or Hist Gradient Boosting and re-run the fairness table on it.
- **Longer history:** test patient-history features on data that covers years, not weeks.
- **Batch scoring:** upload a day's appointments as a CSV and score them all at once.
- **Live integration:** connect to clinic booking software and automatic WhatsApp or SMS reminders.
- **Indian clinic data:** retrain and test on local data.

---

## 👩‍💻 Author & Acknowledgements

- **Developer:** Himani (B.Tech CSE – AI & ML, DAV Institute of Engineering and Technology, Jalandhar)
- **Training & mentorship:** Data Science and Machine Learning training with **YBI Foundation** (15 June to 21 July 2026) under **Dr. Alok Yadav**
- **Dataset:** [Medical Appointment No Shows](https://www.kaggle.com/datasets/joniarroba/noshowappointments), Kaggle
- **Learning resources:** scikit-learn, pandas and Streamlit documentation, the CampusX Data Science Mentorship course, and published no-show research listed in my project report
- **AI tools:** I used AI assistants to talk through concepts, debug errors and help with parts of the app code, and I went through the results and decisions myself
- **Live app:** https://no-show-prediction-trespfb6cf7benw9ut98du.streamlit.app/
- **GitHub:** https://github.com/himani-aiml/no-show-prediction

Feedback is welcome. If something here is unclear or wrong, please open an issue.
