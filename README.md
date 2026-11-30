# Longevity platform – Milestone 4 MVP

YBS437 · Project 6 · Team 8. One end-to-end user scenario, with the AI component inside the app:

1. **Log today** – the user enters sleep, steps, resting heart rate, stress, exercise and nutrition.
2. **Today's check** – `detector.py` (the AI component, Week 7 anomaly detection) compares today with the user's own last 8 weeks and explains any alert.
3. **Your answer** – the user marks the alert *Useful* or *False alarm*; the answer is saved to `feedback.csv`.
4. **Weekly report** – this week vs the user's usual, last week's targets met, next week's targets from `goals.py` (rule-based).

All data is synthetic (held-out test users from the team's Colab notebook). The check is a prompt to review, not a diagnosis.

| File | What it is |
| --- | --- |
| `app.py` | Streamlit interface (the four steps above) |
| `detector.py` | AI component; identical to the file evaluated in the notebook |
| `goals.py` | Weekly targets and report numbers (rules, not AI) |
| `users.csv`, `daily_metrics.csv`, `demo_users.json` | Synthetic held-out test users exported by the notebook |

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```

## Publish online (Streamlit Community Cloud, free)
1. Create a **public** GitHub repository (e.g. `longevity-mvp`) and upload every file in this folder to its top level.
2. Go to https://share.streamlit.io, sign in with GitHub, click **Create app → Deploy a public app from GitHub**.
3. Repository: `your-name/longevity-mvp` · Branch: `main` · Main file path: `app.py` · click **Deploy**.
4. After about two minutes the app is live at an address like `https://longevity-mvp.streamlit.app`. Put that link in the report.

Note: on Streamlit Cloud, `feedback.csv` lives only until the app restarts; the deployed app shows the running count of saved answers.
