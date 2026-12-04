# SmartPatient — AI-assisted vital signs journal

A Streamlit educational prototype for manually recording vital signs, viewing trends, and generating cautious AI-assisted summaries with Google ADK and Gemini.

## Important safety and privacy notice

- This is **not** a medical device and does not provide diagnosis, treatment, or continuous monitoring.
- The built-in screening prompts are simplified adult demo rules, not a substitute for locally approved clinical protocols.
- Pediatric readings require age-specific interpretation; the default rules explicitly avoid adult prompts for users under 18.
- Do not enter real patient identifiers or sensitive health information into this demo.
- SQLite storage on Streamlit Community Cloud is not durable across all redeployments/restarts and is not a compliant clinical database. Use de-identified demo data only until a properly secured, persistent backend and privacy review are implemented.

## Run locally

1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (optional but recommended).
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Configure Gemini:
   - Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
   - Put your Gemini API key in `GOOGLE_API_KEY`.
   - Never commit `secrets.toml` or paste API keys into source code.

6. Start:

   ```bash
   streamlit run app.py
   ```

The app still has a rule-based fallback if no API key is configured. The three AI review functions use separate Google ADK agents when credentials and dependencies are available.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository and upload this folder's contents.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Choose **Create app**, select your repository, branch, and `app.py`.
4. Deploy.
5. In the deployed app's settings, open **Secrets** and add:

   ```toml
   GOOGLE_API_KEY = "your-key"
   ```

6. Save and reboot the app.

Do not upload `.streamlit/secrets.toml` to GitHub. The example file is safe to commit because it contains only a placeholder.

## Google Cloud credits

Antigravity's development/model usage and Gemini API usage by this deployed app are separate. Link the DevFest credit billing account to the Google Cloud project, confirm the credit terms cover the intended Gemini/API usage, and monitor billing before running requests. If using Vertex AI instead of an API key, the code needs a separate Vertex AI authentication/configuration path; this starter currently uses a Gemini API key.

## Current features

- Patient profile directory (use pseudonymous IDs and labels)
- Manual entry of heart rate, blood pressure, SpO₂ and temperature
- SQLite reading history
- Trend charts
- Rule-based screening prompts
- Three separate ADK-powered review tasks: patient analysis, trend analysis and alert review
- CSV export

## Known prototype limitations

- Local SQLite is not a production multi-user database.
- No authentication or role-based access control yet.
- No clinical validation or regulatory review.
- The ADK integration requires a compatible Google ADK release and valid Gemini API key. If it is unavailable, rule-based summaries remain available.
