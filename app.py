"""Longevity platform — Milestone 4 MVP: one end-to-end user scenario.

1. Log today       the user enters today's sleep, steps, heart rate, stress, exercise and nutrition
2. Today's check   the AI component (detector.py) compares today with the user's own last 8 weeks
3. Your answer     the user marks the alert "Useful" or "False alarm" (saved to feedback.csv)
4. Weekly report   this week vs the user's usual, last week's targets, next week's targets (goals.py)

Run:  streamlit run app.py
Data: synthetic held-out test users (users.csv, daily_metrics.csv) exported by the notebook.
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

import detector as D
import goals as G

HERE = Path(__file__).parent
FEEDBACK = HERE / "feedback.csv"
FIELDS = [  # column, label, unit, min, max, step
    ("sleep_hours", "Sleep last night", "h", 3.0, 11.0, 0.1),
    ("steps", "Steps", "steps", 500, 30000, 100),
    ("resting_hr", "Resting heart rate", "bpm", 40.0, 110.0, 0.5),
    ("stress", "Stress (self-rated)", "/100", 0, 100, 1),
    ("exercise_min", "Exercise", "min", 0, 300, 5),
    ("nutrition_score", "Nutrition score", "/100", 0, 100, 1),
]

st.set_page_config(page_title="Longevity – MVP", page_icon="🌱", layout="wide")


@st.cache_data
def load_data():
    users = pd.read_csv(HERE / "users.csv")
    daily = pd.read_csv(HERE / "daily_metrics.csv", parse_dates=["date"])
    demo = json.loads((HERE / "demo_users.json").read_text())
    return users, daily, demo


def save_feedback(user_id, day, score, answer):
    row = pd.DataFrame([{"user_id": user_id, "date": day.date().isoformat(), "score": round(float(score), 3),
                         "answer": answer, "saved_at": datetime.now().isoformat(timespec="seconds")}])
    row.to_csv(FEEDBACK, mode="a", header=not FEEDBACK.exists(), index=False)


users, daily, demo = load_data()
if "logged" not in st.session_state:
    st.session_state.logged = {}      # (user_id, day) -> values the user typed
if "answers" not in st.session_state:
    st.session_state.answers = {}     # (user_id, day) -> "useful" / "false_alarm"

# ---------------- demo setup ----------------
st.sidebar.header("Demo setup")
ids = demo["test_users"]
user_id = st.sidebar.selectbox("User (held-out test users)", ids, index=ids.index(demo["demo_user"]))
hist_all = daily[daily.user_id == user_id].sort_values("date").reset_index(drop=True)
days = hist_all.date.dt.date.tolist()
default_day = pd.Timestamp(demo["demo_day"]).date() if user_id == demo["demo_user"] else days[-1]
today = pd.Timestamp(st.sidebar.select_slider("Today is", options=days[60:], value=default_day))
st.sidebar.caption("The days before 'today' come from one simulated year of synthetic data. "
                   "You log today's values yourself in step 1.")
age = int(users.loc[users.user_id == user_id, "age"].iloc[0])
key = (user_id, today.date())

st.title("🌱 Your healthy-aging check-in")
st.caption(f"User {user_id} · age {age} · {today:%A %d %B %Y} · synthetic data · not a diagnosis")

# ---------------- 1. log today ----------------
st.subheader("1 · Log today")
recorded = hist_all[hist_all.date == today].iloc[0]
with st.form("log_today"):
    cols = st.columns(3)
    values = {}
    for i, (col, label, unit, lo, hi, step) in enumerate(FIELDS):
        start = recorded[col]
        if pd.isna(start):
            start = hist_all[hist_all.date < today][col].tail(28).median()
        start = min(max(start, lo), hi)
        if isinstance(step, int):
            values[col] = cols[i % 3].number_input(f"{label} ({unit})", int(lo), int(hi), int(round(start)), int(step))
        else:
            values[col] = cols[i % 3].number_input(f"{label} ({unit})", float(lo), float(hi), round(float(start), 1), float(step))
    missing = [lbl for col, lbl, *_ in FIELDS if pd.isna(recorded[col])]
    st.caption("Pre-filled with this simulated user's recorded values for today; change any of them to see the check react."
               + (f" No reading was recorded today for: {', '.join(missing).lower()} — pre-filled with your usual value."
                  if missing else ""))
    if st.form_submit_button("Save today and run the check", type="primary"):
        st.session_state.logged[key] = values
        st.session_state.answers.pop(key, None)

if key not in st.session_state.logged:
    st.info("Save today's values to run the check.")
    st.stop()

# history up to yesterday + what the user typed for today -> the AI component
hist = hist_all[hist_all.date < today].copy()
hist = pd.concat([hist, pd.DataFrame([{"user_id": user_id, "date": today, **st.session_state.logged[key]}])],
                 ignore_index=True)
scored = D.score_user(hist)
row = scored.iloc[-1]

# ---------------- 2. today's check ----------------
st.subheader("2 · Today's check")
if row["alert"]:
    with st.container(border=True):
        st.markdown("### ⚠️ Review suggested")
        for r in D.explain(row, scored) or ["Several of your signals moved away from your usual range at once."]:
            st.markdown(f"- {r}")
        st.caption(f"Change score {row['score']:.2f} (alert above {D.THRESHOLD}). The check compares you with your own "
                   "last 8 weeks, not with other people. It is not a diagnosis; talk to a healthcare professional "
                   "if you are worried.")
else:
    st.success(f"No unusual change for you today (change score {row['score']:.2f}; alert above {D.THRESHOLD}).")

# ---------------- 3. your answer ----------------
st.subheader("3 · Your answer")
if row["alert"]:
    answer = st.session_state.answers.get(key)
    if answer is None:
        b1, b2, _ = st.columns([1, 1, 4])
        if b1.button("👍 Useful"):
            save_feedback(user_id, today, row["score"], "useful")
            st.session_state.answers[key] = "useful"
            st.rerun()
        if b2.button("👎 False alarm"):
            save_feedback(user_id, today, row["score"], "false_alarm")
            st.session_state.answers[key] = "false_alarm"
            st.rerun()
        st.caption("Your answer is stored with the score; false alarms are counted to tune the check.")
    else:
        st.success(f"Saved: {'useful' if answer == 'useful' else 'false alarm'}. Thank you.")
        if FEEDBACK.exists():
            fb = pd.read_csv(FEEDBACK)
            st.caption(f"Answers saved so far: {len(fb)} · false-alarm share {(fb.answer == 'false_alarm').mean():.0%}")
else:
    st.caption("No alert today, so nothing to answer. Your report is below.")

# ---------------- 4. weekly report ----------------
st.subheader("4 · Your weekly report")
rep = G.weekly_report(scored, today)
left, right = st.columns([3, 2])
with left:
    st.markdown("**This week compared with your usual (previous 4 weeks)**")
    st.dataframe(pd.DataFrame(rep["rows"]).rename(columns={
        "label": "Signal", "this_week": "This week", "usual": "Your usual", "change_pct": "Change %"}),
        hide_index=True)
    st.caption(f"Days with an alert this week: {rep['alert_days']} of 7")
with right:
    last_start = today - pd.Timedelta(days=7)
    prev_scored = scored[scored.date <= last_start]
    last_targets = G.weekly_targets(prev_scored, last_start, bool(prev_scored.tail(7).alert.any()))
    met = G.met_share(scored, last_start, last_targets)
    st.markdown("**Last week's targets**")
    for t in last_targets:
        m = met.get(t["signal"])
        done = "no data" if m is None else f"met on {m[0]} of {m[1]} days"
        st.markdown(f"- {D.LABELS[t['signal']].capitalize()}: {t['target']:,} {t['unit']} — {done}")
    alert_open = bool(scored.tail(7).alert.any())
    st.markdown("**Next week's targets**")
    for t in G.weekly_targets(scored, today, alert_open):
        st.markdown(f"- **{D.LABELS[t['signal']].capitalize()}: {t['target']:,} {t['unit']}** — why: {t['why']}.")
    if alert_open:
        st.caption("An alert is open this week, so targets hold your usual level instead of raising it.")

with st.expander("Your last 8 weeks"):
    recent = scored.tail(56).set_index("date")
    st.line_chart(recent[["score"]].assign(alert_threshold=D.THRESHOLD))
with st.expander("How the check works"):
    st.markdown(
        "Each day, every signal is compared with **your own** previous 8 weeks (median and spread). Only changes in "
        "the unhealthy direction count. The six signals are averaged into one change score and smoothed over 3 days. "
        f"An alert appears above **{D.THRESHOLD}**, the level that gave at most one false alarm per person per month "
        "on validation users. Targets are rules, not AI: at most +10% steps on your 4-week average, sleep 7–9 h, and "
        "no increase while an alert is open.")
