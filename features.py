"""Feature engineering shared by the notebook (training) and the app (prediction).

One function, `engineer`, builds every derived column. The notebook and the
app both call it, so the model sees exactly the same kind of inputs in both
places (no train/serve mismatch).

Raw columns the caller must supply:
    Age, Gender, Scholarship, Hipertension, Diabetes, Alcoholism, Handcap,
    SMS_received, wait_days, appt_dow, sched_part
Optional raw columns:
    prev_appts, prev_noshows   (patient history known at booking time)
    Neighbourhood              (only used if meta has neighbourhood rates)
"""
import json
import numpy as np
import pandas as pd

BASE = ["Age", "Gender", "Scholarship", "Hipertension", "Diabetes",
        "Alcoholism", "Handcap", "SMS_received", "wait_days"]

# groups of engineered features (used for the ablation table in the notebook)
TIME_FEATURES = ["appt_dow", "sched_dow", "sched_part"]
DERIVED_FEATURES = ["same_day", "log_wait", "wait_band", "age_group",
                    "comorbidity_count", "has_condition", "sms_x_wait"]
HISTORY_FEATURES = ["prev_appts", "prev_noshows", "prev_noshow_rate"]

FEATURES_V2 = BASE + TIME_FEATURES + DERIVED_FEATURES + HISTORY_FEATURES

DEFAULT_META = {
    "global_rate": 0.2019,   # overall no-show share, replaced when the notebook saves meta
    "hist_smooth": 2.0,      # how strongly a short history is pulled toward the global rate
    "nb_smooth": 20.0,
    "nb_rates": {},
}


def wait_band(days):
    """0 = same day, 1 = 1-7 days, 2 = 8-30 days, 3 = more than 30 days."""
    return np.select([days <= 0, days <= 7, days <= 30], [0, 1, 2], default=3)


def age_group(age):
    """0: 0-12, 1: 13-17, 2: 18-29, 3: 30-44, 4: 45-59, 5: 60+"""
    return np.select([age <= 12, age <= 17, age <= 29, age <= 44, age <= 59],
                     [0, 1, 2, 3, 4], default=5)


def engineer(df, meta=None):
    """Return a copy of df with all engineered columns added."""
    meta = {**DEFAULT_META, **(meta or {})}
    d = df.copy()
    d["wait_days"] = d["wait_days"].clip(lower=0)

    d["sched_dow"] = (d["appt_dow"] - d["wait_days"]) % 7
    d["same_day"] = (d["wait_days"] == 0).astype(int)
    d["log_wait"] = np.log1p(d["wait_days"])
    d["wait_band"] = wait_band(d["wait_days"])
    d["age_group"] = age_group(d["Age"])
    d["comorbidity_count"] = (d["Hipertension"] + d["Diabetes"]
                              + d["Alcoholism"] + (d["Handcap"] > 0).astype(int))
    d["has_condition"] = (d["comorbidity_count"] > 0).astype(int)
    d["sms_x_wait"] = d["SMS_received"] * d["wait_days"]

    if "prev_appts" not in d:
        d["prev_appts"] = 0
    if "prev_noshows" not in d:
        d["prev_noshows"] = 0
    a = meta["hist_smooth"]
    g = meta["global_rate"]
    d["prev_noshow_rate"] = (d["prev_noshows"] + a * g) / (d["prev_appts"] + a)

    if "Neighbourhood" in d and meta["nb_rates"]:
        d["neighbourhood_rate"] = d["Neighbourhood"].map(meta["nb_rates"]).fillna(g)
    return d


# ---------- helpers used only while training (notebook) ----------

def add_time_parts(df):
    """appt_dow and sched_part from the two date columns."""
    d = df.copy()
    d["appt_dow"] = d["AppointmentDay"].dt.dayofweek
    hour = d["ScheduledDay"].dt.hour
    d["sched_part"] = np.select([hour < 12, hour < 17], [0, 1], default=2)  # morning / afternoon / evening
    return d


def add_history(df):
    """prev_appts and prev_noshows for each row, using ONLY earlier appointments of the same patient.

    An earlier appointment counts only if its AppointmentDay is before the day
    the current appointment was booked, because that is when its outcome is
    already known. This avoids using the future to predict the past.
    """
    d = df.copy()
    d["_booked"] = d["ScheduledDay"].dt.normalize()
    d["_appt"] = d["AppointmentDay"].dt.normalize()
    prev_a = np.zeros(len(d), dtype=int)
    prev_n = np.zeros(len(d), dtype=int)
    pos = {ix: i for i, ix in enumerate(d.index)}
    for _, g in d.groupby("PatientId", sort=False):
        if len(g) == 1:
            continue
        order = g.sort_values("_appt")
        appt = order["_appt"].values
        cum_no = np.cumsum(order["target"].values)
        idx = np.searchsorted(appt, g["_booked"].values, side="left")  # appointments strictly before booking day
        for ix, k in zip(g.index, idx):
            prev_a[pos[ix]] = k
            prev_n[pos[ix]] = cum_no[k - 1] if k > 0 else 0
    d["prev_appts"] = prev_a
    d["prev_noshows"] = prev_n
    return d.drop(columns=["_booked", "_appt"])


def fit_meta(train_df, smooth_hist=2.0, smooth_nb=20.0):
    """Learn the numbers the app needs. Call on TRAINING rows only."""
    g = float(train_df["target"].mean())
    meta = {"global_rate": g, "hist_smooth": smooth_hist, "nb_smooth": smooth_nb, "nb_rates": {}}
    if "Neighbourhood" in train_df:
        s = train_df.groupby("Neighbourhood")["target"].agg(["sum", "count"])
        rates = (s["sum"] + smooth_nb * g) / (s["count"] + smooth_nb)
        meta["nb_rates"] = {k: round(float(v), 5) for k, v in rates.items()}
    return meta


def save_meta(meta, features, path="meta.json"):
    with open(path, "w") as f:
        json.dump({**meta, "features": list(features)}, f)


def load_meta(path="meta.json"):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
