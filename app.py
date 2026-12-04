import html
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ai_agents import adk_status, run_alert_review, run_patient_analysis, run_trend_analysis
from clinical_rules import assess_reading, format_observations
from database import add_patient, add_reading, get_patient, get_readings, init_db, list_patients

st.set_page_config(
    page_title="SmartPatient | Clinical Monitoring Dashboard",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)
init_db()

# ---------------------------------------------------------------------------
# Session State & Navigation Helpers
# ---------------------------------------------------------------------------
PAGES = ["Overview", "Patients", "Add Reading", "Health Trends", "AI Insights", "Reports"]
PAGE_LABELS = {
    "Overview": "📊  Overview",
    "Patients": "👥  Patients",
    "Add Reading": "➕  Add Reading",
    "Health Trends": "📈  Health Trends",
    "AI Insights": "✨  AI Insights",
    "Reports": "📄  Reports",
}

if "nav_page" not in st.session_state or st.session_state.nav_page not in PAGES:
    st.session_state.nav_page = "Overview"
if "selected_patient_id" not in st.session_state:
    st.session_state.selected_patient_id = None
if "ai_cache" not in st.session_state:
    st.session_state.ai_cache = {}


def navigate_to(page_name, patient_id=None):
    st.session_state.nav_page = page_name
    if patient_id is not None:
        st.session_state.selected_patient_id = patient_id


# ---------------------------------------------------------------------------
# Global Design System CSS (High-Contrast Healthcare SaaS Theme)
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --sp-navy: #142B4A;
    --sp-teal: #0D9488;
    --sp-teal-dark: #0F766E;
    --sp-bg: #F5F8FC;
    --sp-card: #FFFFFF;
    --sp-text: #172B4D;
    --sp-muted: #64748B;
    --sp-border: #E2E8F0;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* Main App Canvas & Header */
.stApp, [data-testid="stAppViewContainer"] {
    background-color: #F5F8FC !important;
    color: #172B4D !important;
}

[data-testid="stHeader"] {
    background-color: #F5F8FC !important;
}

[data-testid="stHeader"] button, [data-testid="stHeader"] svg {
    color: #142B4A !important;
    fill: #142B4A !important;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1420px;
}

/* Typography Contrast in Main Area */
[data-testid="stAppViewContainer"] h1,
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3,
[data-testid="stAppViewContainer"] h4,
[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] label {
    color: #172B4D;
}

[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p,
.stCaption {
    color: #64748B !important;
}

[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
    color: #172B4D !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}

/* Form Controls & Inputs */
[data-testid="stAppViewContainer"] input,
[data-testid="stAppViewContainer"] textarea {
    color: #172B4D !important;
    background-color: #FFFFFF !important;
    -webkit-text-fill-color: #172B4D !important;
}

[data-testid="stAppViewContainer"] [data-baseweb="input"] > div,
[data-testid="stAppViewContainer"] [data-baseweb="textarea"] > div,
[data-testid="stAppViewContainer"] [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    color: #172B4D !important;
}

[data-testid="stAppViewContainer"] [data-baseweb="select"] span,
[data-testid="stAppViewContainer"] [data-baseweb="select"] div {
    color: #172B4D !important;
}

/* Dropdown Popover Menus */
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="menu"],
[role="listbox"] {
    background-color: #FFFFFF !important;
    color: #172B4D !important;
    border: 1px solid #E2E8F0 !important;
}

[role="option"],
[data-baseweb="menu"] li {
    color: #172B4D !important;
    background-color: #FFFFFF !important;
}

[role="option"]:hover,
[data-baseweb="menu"] li:hover {
    background-color: #F1F5F9 !important;
    color: #142B4A !important;
}

/* Number input +/- buttons */
[data-testid="stNumberInput"] button {
    background-color: #F8FAFC !important;
    color: #142B4A !important;
    border-color: #CBD5E1 !important;
}

/* Forms */
div[data-testid="stForm"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 1.35rem !important;
    box-shadow: 0 2px 8px rgba(20, 43, 74, 0.04) !important;
}

/* Buttons */
[data-testid="stAppViewContainer"] button[kind="primary"],
[data-testid="stAppViewContainer"] [data-testid="baseButton-primary"] {
    background-color: #0D9488 !important;
    color: #FFFFFF !important;
    border: 1px solid #0D9488 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.1rem !important;
}

[data-testid="stAppViewContainer"] button[kind="primary"] p,
[data-testid="stAppViewContainer"] [data-testid="baseButton-primary"] p {
    color: #FFFFFF !important;
}

[data-testid="stAppViewContainer"] button[kind="primary"]:hover,
[data-testid="stAppViewContainer"] [data-testid="baseButton-primary"]:hover {
    background-color: #0F766E !important;
    border-color: #0F766E !important;
}

[data-testid="stAppViewContainer"] button[kind="secondary"],
[data-testid="stAppViewContainer"] [data-testid="baseButton-secondary"],
[data-testid="stAppViewContainer"] [data-testid="stDownloadButton"] button {
    background-color: #FFFFFF !important;
    color: #142B4A !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
}

[data-testid="stAppViewContainer"] button[kind="secondary"] p,
[data-testid="stAppViewContainer"] [data-testid="baseButton-secondary"] p,
[data-testid="stAppViewContainer"] [data-testid="stDownloadButton"] button p {
    color: #142B4A !important;
}

[data-testid="stAppViewContainer"] button[kind="secondary"]:hover,
[data-testid="stAppViewContainer"] [data-testid="baseButton-secondary"]:hover,
[data-testid="stAppViewContainer"] [data-testid="stDownloadButton"] button:hover {
    border-color: #0D9488 !important;
    background-color: #F0FDFA !important;
    color: #0F766E !important;
}

/* Tabs */
[data-baseweb="tab-list"] {
    gap: 0.4rem;
    border-bottom: 1px solid #E2E8F0;
    margin-bottom: 0.85rem;
}

[data-baseweb="tab"] {
    color: #64748B !important;
    font-weight: 600 !important;
    padding: 0.55rem 1rem !important;
    background: transparent !important;
}

[data-baseweb="tab"][aria-selected="true"] {
    color: #0D9488 !important;
    border-bottom: 2px solid #0D9488 !important;
}

/* Sidebar Styling */
[data-testid="stSidebar"] {
    background-color: #142B4A !important;
    border-right: 1px solid #1E3A5F;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #F8FAFC !important;
}

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #94A3B8 !important;
}

[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #94A3B8 !important;
    font-size: 0.74rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    gap: 0.35rem;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    width: 100%;
    padding: 0.6rem 0.85rem !important;
    border-radius: 10px !important;
    margin: 0 !important;
    transition: background-color 0.15s ease;
    cursor: pointer;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #CBD5E1 !important;
    font-weight: 500 !important;
    font-size: 0.94rem !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background-color: rgba(255, 255, 255, 0.08) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background-color: #0D9488 !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

/* Custom SaaS Components */
.sp-topbar {
    background-color: #142B4A;
    border-radius: 16px;
    padding: 1.45rem 1.75rem;
    margin-bottom: 1.35rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
    box-shadow: 0 4px 14px rgba(20, 43, 74, 0.10);
}

[data-testid="stAppViewContainer"] .sp-topbar-title {
    color: #FFFFFF !important;
    font-size: 1.55rem;
    font-weight: 700;
    margin: 0;
    line-height: 1.25;
}

[data-testid="stAppViewContainer"] .sp-topbar-sub {
    color: #E2E8F0 !important;
    font-size: 0.92rem;
    margin: 0.3rem 0 0 0;

}

.sp-topbar-meta {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    flex-wrap: wrap;
}

.sp-pill-dark {
    background-color: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #F8FAFC;
    padding: 0.42rem 0.85rem;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 500;
}

.sp-card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 2px 8px rgba(20, 43, 74, 0.04);
    margin-bottom: 0.9rem;
}

.sp-kpi-card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    box-shadow: 0 2px 8px rgba(20, 43, 74, 0.04);
    height: 100%;
}

.sp-kpi-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.45rem;
}

.sp-kpi-label {
    color: #64748B;
    font-size: 0.82rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}

.sp-kpi-icon {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
}

.sp-kpi-value {
    color: #142B4A;
    font-size: 1.85rem;
    font-weight: 700;
    line-height: 1.15;
    margin-bottom: 0.25rem;
}

.sp-kpi-note {
    color: #64748B;
    font-size: 0.8rem;
}

.sp-badge {
    display: inline-block;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    line-height: 1.3;
}

.sp-badge-normal { background-color: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; }
.sp-badge-review { background-color: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
.sp-badge-urgent { background-color: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }
.sp-badge-none   { background-color: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; }
.sp-badge-ai     { background-color: #CCFBF1; color: #0F766E; border: 1px solid #99F6E4; }

.sp-alert-box {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left-width: 4px;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    margin-bottom: 0.7rem;
}
.sp-alert-urgent { border-left-color: #DC2626; background-color: #FEF2F2; }
.sp-alert-review { border-left-color: #D97706; background-color: #FFFBEB; }
.sp-alert-normal { border-left-color: #059669; background-color: #ECFDF5; }

.sp-section-title {
    color: #142B4A;
    font-size: 1.05rem;
    font-weight: 700;
    margin: 0 0 0.75rem 0;
}

.sp-divider-label {
    color: #0D9488;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0.4rem 0 0.5rem 0;
    padding-bottom: 0.3rem;
    border-bottom: 1px solid #E2E8F0;
}

.sp-footer {
    margin-top: 2rem;
    padding-top: 1rem;
    border-top: 1px solid #E2E8F0;
    color: #64748B;
    font-size: 0.82rem;
    line-height: 1.5;
}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Clinical & Data Helpers
# ---------------------------------------------------------------------------
def esc(val):
    return html.escape("" if val is None else str(val))


def get_status_from_rules(rules):
    levels = {lvl for lvl, _ in rules}
    if "urgent" in levels:
        return "urgent", "Urgent"
    if "review" in levels:
        return "review", "Needs Review"
    return "normal", "Normal"


def status_badge_html(status_key, label=None):
    labels = {
        "urgent": "Urgent",
        "review": "Needs Review",
        "normal": "Normal",
        "none": "No Readings",
    }
    text = label or labels.get(status_key, "Unknown")
    css_class = {
        "urgent": "sp-badge-urgent",
        "review": "sp-badge-review",
        "normal": "sp-badge-normal",
        "none": "sp-badge-none",
    }.get(status_key, "sp-badge-none")
    return f'<span class="sp-badge {css_class}">{esc(text)}</span>'


def render_kpi_card(label, value, note, icon, icon_bg="#E6FFFA", icon_color="#0D9488"):
    st.markdown(
        f"""<div class="sp-kpi-card">
<div class="sp-kpi-header">
<span class="sp-kpi-label">{esc(label)}</span>
<span class="sp-kpi-icon" style="background:{icon_bg};color:{icon_color};">{icon}</span>
</div>
<div class="sp-kpi-value">{esc(value)}</div>
<div class="sp-kpi-note">{esc(note)}</div>
</div>""",
        unsafe_allow_html=True,
    )


def render_rule_alerts(rules):
    for level, msg in rules:
        if level == "urgent":
            cls, title = "sp-alert-urgent", "Urgent Clinical Prompt"
            title_color = "#991B1B"
        elif level == "review":
            cls, title = "sp-alert-review", "Review Recommended"
            title_color = "#92400E"
        else:
            cls, title = "sp-alert-normal", "No Screening Flags Triggered"
            title_color = "#166534"
        st.markdown(
            f"""<div class="sp-alert-box {cls}">
<div style="font-weight:700;font-size:0.86rem;color:{title_color};margin-bottom:0.2rem;">{title}</div>
<div style="color:#172B4D;font-size:0.9rem;line-height:1.45;">{esc(msg)}</div>
</div>""",
            unsafe_allow_html=True,
        )


def build_patient_summaries(patients):
    summaries = []
    all_readings_rows = []
    for p in patients:
        df = get_readings(p["patient_id"])
        if df.empty:
            summaries.append(
                {
                    "patient": p,
                    "df": df,
                    "count": 0,
                    "latest": None,
                    "rules": [],
                    "status_key": "none",
                    "status_label": "No Readings",
                    "last_recorded": "—",
                }
            )
            continue

        df_copy = df.copy()
        df_copy["patient_id"] = p["patient_id"]
        df_copy["display_name"] = p["display_name"]
        df_copy["age"] = p["age"]

        latest = df.iloc[0].to_dict()
        vals = {k: float(latest[k]) for k in ["heart_rate", "systolic", "diastolic", "spo2", "temperature"]}
        rules = assess_reading(vals, p["age"])
        status_key, status_label = get_status_from_rules(rules)

        summaries.append(
            {
                "patient": p,
                "df": df,
                "count": len(df),
                "latest": latest,
                "rules": rules,
                "status_key": status_key,
                "status_label": status_label,
                "last_recorded": str(latest["recorded_at"]),
            }
        )

        for _, row in df_copy.iterrows():
            r_vals = {k: float(row[k]) for k in ["heart_rate", "systolic", "diastolic", "spo2", "temperature"]}
            r_rules = assess_reading(r_vals, p["age"])
            r_key, r_label = get_status_from_rules(r_rules)
            all_readings_rows.append(
                {
                    "patient_id": p["patient_id"],
                    "display_name": p["display_name"],
                    "age": p["age"],
                    "heart_rate": float(row["heart_rate"]),
                    "systolic": float(row["systolic"]),
                    "diastolic": float(row["diastolic"]),
                    "spo2": float(row["spo2"]),
                    "temperature": float(row["temperature"]),
                    "symptoms": row["symptoms"] or "",
                    "recorded_at": str(row["recorded_at"]),
                    "status_key": r_key,
                    "status_label": r_label,
                    "rules": r_rules,
                }
            )
    return summaries, all_readings_rows


def choose_patient(patients, key_suffix):
    if not patients:
        st.info("No patient profiles found. Create a patient profile in the **Patients** page to begin.")
        return None
    patient_ids = [p["patient_id"] for p in patients]
    patient_labels = {p["patient_id"]: f"{p['patient_id']} — {p['display_name']} (Age {p['age']})" for p in patients}

    default_index = 0
    if st.session_state.selected_patient_id in patient_ids:
        default_index = patient_ids.index(st.session_state.selected_patient_id)

    pid = st.selectbox(
        "Select Patient",
        patient_ids,
        index=default_index,
        format_func=lambda x: patient_labels[x],
        key=f"patient_select_{key_suffix}",
    )
    st.session_state.selected_patient_id = pid
    return pid


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------
ai_ready = adk_status()

with st.sidebar:
    st.markdown(
        """<div style="padding:0.25rem 0 0.75rem 0;">
<div style="display:flex;align-items:center;gap:0.65rem;">
<div style="width:38px;height:38px;border-radius:10px;background:#0D9488;display:flex;align-items:center;justify-content:center;font-size:1.25rem;color:#FFFFFF;">🩺</div>
<div>
<div style="color:#FFFFFF;font-size:1.18rem;font-weight:700;line-height:1.1;">SmartPatient</div>
<div style="color:#94A3B8;font-size:0.75rem;">Vital Signs & AI Journal</div>
</div>
</div>
</div>""",
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Navigation",
        PAGES,
        format_func=lambda p: PAGE_LABELS[p],
        key="nav_page",
    )

    st.markdown("<hr style='border-color:#26446B;margin:1rem 0;'>", unsafe_allow_html=True)

    dot_color = "#10B981" if ai_ready else "#F59E0B"
    ai_label = "Gemini ADK Connected" if ai_ready else "Rule-Based Fallback"
    st.markdown(
        f"""<div style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.12);border-radius:12px;padding:0.8rem 0.9rem;">
<div style="color:#94A3B8;font-size:0.72rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.4rem;">System Status</div>
<div style="display:flex;align-items:center;gap:0.45rem;color:#F8FAFC;font-size:0.82rem;font-weight:500;margin-bottom:0.25rem;">
<span style="width:8px;height:8px;border-radius:50%;background:{dot_color};display:inline-block;"></span>
{ai_label}
</div>
<div style="color:#94A3B8;font-size:0.75rem;">Mode: Manual Entry Prototype</div>
</div>""",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Load Shared Data & Top Header
# ---------------------------------------------------------------------------
patients = list_patients()
summaries, all_readings_rows = build_patient_summaries(patients)
today_str = datetime.now().strftime("%A, %B %d, %Y")
today_iso = date.today().isoformat()

PAGE_SUBTITLES = {
    "Overview": "Clinical monitoring summary, recent vital signs, and active screening alerts.",
    "Patients": "Search patient profiles, inspect latest vitals, and register new de-identified profiles.",
    "Add Reading": "Record manually measured vital signs with immediate rule-based safety screening.",
    "Health Trends": "Visualize longitudinal heart rate, blood pressure, oxygen saturation, and temperature.",
    "AI Insights": "Non-diagnostic patient summaries, trend interpretations, and alert reviews.",
    "Reports": "Structured patient health summaries and secure CSV/text exports.",
}

st.markdown(
    f"""<div class="sp-topbar">
<div>
<h1 class="sp-topbar-title">{esc(page)}</h1>
<p class="sp-topbar-sub">{esc(PAGE_SUBTITLES[page])}</p>
</div>
<div class="sp-topbar-meta">
<span class="sp-pill-dark">📅 {esc(today_str)}</span>
<span class="sp-pill-dark">👥 {len(patients)} Patient{'' if len(patients) == 1 else 's'}</span>
</div>
</div>""",
    unsafe_allow_html=True,
)


# ===========================================================================
# PAGE 1: OVERVIEW
# ===========================================================================
if page == "Overview":
    total_patients = len(patients)
    attention_count = sum(1 for s in summaries if s["status_key"] in ("urgent", "review"))
    total_readings = len(all_readings_rows)
    readings_today = sum(1 for r in all_readings_rows if r["recorded_at"].startswith(today_iso))
    normal_readings = sum(1 for r in all_readings_rows if r["status_key"] == "normal")
    normal_pct = f"{(normal_readings / total_readings * 100):.0f}%" if total_readings > 0 else "—"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card(
            "Total Patients",
            total_patients,
            "Active local profiles",
            "👥",
            icon_bg="#E0F2FE",
            icon_color="#0369A1",
        )
    with c2:
        render_kpi_card(
            "Requiring Attention",
            attention_count,
            "Latest reading flagged Urgent/Review",
            "⚠️",
            icon_bg="#FEF3C7" if attention_count > 0 else "#DCFCE7",
            icon_color="#D97706" if attention_count > 0 else "#16A34A",
        )
    with c3:
        render_kpi_card(
            "Readings Today",
            readings_today,
            f"Recorded on {today_iso}",
            "📋",
            icon_bg="#CCFBF1",
            icon_color="#0D9488",
        )
    with c4:
        render_kpi_card(
            "Normal Readings Rate",
            normal_pct,
            f"{normal_readings} of {total_readings} total readings" if total_readings else "No readings recorded yet",
            "💚",
            icon_bg="#DCFCE7",
            icon_color="#16A34A",
        )

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # Health Status Distribution & Quick Actions
    left_status, right_actions = st.columns([1.35, 1], gap="large")
    with left_status:
        urgent_p = sum(1 for s in summaries if s["status_key"] == "urgent")
        review_p = sum(1 for s in summaries if s["status_key"] == "review")
        normal_p = sum(1 for s in summaries if s["status_key"] == "normal")
        none_p = sum(1 for s in summaries if s["status_key"] == "none")
        denom = max(total_patients, 1)

        st.markdown(
            f"""<div class="sp-card">
<div class="sp-section-title">Patient Health Status Overview</div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.75rem;margin-bottom:0.9rem;">
<div style="background:#ECFDF5;border:1px solid #BBF7D0;border-radius:10px;padding:0.7rem;">
<div style="color:#166534;font-size:0.76rem;font-weight:600;">Normal</div>
<div style="color:#14532D;font-size:1.35rem;font-weight:700;">{normal_p}</div>
</div>
<div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:10px;padding:0.7rem;">
<div style="color:#92400E;font-size:0.76rem;font-weight:600;">Needs Review</div>
<div style="color:#78350F;font-size:1.35rem;font-weight:700;">{review_p}</div>
</div>
<div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:10px;padding:0.7rem;">
<div style="color:#991B1B;font-size:0.76rem;font-weight:600;">Urgent</div>
<div style="color:#7F1D1D;font-size:1.35rem;font-weight:700;">{urgent_p}</div>
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.7rem;">
<div style="color:#475569;font-size:0.76rem;font-weight:600;">No Readings</div>
<div style="color:#1E293B;font-size:1.35rem;font-weight:700;">{none_p}</div>
</div>
</div>
<div style="height:10px;border-radius:999px;background:#E2E8F0;overflow:hidden;display:flex;">
<div style="width:{normal_p / denom * 100:.1f}%;background:#10B981;"></div>
<div style="width:{review_p / denom * 100:.1f}%;background:#F59E0B;"></div>
<div style="width:{urgent_p / denom * 100:.1f}%;background:#EF4444;"></div>
<div style="width:{none_p / denom * 100:.1f}%;background:#94A3B8;"></div>
</div>
<div style="color:#64748B;font-size:0.78rem;margin-top:0.5rem;">Distribution based on each patient's most recently recorded vital signs.</div>
</div>""",
            unsafe_allow_html=True,
        )

    with right_actions:
        st.markdown(
            """<div class="sp-card" style="margin-bottom:0.55rem;">
<div class="sp-section-title">Quick Clinical Actions</div>
<div style="color:#64748B;font-size:0.84rem;">Jump directly to common monitoring workflows.</div>
</div>""",
            unsafe_allow_html=True,
        )
        qa1, qa2 = st.columns(2)
        with qa1:
            st.button("➕ Record Vitals", type="primary", use_container_width=True, on_click=navigate_to, args=("Add Reading",))
            st.button("📈 Health Trends", use_container_width=True, on_click=navigate_to, args=("Health Trends",))
        with qa2:
            st.button("👥 Manage Patients", use_container_width=True, on_click=navigate_to, args=("Patients",))
            st.button("✨ AI Insights", use_container_width=True, on_click=navigate_to, args=("AI Insights",))

    # Recent Patient Activity & Recent Health Alerts
    act_col, alert_col = st.columns([1.35, 1], gap="large")
    with act_col:
        st.markdown('<div class="sp-section-title">Recent Patient Activity</div>', unsafe_allow_html=True)
        if not all_readings_rows:
            st.markdown(
                """<div class="sp-card">
<div style="font-weight:600;color:#142B4A;margin-bottom:0.3rem;">No readings recorded yet</div>
<div style="color:#64748B;font-size:0.88rem;">Create a patient profile in <b>Patients</b> and record their first vital signs in <b>Add Reading</b> to populate live monitoring activity.</div>
</div>""",
                unsafe_allow_html=True,
            )
        else:
            recent_df = pd.DataFrame(all_readings_rows).sort_values("recorded_at", ascending=False).head(10)
            display_recent = pd.DataFrame(
                {
                    "Patient": recent_df["patient_id"] + " — " + recent_df["display_name"],
                    "HR (bpm)": recent_df["heart_rate"].round(0).astype(int),
                    "BP (mmHg)": recent_df["systolic"].round(0).astype(int).astype(str)
                    + "/"
                    + recent_df["diastolic"].round(0).astype(int).astype(str),
                    "SpO₂ (%)": recent_df["spo2"].round(0).astype(int),
                    "Temp (°C)": recent_df["temperature"].round(1),
                    "Status": recent_df["status_label"],
                    "Recorded At": recent_df["recorded_at"],
                }
            )
            st.dataframe(display_recent, use_container_width=True, hide_index=True)

    with alert_col:
        st.markdown('<div class="sp-section-title">Recent Health Alerts</div>', unsafe_allow_html=True)
        flagged = [
            r
            for r in sorted(all_readings_rows, key=lambda x: x["recorded_at"], reverse=True)
            if r["status_key"] in ("urgent", "review")
        ]
        if not flagged:
            st.markdown(
                """<div class="sp-alert-box sp-alert-normal">
<div style="font-weight:700;color:#166534;font-size:0.88rem;">No Active Alerts</div>
<div style="color:#172B4D;font-size:0.86rem;margin-top:0.2rem;">All recorded readings currently fall within configured reference ranges.</div>
</div>""",
                unsafe_allow_html=True,
            )
        else:
            for item in flagged[:4]:
                cls = "sp-alert-urgent" if item["status_key"] == "urgent" else "sp-alert-review"
                top_msg = next((m for lvl, m in item["rules"] if lvl in ("urgent", "review")), "")
                st.markdown(
                    f"""<div class="sp-alert-box {cls}">
<div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:0.25rem;">
<span style="font-weight:700;color:#142B4A;font-size:0.88rem;">{esc(item['patient_id'])} — {esc(item['display_name'])}</span>
{status_badge_html(item['status_key'], item['status_label'])}
</div>
<div style="color:#64748B;font-size:0.76rem;margin-bottom:0.3rem;">{esc(item['recorded_at'])} • HR {item['heart_rate']:.0f} bpm • BP {item['systolic']:.0f}/{item['diastolic']:.0f} • SpO₂ {item['spo2']:.0f}%</div>
<div style="color:#172B4D;font-size:0.84rem;line-height:1.4;">{esc(top_msg)}</div>
</div>""",
                    unsafe_allow_html=True,
                )


# ===========================================================================
# PAGE 2: PATIENTS
# ===========================================================================
elif page == "Patients":
    dir_col, form_col = st.columns([1.55, 1], gap="large")

    with dir_col:
        st.markdown('<div class="sp-section-title">Patient Directory</div>', unsafe_allow_html=True)
        f1, f2 = st.columns([1.6, 1])
        with f1:
            search_query = st.text_input(
                "Search patients",
                placeholder="Search by Patient ID, display name, or notes...",
                label_visibility="collapsed",
            ).strip().lower()
        with f2:
            status_filter = st.selectbox(
                "Filter status",
                ["All Statuses", "Urgent", "Needs Review", "Normal", "No Readings"],
                label_visibility="collapsed",
            )

        filtered = []
        for s in summaries:
            p = s["patient"]
            haystack = f"{p['patient_id']} {p['display_name']} {p.get('notes', '')}".lower()
            if search_query and search_query not in haystack:
                continue
            if status_filter != "All Statuses" and s["status_label"] != status_filter:
                continue
            filtered.append(s)

        if not patients:
            st.info("No patient profiles yet. Use the form on the right to register your first patient profile.")
        elif not filtered:
            st.warning("No patient profiles match your current search or status filter.")
        else:
            table_rows = [
                {
                    "Patient ID": s["patient"]["patient_id"],
                    "Display Name": s["patient"]["display_name"],
                    "Age": s["patient"]["age"],
                    "Health Status": s["status_label"],
                    "Readings": s["count"],
                    "Last Reading Date": s["last_recorded"],
                }
                for s in filtered
            ]
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

            st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
            st.markdown('<div class="sp-section-title">Patient Details Inspector</div>', unsafe_allow_html=True)

            filtered_ids = [s["patient"]["patient_id"] for s in filtered]
            filtered_map = {s["patient"]["patient_id"]: s for s in filtered}
            default_idx = (
                filtered_ids.index(st.session_state.selected_patient_id)
                if st.session_state.selected_patient_id in filtered_ids
                else 0
            )
            inspect_pid = st.selectbox(
                "Inspect Patient Profile",
                filtered_ids,
                index=default_idx,
                format_func=lambda x: f"{x} — {filtered_map[x]['patient']['display_name']}",
            )
            st.session_state.selected_patient_id = inspect_pid
            sel = filtered_map[inspect_pid]
            p_info = sel["patient"]

            notes_text = p_info.get("notes") or "No additional clinical context notes recorded."
            st.markdown(
                f"""<div class="sp-card">
<div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.65rem;">
<div>
<div style="font-size:1.1rem;font-weight:700;color:#142B4A;">{esc(p_info['display_name'])} <span style="color:#64748B;font-weight:500;font-size:0.9rem;">({esc(p_info['patient_id'])})</span></div>
<div style="color:#64748B;font-size:0.84rem;">Age: {p_info['age']} years • Created: {esc(p_info['created_at'])} • Total Readings: {sel['count']}</div>
</div>
{status_badge_html(sel['status_key'], sel['status_label'])}
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.65rem 0.85rem;color:#334155;font-size:0.86rem;margin-bottom:0.85rem;">
<b>Context:</b> {esc(notes_text)}
</div>
""",
                unsafe_allow_html=True,
            )

            if sel["latest"] is not None:
                lt = sel["latest"]
                st.markdown(
                    f"""<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.6rem;margin-bottom:0.2rem;">
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.55rem 0.7rem;">
<div style="color:#64748B;font-size:0.74rem;font-weight:600;">Heart Rate</div>
<div style="color:#142B4A;font-size:1.05rem;font-weight:700;">{lt['heart_rate']:.0f} bpm</div>
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.55rem 0.7rem;">
<div style="color:#64748B;font-size:0.74rem;font-weight:600;">Blood Pressure</div>
<div style="color:#142B4A;font-size:1.05rem;font-weight:700;">{lt['systolic']:.0f}/{lt['diastolic']:.0f}</div>
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.55rem 0.7rem;">
<div style="color:#64748B;font-size:0.74rem;font-weight:600;">SpO₂</div>
<div style="color:#142B4A;font-size:1.05rem;font-weight:700;">{lt['spo2']:.0f}%</div>
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.55rem 0.7rem;">
<div style="color:#64748B;font-size:0.74rem;font-weight:600;">Temperature</div>
<div style="color:#142B4A;font-size:1.05rem;font-weight:700;">{lt['temperature']:.1f} °C</div>
</div>
</div>
</div>""",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div style="color:#64748B;font-size:0.86rem;">No vital-sign measurements recorded for this patient yet.</div></div>',
                    unsafe_allow_html=True,
                )

            b1, b2, b3 = st.columns(3)
            with b1:
                st.button(
                    "➕ Add Reading",
                    type="primary",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Add Reading", inspect_pid),
                )
            with b2:
                st.button(
                    "📈 View Trends",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("Health Trends", inspect_pid),
                )
            with b3:
                st.button(
                    "✨ AI Insights",
                    use_container_width=True,
                    on_click=navigate_to,
                    args=("AI Insights", inspect_pid),
                )

    with form_col:
        st.markdown('<div class="sp-section-title">Add Patient Profile</div>', unsafe_allow_html=True)
        with st.form("patient_form", clear_on_submit=True):
            st.caption("Use pseudonymous IDs and non-identifying labels for prototype privacy.")
            pid = st.text_input("Patient ID *", placeholder="e.g. SP-001")
            name = st.text_input("Display Name *", placeholder="e.g. Patient Alpha or Initials")
            age = st.number_input("Age (years) *", min_value=1, max_value=120, value=32)
            notes = st.text_area(
                "Clinical Context (optional)",
                placeholder="Relevant baseline context (avoid real names, phone numbers, or addresses).",
                height=100,
            )
            submitted = st.form_submit_button("Save Patient Profile", type="primary", use_container_width=True)
            if submitted:
                clean_pid = pid.strip()
                clean_name = name.strip()
                if not clean_pid or not clean_name:
                    st.error("Please enter both a Patient ID and Display Name.")
                elif get_patient(clean_pid) is not None:
                    st.error(f"A patient profile with ID '{clean_pid}' already exists. Please use a unique ID.")
                else:
                    try:
                        add_patient(clean_pid, clean_name, int(age), notes.strip())
                        st.session_state.selected_patient_id = clean_pid
                        st.success(f"Patient profile '{clean_pid}' saved.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not save profile: {e}")


# ===========================================================================
# PAGE 3: ADD READING
# ===========================================================================
elif page == "Add Reading":
    pid = choose_patient(patients, "add_reading")
    if pid:
        person = get_patient(pid)
        st.markdown(
            f"""<div class="sp-card" style="padding:0.85rem 1.15rem;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
<div>
<span style="font-weight:700;color:#142B4A;">Recording Vitals For:</span>
<span style="color:#0D9488;font-weight:700;"> {esc(person['display_name'])}</span>
<span style="color:#64748B;"> ({esc(person['patient_id'])} • Age {person['age']})</span>
</div>
<span style="color:#64748B;font-size:0.84rem;">Ensure resting state & calibrated measurement device when possible.</span>
</div>""",
            unsafe_allow_html=True,
        )

        with st.form("reading_form"):
            st.markdown('<div class="sp-divider-label">1. Cardiovascular & Blood Pressure</div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            with c1:
                hr = st.number_input(
                    "Heart Rate (bpm)",
                    min_value=0,
                    max_value=300,
                    value=72,
                    help="Typical adult resting range: 60–100 bpm",
                )
                st.caption("Typical resting: 60–100 bpm")
            with c2:
                systolic = st.number_input(
                    "Systolic BP (mmHg)",
                    min_value=0,
                    max_value=300,
                    value=120,
                    help="Upper blood pressure reading",
                )
                st.caption("Typical resting: 90–120 mmHg")
            with c3:
                diastolic = st.number_input(
                    "Diastolic BP (mmHg)",
                    min_value=0,
                    max_value=200,
                    value=80,
                    help="Lower blood pressure reading",
                )
                st.caption("Typical resting: 60–80 mmHg")

            st.markdown('<div class="sp-divider-label">2. Oxygenation & Body Temperature</div>', unsafe_allow_html=True)
            o1, o2 = st.columns(2)
            with o1:
                spo2 = st.number_input(
                    "Oxygen Saturation SpO₂ (%)",
                    min_value=0,
                    max_value=100,
                    value=98,
                    help="Pulse oximetry reading",
                )
                st.caption("Typical sea-level range: 95–100%")
            with o2:
                temp = st.number_input(
                    "Body Temperature (°C)",
                    min_value=25.0,
                    max_value=45.0,
                    value=36.8,
                    step=0.1,
                    help="Oral or tympanic temperature in Celsius",
                )
                st.caption("Typical oral temperature: 36.1–37.2 °C")

            st.markdown('<div class="sp-divider-label">3. Measurement Date & Clinical Context</div>', unsafe_allow_html=True)
            m1, m2 = st.columns([1, 2])
            with m1:
                measured_at = st.date_input("Measurement Date", value=date.today(), max_value=date.today())
            with m2:
                symptoms = st.text_input(
                    "Symptoms / Measurement Context (optional)",
                    placeholder="e.g. resting 5 mins, mild fever, dizziness, post-walk",
                )

            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button("Save Vital Reading", type="primary", use_container_width=True)

            if submitted:
                if hr == 0 or systolic == 0 or diastolic == 0 or spo2 == 0:
                    st.error("Please enter non-zero values for heart rate, systolic BP, diastolic BP, and SpO₂.")
                elif systolic <= diastolic:
                    st.error("Systolic blood pressure must be greater than diastolic blood pressure.")
                else:
                    vals = {
                        "heart_rate": float(hr),
                        "systolic": float(systolic),
                        "diastolic": float(diastolic),
                        "spo2": float(spo2),
                        "temperature": float(temp),
                    }
                    add_reading(pid, vals, symptoms.strip(), measured_at.isoformat())
                    st.success(f"Vital reading saved for {person['display_name']} ({pid}) on {measured_at.isoformat()}.")
                    st.markdown(
                        f"""<div class="sp-card" style="margin-top:0.6rem;">
<div class="sp-section-title">Saved Measurements & Immediate Screening</div>
<div style="color:#172B4D;font-size:0.92rem;margin-bottom:0.75rem;">{esc(format_observations(vals))}</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                    rules = assess_reading(vals, person["age"])
                    render_rule_alerts(rules)


# ===========================================================================
# PAGE 4: HEALTH TRENDS
# ===========================================================================
elif page == "Health Trends":
    pid = choose_patient(patients, "trends")
    if pid:
        person = get_patient(pid)
        df = get_readings(pid)
        if df.empty:
            st.info(f"No readings recorded yet for **{person['display_name']}** ({pid}). Add a reading to view trends.")
        else:
            df = df.copy()
            df["recorded_at_dt"] = pd.to_datetime(df["recorded_at"], errors="coerce")
            df = df.dropna(subset=["recorded_at_dt"]).sort_values("recorded_at_dt")

            f1, f2 = st.columns([1.2, 1])
            with f1:
                date_preset = st.selectbox(
                    "Date Range Filter",
                    ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom Range"],
                )
            with f2:
                view_mode = st.selectbox(
                    "Chart Layout",
                    ["All Vital Charts (Grid)", "Focus Single Vital"],
                )

            max_dt = df["recorded_at_dt"].max().date()
            min_dt = df["recorded_at_dt"].min().date()

            if date_preset == "Last 7 Days":
                filtered_df = df[df["recorded_at_dt"].dt.date >= (date.today() - timedelta(days=7))]
            elif date_preset == "Last 30 Days":
                filtered_df = df[df["recorded_at_dt"].dt.date >= (date.today() - timedelta(days=30))]
            elif date_preset == "Last 90 Days":
                filtered_df = df[df["recorded_at_dt"].dt.date >= (date.today() - timedelta(days=90))]
            elif date_preset == "Custom Range":
                d1, d2 = st.columns(2)
                with d1:
                    start_d = st.date_input("From Date", value=min_dt, min_value=min_dt, max_value=max_dt)
                with d2:
                    end_d = st.date_input("To Date", value=max_dt, min_value=min_dt, max_value=max_dt)
                filtered_df = df[(df["recorded_at_dt"].dt.date >= start_d) & (df["recorded_at_dt"].dt.date <= end_d)]
            else:
                filtered_df = df

            if filtered_df.empty:
                st.warning("No readings fall within the selected date range. Adjust the filter to view data.")
            else:
                if len(filtered_df) < 2:
                    st.info("Only one reading exists in the selected range. Record multiple readings over time to observe longitudinal trends.")

                # Summary Strip
                s1, s2, s3, s4 = st.columns(4)
                with s1:
                    render_kpi_card("Readings in Range", len(filtered_df), date_preset, "📊")
                with s2:
                    render_kpi_card(
                        "Avg Heart Rate",
                        f"{filtered_df['heart_rate'].mean():.0f} bpm",
                        f"Range: {filtered_df['heart_rate'].min():.0f}–{filtered_df['heart_rate'].max():.0f} bpm",
                        "❤️",
                        "#FEE2E2",
                        "#DC2626",
                    )
                with s3:
                    render_kpi_card(
                        "Avg Blood Pressure",
                        f"{filtered_df['systolic'].mean():.0f}/{filtered_df['diastolic'].mean():.0f}",
                        "Mean Systolic / Diastolic (mmHg)",
                        "🩺",
                        "#E0F2FE",
                        "#0369A1",
                    )
                with s4:
                    render_kpi_card(
                        "Avg SpO₂ / Temp",
                        f"{filtered_df['spo2'].mean():.1f}% / {filtered_df['temperature'].mean():.1f}°C",
                        "Mean oxygenation & temperature",
                        "🌡️",
                        "#FEF3C7",
                        "#D97706",
                    )

                st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

                def style_fig(fig, title, y_title):
                    fig.update_layout(
                        title=dict(text=title, font=dict(color="#142B4A", size=15)),
                        template="plotly_white",
                        paper_bgcolor="#FFFFFF",
                        plot_bgcolor="#FFFFFF",
                        hovermode="x unified",
                        margin=dict(l=16, r=16, t=48, b=16),
                        font=dict(color="#172B4D", family="Inter, sans-serif"),
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                        xaxis=dict(title="Recorded Time", gridcolor="#F1F5F9", linecolor="#CBD5E1"),
                        yaxis=dict(title=y_title, gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                    )
                    return fig

                def fig_hr():
                    f = px.line(filtered_df, x="recorded_at_dt", y="heart_rate", markers=True)
                    f.update_traces(line=dict(color="#0D9488", width=2.6), marker=dict(size=7), name="Heart Rate")
                    return style_fig(f, "Heart Rate Over Time", "Heart Rate (bpm)")

                def fig_bp():
                    f = go.Figure()
                    f.add_trace(
                        go.Scatter(
                            x=filtered_df["recorded_at_dt"],
                            y=filtered_df["systolic"],
                            mode="lines+markers",
                            name="Systolic (mmHg)",
                            line=dict(color="#142B4A", width=2.6),
                            marker=dict(size=7),
                        )
                    )
                    f.add_trace(
                        go.Scatter(
                            x=filtered_df["recorded_at_dt"],
                            y=filtered_df["diastolic"],
                            mode="lines+markers",
                            name="Diastolic (mmHg)",
                            line=dict(color="#0D9488", width=2.4, dash="dot"),
                            marker=dict(size=7),
                        )
                    )
                    return style_fig(f, "Blood Pressure Over Time", "Pressure (mmHg)")

                def fig_spo2():
                    f = px.line(filtered_df, x="recorded_at_dt", y="spo2", markers=True)
                    f.update_traces(line=dict(color="#2563EB", width=2.6), marker=dict(size=7), name="SpO₂")
                    return style_fig(f, "Oxygen Saturation (SpO₂) Over Time", "SpO₂ (%)")

                def fig_temp():
                    f = px.line(filtered_df, x="recorded_at_dt", y="temperature", markers=True)
                    f.update_traces(line=dict(color="#D97706", width=2.6), marker=dict(size=7), name="Temperature")
                    return style_fig(f, "Body Temperature Over Time", "Temperature (°C)")

                if view_mode == "All Vital Charts (Grid)":
                    r1c1, r1c2 = st.columns(2, gap="medium")
                    with r1c1:
                        st.plotly_chart(fig_hr(), use_container_width=True)
                    with r1c2:
                        st.plotly_chart(fig_bp(), use_container_width=True)
                    r2c1, r2c2 = st.columns(2, gap="medium")
                    with r2c1:
                        st.plotly_chart(fig_spo2(), use_container_width=True)
                    with r2c2:
                        st.plotly_chart(fig_temp(), use_container_width=True)
                else:
                    vital_choice = st.selectbox(
                        "Select Measurement",
                        ["heart_rate", "blood_pressure", "spo2", "temperature"],
                        format_func=lambda x: {
                            "heart_rate": "Heart Rate (bpm)",
                            "blood_pressure": "Blood Pressure — Systolic & Diastolic (mmHg)",
                            "spo2": "Oxygen Saturation SpO₂ (%)",
                            "temperature": "Body Temperature (°C)",
                        }[x],
                    )
                    chart_map = {
                        "heart_rate": fig_hr,
                        "blood_pressure": fig_bp,
                        "spo2": fig_spo2,
                        "temperature": fig_temp,
                    }
                    st.plotly_chart(chart_map[vital_choice](), use_container_width=True)

                st.markdown('<div class="sp-section-title">Historical Measurements</div>', unsafe_allow_html=True)
                hist_desc = filtered_df.sort_values("recorded_at_dt", ascending=False)
                hist_display = pd.DataFrame(
                    {
                        "Recorded At": hist_desc["recorded_at"],
                        "Heart Rate (bpm)": hist_desc["heart_rate"].round(0).astype(int),
                        "Systolic (mmHg)": hist_desc["systolic"].round(0).astype(int),
                        "Diastolic (mmHg)": hist_desc["diastolic"].round(0).astype(int),
                        "SpO₂ (%)": hist_desc["spo2"].round(0).astype(int),
                        "Temp (°C)": hist_desc["temperature"].round(1),
                        "Symptoms / Context": hist_desc["symptoms"].fillna(""),
                    }
                )
                st.dataframe(hist_display, use_container_width=True, hide_index=True)


# ===========================================================================
# PAGE 5: AI INSIGHTS
# ===========================================================================
elif page == "AI Insights":
    pid = choose_patient(patients, "ai_insights")
    if pid:
        person = get_patient(pid)
        df = get_readings(pid)
        if df.empty:
            st.info(f"Add at least one vital reading for **{person['display_name']}** ({pid}) before requesting insights.")
        else:
            latest = df.iloc[0].to_dict()
            vals = {k: float(latest[k]) for k in ["heart_rate", "systolic", "diastolic", "spo2", "temperature"]}
            rules = assess_reading(vals, person["age"])
            status_key, status_label = get_status_from_rules(rules)

            # Patient Snapshot Card
            st.markdown(
                f"""<div class="sp-card">
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;margin-bottom:0.7rem;">
<div>
<div style="font-size:1.08rem;font-weight:700;color:#142B4A;">{esc(person['display_name'])} <span style="color:#64748B;font-weight:500;">({esc(person['patient_id'])} • Age {person['age']})</span></div>
<div style="color:#64748B;font-size:0.82rem;">Latest Reading: {esc(latest['recorded_at'])} • {len(df)} total reading(s) in history</div>
</div>
<div style="display:flex;gap:0.5rem;align-items:center;">
{status_badge_html(status_key, status_label)}
<span class="sp-badge {'sp-badge-ai' if ai_ready else 'sp-badge-none'}">{'Google ADK + Gemini Ready' if ai_ready else 'Local Rule-Based Fallback Mode'}</span>
</div>
</div>
<div style="color:#172B4D;font-size:0.9rem;"><b>Latest Vitals:</b> {esc(format_observations(vals))}</div>
</div>""",
                unsafe_allow_html=True,
            )

            # Clinical Distinction Notice
            st.markdown(
                """<div class="sp-card" style="background:#F8FAFC;border-left:4px solid #0D9488;">
<div style="font-weight:700;color:#142B4A;font-size:0.9rem;margin-bottom:0.25rem;">Clinical Interpretation Notice</div>
<div style="color:#475569;font-size:0.85rem;line-height:1.5;">
<b>1. Rule-Based Screening</b> reflects deterministic adult demo thresholds in <code>clinical_rules.py</code>.<br>
<b>2. AI-Assisted Insights</b> (when Google ADK & Gemini credentials are configured) provide cautious, non-diagnostic educational summaries.<br>
<b>3. Neither replaces a qualified clinician</b> or constitutes a medical diagnosis. Always review urgent prompts promptly.
</div>
</div>""",
                unsafe_allow_html=True,
            )

            st.markdown('<div class="sp-section-title">Rule-Based Safety Screen</div>', unsafe_allow_html=True)
            render_rule_alerts(rules)

            st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
            cache_key = f"{pid}_{len(df)}_{latest['recorded_at']}"

            if st.button("✨ Generate Patient, Trend & Alert Insights", type="primary"):
                with st.spinner("Running Patient Analysis, Trend Analysis, and Alert Review..."):
                    analysis = run_patient_analysis(person, latest, rules)
                    trends = run_trend_analysis(person, df)
                    alerts = run_alert_review(person, latest, rules)
                st.session_state.ai_cache[cache_key] = {
                    "analysis": analysis,
                    "trends": trends,
                    "alerts": alerts,
                    "ran_with_adk": ai_ready,
                    "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }

            cached = st.session_state.ai_cache.get(cache_key)
            if cached:
                def source_badge_for_text(text):
                    is_fallback = (
                        not cached["ran_with_adk"]
                        or "AI service is not configured" in text
                        or "AI agent unavailable" in text
                        or "local trend guidance" in text
                        or "At least two readings are needed" in text
                    )
                    if is_fallback:
                        return status_badge_html("none", "Local Rule-Based Output (AI Not Run)")
                    return '<span class="sp-badge sp-badge-ai">Generated via Google ADK (Gemini)</span>'

                t1, t2, t3 = st.tabs(["Patient Health Summary", "Trend Analysis", "Risk & Alert Explanations"])
                with t1:
                    st.markdown(
                        f'<div style="margin-bottom:0.5rem;">{source_badge_for_text(cached["analysis"])} <span style="color:#64748B;font-size:0.78rem;margin-left:0.4rem;">Generated at {esc(cached["generated_at"])}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(cached["analysis"])
                with t2:
                    st.markdown(
                        f'<div style="margin-bottom:0.5rem;">{source_badge_for_text(cached["trends"])} <span style="color:#64748B;font-size:0.78rem;margin-left:0.4rem;">Generated at {esc(cached["generated_at"])}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(cached["trends"])
                with t3:
                    st.markdown(
                        f'<div style="margin-bottom:0.5rem;">{source_badge_for_text(cached["alerts"])} <span style="color:#64748B;font-size:0.78rem;margin-left:0.4rem;">Generated at {esc(cached["generated_at"])}</span></div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(cached["alerts"])
            else:
                st.caption("Click **Generate Patient, Trend & Alert Insights** above to run the review agents for this patient.")


# ===========================================================================
# PAGE 6: REPORTS
# ===========================================================================
elif page == "Reports":
    pid = choose_patient(patients, "reports")
    if pid:
        person = get_patient(pid)
        df = get_readings(pid)
        if df.empty:
            st.info(f"No readings available to generate a report for **{person['display_name']}** ({pid}).")
        else:
            latest = df.iloc[0].to_dict()
            latest_vals = {k: float(latest[k]) for k in ["heart_rate", "systolic", "diastolic", "spo2", "temperature"]}
            latest_rules = assess_reading(latest_vals, person["age"])
            status_key, status_label = get_status_from_rules(latest_rules)

            # Enrich history rows with screening status
            statuses = []
            for _, row in df.iterrows():
                r_vals = {k: float(row[k]) for k in ["heart_rate", "systolic", "diastolic", "spo2", "temperature"]}
                _, r_label = get_status_from_rules(assess_reading(r_vals, person["age"]))
                statuses.append(r_label)

            # Executive Report Header Card
            st.markdown(
                f"""<div class="sp-card">
<div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.75rem;margin-bottom:0.8rem;">
<div>
<div style="color:#0D9488;font-size:0.76rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;">Patient Clinical Summary Report</div>
<div style="font-size:1.25rem;font-weight:700;color:#142B4A;margin-top:0.15rem;">{esc(person['display_name'])} ({esc(person['patient_id'])})</div>
<div style="color:#64748B;font-size:0.85rem;">Age: {person['age']} years • Date Range: {esc(df['recorded_at'].iloc[-1])} to {esc(df['recorded_at'].iloc[0])}</div>
</div>
<div style="text-align:right;">
{status_badge_html(status_key, f"Latest Status: {status_label}")}
<div style="color:#64748B;font-size:0.78rem;margin-top:0.35rem;">Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
</div>
</div>
<div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:10px;padding:0.65rem 0.85rem;color:#334155;font-size:0.86rem;">
<b>Profile Context:</b> {esc(person.get('notes') or 'None recorded')}
</div>
</div>""",
                unsafe_allow_html=True,
            )

            # Vital Statistics Summary
            st.markdown('<div class="sp-section-title">Vital Signs Statistical Summary</div>', unsafe_allow_html=True)
            stats_df = pd.DataFrame(
                [
                    {
                        "Vital Sign": "Heart Rate (bpm)",
                        "Latest": f"{latest_vals['heart_rate']:.0f}",
                        "Average": f"{df['heart_rate'].mean():.1f}",
                        "Minimum": f"{df['heart_rate'].min():.0f}",
                        "Maximum": f"{df['heart_rate'].max():.0f}",
                    },
                    {
                        "Vital Sign": "Systolic BP (mmHg)",
                        "Latest": f"{latest_vals['systolic']:.0f}",
                        "Average": f"{df['systolic'].mean():.1f}",
                        "Minimum": f"{df['systolic'].min():.0f}",
                        "Maximum": f"{df['systolic'].max():.0f}",
                    },
                    {
                        "Vital Sign": "Diastolic BP (mmHg)",
                        "Latest": f"{latest_vals['diastolic']:.0f}",
                        "Average": f"{df['diastolic'].mean():.1f}",
                        "Minimum": f"{df['diastolic'].min():.0f}",
                        "Maximum": f"{df['diastolic'].max():.0f}",
                    },
                    {
                        "Vital Sign": "Oxygen Saturation SpO₂ (%)",
                        "Latest": f"{latest_vals['spo2']:.0f}",
                        "Average": f"{df['spo2'].mean():.1f}",
                        "Minimum": f"{df['spo2'].min():.0f}",
                        "Maximum": f"{df['spo2'].max():.0f}",
                    },
                    {
                        "Vital Sign": "Temperature (°C)",
                        "Latest": f"{latest_vals['temperature']:.1f}",
                        "Average": f"{df['temperature'].mean():.1f}",
                        "Minimum": f"{df['temperature'].min():.1f}",
                        "Maximum": f"{df['temperature'].max():.1f}",
                    },
                ]
            )
            st.dataframe(stats_df, use_container_width=True, hide_index=True)

            st.markdown('<div class="sp-section-title">Recorded Reading History</div>', unsafe_allow_html=True)
            report_table = pd.DataFrame(
                {
                    "Recorded At": df["recorded_at"],
                    "Heart Rate (bpm)": df["heart_rate"].round(0).astype(int),
                    "Systolic (mmHg)": df["systolic"].round(0).astype(int),
                    "Diastolic (mmHg)": df["diastolic"].round(0).astype(int),
                    "SpO₂ (%)": df["spo2"].round(0).astype(int),
                    "Temperature (°C)": df["temperature"].round(1),
                    "Screening Status": statuses,
                    "Symptoms / Context": df["symptoms"].fillna(""),
                }
            )
            st.dataframe(report_table, use_container_width=True, hide_index=True)

            # Export Controls
            st.markdown('<div class="sp-section-title">Export Controls</div>', unsafe_allow_html=True)
            ex1, ex2 = st.columns(2)
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            summary_lines = [
                f"SmartPatient Clinical Summary Report",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"Patient: {person['display_name']} ({person['patient_id']}) | Age: {person['age']}",
                f"Context Notes: {person.get('notes') or 'None'}",
                f"Total Readings: {len(df)}",
                f"Latest Measurement ({latest['recorded_at']}): {format_observations(latest_vals)}",
                f"Latest Rule Screen ({status_label}):",
                *[f"  - [{lvl.upper()}] {msg}" for lvl, msg in latest_rules],
                "",
                "Disclaimer: Educational prototype only. Not a clinical diagnosis or medical device.",
            ]
            txt_bytes = "\n".join(summary_lines).encode("utf-8")

            with ex1:
                st.download_button(
                    "⬇️ Download Readings as CSV",
                    csv_bytes,
                    file_name=f"smartpatient_{pid}_readings.csv",
                    mime="text/csv",
                    type="primary",
                    use_container_width=True,
                )
            with ex2:
                st.download_button(
                    "📄 Download Summary Report (.txt)",
                    txt_bytes,
                    file_name=f"smartpatient_{pid}_summary.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
            st.caption("Exports contain manually entered prototype data. Store and share exported files securely.")


# ---------------------------------------------------------------------------
# Footer Disclaimer
# ---------------------------------------------------------------------------
st.markdown(
    """<div class="sp-footer">
<b>SmartPatient Educational Prototype</b> • Not a medical device. This dashboard does not diagnose, treat, monitor continuously, or replace qualified clinical judgement. In a medical emergency, contact local emergency services immediately.
</div>""",
    unsafe_allow_html=True,
)
