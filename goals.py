"""Weekly targets and weekly progress report (rule-based, NOT an AI component).

The AI component is detector.py. This module turns the user's own recent averages into
small, measurable targets for next week and writes the weekly report from computed numbers.
Safety rules declared in Milestone 2 (checked in the notebook):
  * a step target is at most 10% above the user's previous 4-week average,
  * a sleep target is between 7 and 9 hours,
  * no step-increase target while an alert from the last 7 days is open: recover first.
"""
import pandas as pd

STEP_RAISE = 0.05      # +5% a week when there is room
STEP_CAP = 0.10        # never more than +10% of the 4-week average
SLEEP_MIN, SLEEP_MAX = 7.0, 9.0
EXERCISE_RAISE = 5     # +5 min a day, up to 30
EXERCISE_CAP = 30


def _round(x, step):
    return round(x / step) * step


def weekly_targets(history: pd.DataFrame, today, alert_open: bool) -> list:
    """Targets for the 7 days after `today`, from the previous 28 days (today included)."""
    h = history[history.date <= today].tail(28)
    out = []

    steps = h.steps.mean()
    if pd.notna(steps):
        if alert_open:
            goal, why = _round(steps, 50), "keep your usual level while you recover from this week's change"
        elif steps >= 10000:
            goal, why = _round(steps, 50), "you are already above 10,000; keep it steady"
        else:
            goal = _round(min(steps * (1 + STEP_RAISE), steps * (1 + STEP_CAP)), 50)
            why = f"your 4-week average is {steps:,.0f}; a 5% step up is sustainable"
        out.append({"signal": "steps", "target": goal, "unit": "steps a day", "why": why})

    sleep = h.sleep_hours.mean()
    if pd.notna(sleep):
        goal = min(max(_round(sleep + 0.25, 0.25), SLEEP_MIN), SLEEP_MAX)
        why = (f"your 4-week average is {sleep:.1f} h; adults do best with 7-9 h"
               if sleep < SLEEP_MIN else f"your 4-week average is {sleep:.1f} h; a small, steady step up")
        out.append({"signal": "sleep_hours", "target": goal, "unit": "h a night", "why": why})

    ex = h.exercise_min.mean()
    if pd.notna(ex):
        goal = int(min(_round(ex, 5) + EXERCISE_RAISE, max(EXERCISE_CAP, _round(ex, 5))))
        if alert_open:
            goal = int(_round(ex, 5))
        out.append({"signal": "exercise_min", "target": goal, "unit": "min a day",
                    "why": f"your 4-week average is {ex:.0f} min" + ("; no increase while recovering" if alert_open else "")})
    return out


def met_share(history: pd.DataFrame, start, targets: list) -> dict:
    """Share of the 7 days from `start` on which each target was met (None if no data)."""
    week = history[(history.date > start) & (history.date <= start + pd.Timedelta(days=7))]
    res = {}
    for t in targets:
        vals = week[t["signal"]].dropna()
        res[t["signal"]] = None if vals.empty else (int((vals >= t["target"]).sum()), int(len(vals)))
    return res


def weekly_report(history: pd.DataFrame, today) -> dict:
    """Numbers for the weekly report: this week vs the previous 4 weeks, and alerts."""
    past = history[history.date <= today]
    week, prev = past.tail(7), past.iloc[-35:-7]
    rows = []
    for col, label, unit, fmt in [("sleep_hours", "Sleep", " h", "{:.1f}"), ("steps", "Steps", "", "{:,.0f}"),
                                  ("resting_hr", "Resting heart rate", " bpm", "{:.1f}"),
                                  ("stress", "Stress", "/100", "{:.0f}"), ("exercise_min", "Exercise", " min", "{:.0f}"),
                                  ("nutrition_score", "Nutrition score", "/100", "{:.0f}")]:
        now, before = week[col].mean(), prev[col].mean()
        if pd.isna(now) or pd.isna(before):
            continue
        change = (now - before) / before * 100 if before else 0
        rows.append({"label": label, "this_week": fmt.format(now) + unit, "usual": fmt.format(before) + unit,
                     "change_pct": round(change, 1) + 0.0})   # + 0.0 turns -0.0 into 0.0
    alerts = int(week["alert"].sum()) if "alert" in week else 0
    return {"rows": rows, "alert_days": alerts}
