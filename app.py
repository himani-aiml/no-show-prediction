import streamlit as st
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
        st.success("Low risk.")