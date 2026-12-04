import os
import streamlit as st
import pandas as pd
from clinical_rules import format_observations

def adk_status():
    try:
        from google.adk.agents import Agent
        return bool(st.secrets.get("GOOGLE_API_KEY", os.getenv("GOOGLE_API_KEY")))
    except Exception:
        return False

def _fallback(title, person, latest, rules, df=None):
    vals = {k: latest.get(k) for k in ["heart_rate","systolic","diastolic","spo2","temperature"]}
    lines = [f"### {title}", f"Patient: {person['display_name']} ({person['patient_id']})",
             f"Latest entered measurements: {format_observations(vals)}",
             "", "**Rule-based observations:**"]
    lines += [f"- {msg}" for _, msg in rules]
    if df is not None and len(df) > 1:
        lines += ["", f"There are {len(df)} recorded readings available for trend review. Compare repeated measurements rather than interpreting a single value."]
    lines += ["", "_AI service is not configured; this is a local rule-based summary._"]
    return "\n".join(lines)

def _run_adk(instruction, prompt):
    api_key = st.secrets.get("GOOGLE_API_KEY", os.getenv("GOOGLE_API_KEY", ""))
    if not api_key:
        return None
    try:
        from google.adk.agents import Agent
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai import types
        import asyncio, uuid
        agent = Agent(name="smartpatient_specialist", model="gemini-2.5-flash",
                      description="Provides cautious, non-diagnostic summaries of manually entered vital signs.",
                      instruction=instruction)
        session_service = InMemorySessionService()
        app_name = "smartpatient"
        user_id = "demo_user"
        session_id = str(uuid.uuid4())
        runner = Runner(agent=agent, app_name=app_name, session_service=session_service)
        async def invoke():
            await session_service.create_session(app_name=app_name, user_id=user_id, session_id=session_id)
            content = types.Content(role="user", parts=[types.Part(text=prompt)])
            chunks = []
            async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
                if event.is_final_response() and event.content:
                    for part in event.content.parts or []:
                        if part.text:
                            chunks.append(part.text)
            return "\n".join(chunks).strip()
        return asyncio.run(invoke()) or None
    except Exception as e:
        return f"AI agent unavailable ({type(e).__name__}). Showing rule-based information instead."

BASE = """You are a cautious clinical information assistant for an educational prototype. Do not diagnose, prescribe, or claim certainty. Interpret only the supplied manually entered data. Mention measurement limitations, age/context, and symptoms. Distinguish a single reading from a trend. If a configured rule flags urgent review, do not downplay it. Use plain language and recommend appropriate clinician review. Do not invent missing data."""

def run_patient_analysis(person, latest, rules):
    prompt = f"Summarize this patient's latest manually entered readings. Patient age: {person['age']}. Values: {latest}. Rule screen: {rules}. Explain what is notable and what information is missing."
    result = _run_adk(BASE + " Focus on a concise patient-friendly summary.", prompt)
    return result or _fallback("Patient analysis", person, latest, rules)

def run_trend_analysis(person, df):
    if len(df) < 2:
        return "At least two readings are needed for a meaningful comparison. A single reading cannot establish a trend."
    safe = df.head(20).to_dict(orient="records")
    prompt = f"Review these manually entered readings in chronological context (newest first). Patient age: {person['age']}. Data: {safe}. Describe changes without diagnosing."
    result = _run_adk(BASE + " Focus on changes across time and avoid overstating trends.", prompt)
    if result:
        return result
    return f"### Trend review\nThere are {len(df)} recorded readings. AI is not configured. Use the Health Trends charts to compare repeated measurements; do not infer a condition from one value."

def run_alert_review(person, latest, rules):
    prompt = f"Review the rule-based screening results. Patient age: {person['age']}. Latest values: {latest}. Rules: {rules}. Explain the urgency and safe next steps without diagnosing."
    result = _run_adk(BASE + " Focus on safety, escalation and clear next steps.", prompt)
    return result or _fallback("Alert review", person, latest, rules)
