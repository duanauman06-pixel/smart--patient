import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date
from database import init_db, add_patient, list_patients, add_reading, get_readings, get_patient
from clinical_rules import assess_reading, format_observations
from ai_agents import run_patient_analysis, run_trend_analysis, run_alert_review, adk_status

st.set_page_config(page_title="SmartPatient | Care Dashboard", page_icon="🩺", layout="wide")
init_db()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f5f8fc; }
[data-testid="stSidebar"] { background: #102a43; }
[data-testid="stSidebar"] * { color: #f2f7fb !important; }
.block-container { padding-top: 1.6rem; max-width: 1450px; }
.hero { background: linear-gradient(115deg,#102a43,#176b78); padding: 1.5rem 1.8rem; border-radius: 18px; color: white; margin-bottom: 1.2rem; }
.hero h1 { color: white; margin: 0; font-size: 2rem; }
.hero p { color: #d8edf0; margin: .35rem 0 0; }
.metric-card { background: white; border: 1px solid #e6edf3; border-radius: 15px; padding: 1rem 1.1rem; box-shadow: 0 3px 12px rgba(16,42,67,.04); }
.metric-label { color:#627d98; font-size:.82rem; font-weight:600; }
.metric-value { color:#102a43; font-size:1.65rem; font-weight:700; margin-top:.2rem; }
.metric-note { color:#829ab1; font-size:.78rem; }
div[data-testid="stForm"] { background:white; padding:1rem; border-radius:14px; border:1px solid #e6edf3; }
.stButton>button[kind="primary"] { background:#087e8b; border:0; }
.small-muted { color:#627d98; font-size:.85rem; }
</style>
""", unsafe_allow_html=True)

def metric(label, value, note="Latest recorded"):
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🩺 SmartPatient")
    st.caption("AI-assisted vital signs journal")
    page = st.radio("NAVIGATION", ["Overview", "Patients", "Add Reading", "Health Trends", "AI Insights", "Reports"])
    st.divider()
    st.caption("Prototype • Manual data entry")
    st.caption("ADK: " + ("Configured" if adk_status() else "Not configured"))

st.markdown('<div class="hero"><h1>SmartPatient</h1><p>Clearer vital-sign tracking. More informed conversations with care teams.</p></div>', unsafe_allow_html=True)

patients = list_patients()
patient_ids = [p["patient_id"] for p in patients]
patient_labels = {p["patient_id"]: f'{p["patient_id"]} — {p["display_name"]}' for p in patients}

def choose_patient():
    if not patients:
        st.info("No patients yet. Add a patient profile to begin.")
        return None
    pid = st.selectbox("Select patient", patient_ids, format_func=lambda x: patient_labels[x], key="patient_select")
    return pid

if page == "Overview":
    readings_all = []
    for p in patients:
        df = get_readings(p["patient_id"])
        if not df.empty:
            df["patient_id"] = p["patient_id"]
            readings_all.append(df)
    total_readings = sum(len(x) for x in readings_all) if readings_all else 0
    latest_df = pd.concat(readings_all) if readings_all else pd.DataFrame()
    latest = latest_df.sort_values("recorded_at").iloc[-1] if not latest_df.empty else None
    c1,c2,c3,c4 = st.columns(4)
    with c1: metric("Patient profiles", len(patients), "Stored locally in this app")
    with c2: metric("Readings recorded", total_readings, "Across all profiles")
    with c3: metric("Latest heart rate", f'{latest["heart_rate"]:.0f} bpm' if latest is not None else "—")
    with c4: metric("Latest SpO₂", f'{latest["spo2"]:.0f}%' if latest is not None else "—")
    st.subheader("Recent patient readings")
    if latest_df.empty:
        st.info("Your dashboard will populate when you add a patient and record their first reading.")
    else:
        st.dataframe(latest_df.sort_values("recorded_at", ascending=False).head(10), use_container_width=True, hide_index=True)
    st.subheader("Getting started")
    st.markdown("1. Create a patient profile in **Patients**.  2. Enter manually measured vital signs in **Add Reading**.  3. Review patterns in **Health Trends** and summaries in **AI Insights**.")

elif page == "Patients":
    left,right = st.columns([1,1.4], gap="large")
    with left:
        st.subheader("Add patient profile")
        with st.form("patient_form", clear_on_submit=True):
            pid = st.text_input("Patient ID", placeholder="e.g. SP-001")
            name = st.text_input("Display name", placeholder="Use initials or a non-identifying label")
            age = st.number_input("Age (years)", min_value=1, max_value=120, value=25)
            notes = st.text_area("Relevant context (optional)", placeholder="Avoid names, addresses, or other identifying details.")
            submitted = st.form_submit_button("Save patient", type="primary")
            if submitted:
                if not pid.strip() or not name.strip():
                    st.error("Please enter both a patient ID and display name.")
                else:
                    try:
                        add_patient(pid.strip(), name.strip(), int(age), notes.strip())
                        st.success("Patient profile saved.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not save profile: {e}")
    with right:
        st.subheader("Patient directory")
        if patients:
            st.dataframe(pd.DataFrame(patients)[["patient_id","display_name","age","created_at"]], use_container_width=True, hide_index=True)
        else:
            st.info("No patient profiles yet.")

elif page == "Add Reading":
    st.subheader("Record vital signs")
    pid = choose_patient()
    if pid:
        with st.form("reading_form"):
            st.caption("Enter readings from an appropriate measurement method. Leave unavailable values blank.")
            c1,c2 = st.columns(2)
            with c1:
                hr = st.number_input("Heart rate (bpm)", min_value=0, max_value=300, value=72)
                systolic = st.number_input("Systolic blood pressure (mmHg)", min_value=0, max_value=300, value=120)
                spo2 = st.number_input("Oxygen saturation SpO₂ (%)", min_value=0, max_value=100, value=98)
            with c2:
                diastolic = st.number_input("Diastolic blood pressure (mmHg)", min_value=0, max_value=200, value=80)
                temp = st.number_input("Temperature (°C)", min_value=25.0, max_value=45.0, value=36.8, step=0.1)
                symptoms = st.text_input("Symptoms / context (optional)", placeholder="e.g. resting, feverish, short of breath")
            measured_at = st.date_input("Measurement date", value=date.today())
            submitted = st.form_submit_button("Save vital reading", type="primary")
            if submitted:
                vals = {"heart_rate":hr,"systolic":systolic,"diastolic":diastolic,"spo2":spo2,"temperature":temp}
                if hr == 0 or systolic == 0 or diastolic == 0 or spo2 == 0:
                    st.error("Please enter non-zero values for heart rate, blood pressure and SpO₂.")
                else:
                    add_reading(pid, vals, symptoms, measured_at.isoformat())
                    st.success("Reading saved.")
                    result = assess_reading(vals, get_patient(pid)["age"])
                    for level,msg in result:
                        st.warning(msg) if level == "review" else st.error(msg) if level == "urgent" else st.info(msg)

elif page == "Health Trends":
    st.subheader("Vital-sign trends")
    pid = choose_patient()
    if pid:
        df = get_readings(pid)
        if df.empty:
            st.info("No readings available for this patient yet.")
        else:
            df["recorded_at"] = pd.to_datetime(df["recorded_at"])
            measure = st.selectbox("Choose measurement", ["heart_rate","systolic","diastolic","spo2","temperature"], format_func=lambda x: {"heart_rate":"Heart rate (bpm)","systolic":"Systolic BP (mmHg)","diastolic":"Diastolic BP (mmHg)","spo2":"SpO₂ (%)","temperature":"Temperature (°C)"}[x])
            fig = px.line(df.sort_values("recorded_at"), x="recorded_at", y=measure, markers=True, title="Recorded measurements over time")
            fig.update_layout(template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white", margin=dict(l=10,r=10,t=50,b=10))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df.sort_values("recorded_at", ascending=False), use_container_width=True, hide_index=True)

elif page == "AI Insights":
    st.subheader("AI-assisted patient review")
    st.caption("AI output is informational only and must be reviewed by a qualified healthcare professional.")
    pid = choose_patient()
    if pid:
        person = get_patient(pid)
        df = get_readings(pid)
        if df.empty:
            st.info("Add at least one reading before requesting AI insights.")
        else:
            latest = df.iloc[0].to_dict()
            vals = {k: float(latest[k]) for k in ["heart_rate","systolic","diastolic","spo2","temperature"]}
            rules = assess_reading(vals, person["age"])
            st.markdown("#### Rule-based safety screen")
            for level,msg in rules:
                if level == "urgent": st.error(msg)
                elif level == "review": st.warning(msg)
                else: st.info(msg)
            if st.button("Run AI agents", type="primary"):
                with st.spinner("Running patient analysis, trend and alert review agents..."):
                    a,b,c = st.tabs(["Patient analysis","Trend analysis","Alert review"])
                    analysis = run_patient_analysis(person, latest, rules)
                    trends = run_trend_analysis(person, df)
                    alerts = run_alert_review(person, latest, rules)
                with a: st.markdown(analysis)
                with b: st.markdown(trends)
                with c: st.markdown(alerts)
            st.caption("If Gemini credentials are not configured, the app provides a safe rule-based fallback summary.")

elif page == "Reports":
    st.subheader("Patient report")
    pid = choose_patient()
    if pid:
        df = get_readings(pid)
        if df.empty:
            st.info("No readings to export.")
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("Download readings as CSV", csv, file_name=f"smartpatient_{pid}_readings.csv", mime="text/csv")
            st.caption("CSV export contains the measurements entered into this prototype. Store and share it securely.")

st.divider()
st.markdown('<p class="small-muted">SmartPatient is an educational prototype, not a medical device. It does not diagnose, monitor continuously, or replace clinical judgement. For emergencies, contact local emergency services.</p>', unsafe_allow_html=True)
