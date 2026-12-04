def assess_reading(v, age):
    """Conservative screening prompts for adult demo data; not diagnostic thresholds."""
    if age < 18:
        return [("review", "This prototype's default reference prompts are intended for adults. Pediatric readings require age-specific clinical interpretation.")]
    out = []
    if v["spo2"] <= 92:
        out.append(("urgent", "SpO₂ is 92% or lower. Recheck promptly; seek urgent medical assessment, especially if symptoms are present. Severe breathing difficulty is an emergency."))
    elif v["spo2"] < 95:
        out.append(("review", "SpO₂ is below 95%. Consider measurement quality, baseline, altitude and symptoms; seek clinical advice if persistent or symptomatic."))
    if v["systolic"] >= 180 or v["diastolic"] >= 120:
        out.append(("urgent", "Blood pressure is in a very high range. Repeat after a short rest and seek urgent medical advice; chest pain, breathlessness, weakness, confusion or vision changes require emergency care."))
    elif v["systolic"] >= 140 or v["diastolic"] >= 90:
        out.append(("review", "Blood pressure is elevated on this reading. A single measurement does not diagnose hypertension; repeat correctly and discuss persistent readings with a clinician."))
    if v["temperature"] >= 38:
        out.append(("review", "Temperature is elevated (38°C or above). Interpret with symptoms, age and clinical context."))
    if v["heart_rate"] > 120 or v["heart_rate"] < 50:
        out.append(("review", "Heart rate is outside a common adult resting range. Activity, medicines, fitness and symptoms matter; repeat at rest and seek clinical advice if persistent or symptomatic."))
    if not out:
        out.append(("info", "No configured screening prompts were triggered by these values. This does not establish that the patient is healthy."))
    return out

def format_observations(v):
    return ", ".join([f"heart rate {v['heart_rate']} bpm", f"BP {v['systolic']}/{v['diastolic']} mmHg",
                      f"SpO2 {v['spo2']}%", f"temperature {v['temperature']}°C"])
