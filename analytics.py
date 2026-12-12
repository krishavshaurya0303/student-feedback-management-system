"""
analytics.py - All calculations used by the dashboards and reports.

Most numbers (averages, counts) are calculated by SQLite itself using
AVG(), COUNT() and SUM() with GROUP BY. Python only formats the results
and builds the "insights" sentences.

NOTE: the `where` strings passed to these functions are always written by
us in the route code. Values chosen by the user are passed separately as
`params` (the ? placeholders), so SQL injection is not possible.
"""
import re
from collections import Counter
from datetime import date, timedelta

from config import CRITERIA, CRITERIA_KEYS
from db import query_all, query_one

# Average of the five ratings of ONE feedback row
SCORE_SQL = "(f.teaching + f.knowledge + f.communication + f.punctuality + f.overall) / 5.0"

STOP_WORDS = {
    "the", "and", "are", "is", "a", "an", "to", "of", "in", "on", "for", "with", "we",
    "it", "be", "that", "this", "was", "very", "more", "but", "after", "each", "would",
    "could", "have", "has", "our", "us", "at", "by", "from", "so", "too", "all", "as",
    "makes", "feels", "still", "out", "every", "always", "often", "really", "like",
    "please", "class", "classes", "subject", "while", "everything", "back", "were", "been",
    "they", "them", "their", "there", "what", "when", "which", "also", "only", "some", "your",
}


def grade(score):
    """Convert an average score (1-5) into a word."""
    if score is None:
        return "No data"
    if score >= 4.5:
        return "Outstanding"
    if score >= 4.0:
        return "Excellent"
    if score >= 3.5:
        return "Good"
    if score >= 3.0:
        return "Average"
    return "Needs Improvement"


def summarise(where="1=1", params=()):
    """
    Summary of all feedback rows matching `where`.
    Returns responses, average per criterion, overall score,
    rating distribution (how many 1s, 2s ... 5s) and sentiment counts.
    """
    params = tuple(params)
    row = query_one(f"""
        SELECT COUNT(*)              AS responses,
               AVG(f.teaching)       AS teaching,
               AVG(f.knowledge)      AS knowledge,
               AVG(f.communication)  AS communication,
               AVG(f.punctuality)    AS punctuality,
               AVG(f.overall)        AS overall,
               AVG({SCORE_SQL})      AS score,
               COUNT(f.comment)      AS comments,
               COALESCE(SUM(f.sentiment_label = 'Positive'), 0) AS positive,
               COALESCE(SUM(f.sentiment_label = 'Neutral'), 0)  AS neutral,
               COALESCE(SUM(f.sentiment_label = 'Negative'), 0) AS negative
        FROM feedback f
        JOIN subjects s ON s.subject_id = f.subject_id
        WHERE {where}""", params)

    # Distribution: put the 5 rating columns under each other (UNION ALL), then count
    parts = [f"SELECT f.{key} AS value FROM feedback f "
             f"JOIN subjects s ON s.subject_id = f.subject_id WHERE {where}"
             for key in CRITERIA_KEYS]
    dist_rows = query_all(
        f"SELECT value, COUNT(*) AS n FROM ({' UNION ALL '.join(parts)}) GROUP BY value",
        params * len(CRITERIA_KEYS))
    distribution = {v: 0 for v in range(1, 6)}
    for r in dist_rows:
        distribution[r["value"]] = r["n"]

    averages = {key: (round(row[key], 2) if row[key] is not None else None) for key in CRITERIA_KEYS}
    score = round(row["score"], 2) if row["score"] is not None else None
    sentiment = {"Positive": row["positive"], "Neutral": row["neutral"], "Negative": row["negative"]}
    analysed = sum(sentiment.values())

    return {
        "responses": row["responses"],
        "averages": averages,
        "score": score,
        "grade": grade(score),
        "distribution": distribution,
        "comments": row["comments"],
        "sentiment": sentiment,
        "positive_pct": round(100 * sentiment["Positive"] / analysed) if analysed else 0,
    }


def comment_list(where, params, limit=60):
    """Latest comments (anonymous - the student's name is never selected)."""
    return query_all(f"""
        SELECT f.comment, f.sentiment_label, f.sentiment_score, f.submitted_at,
               {SCORE_SQL} AS score, s.code, s.name AS subject_name
        FROM feedback f JOIN subjects s ON s.subject_id = f.subject_id
        WHERE f.comment IS NOT NULL AND {where}
        ORDER BY f.submitted_at DESC LIMIT {int(limit)}""", tuple(params))


def word_cloud(comments, limit=28):
    """Most frequent meaningful words in the comments, with a size from 1 to 5."""
    counter = Counter()
    for row in comments:
        for word in re.findall(r"[a-z]+", row["comment"].lower()):
            if len(word) > 3 and word not in STOP_WORDS:
                counter[word] += 1
    common = counter.most_common(limit)
    if not common:
        return []
    top = common[0][1]
    words = [{"word": w, "count": c, "size": 1 + round(4 * c / top)} for w, c in common]
    words.sort(key=lambda item: item["word"])     # alphabetical looks like a cloud
    return words


def subject_rows(term, department=None):
    """One row per subject: responses, enrolled students, averages, sentiment."""
    where, params = "1=1", [term]
    if department:
        where, params = "s.department = ?", [term, department]
    rows = query_all(f"""
        SELECT s.subject_id, s.code, s.name, s.department, s.semester,
               fa.faculty_id, fa.name AS faculty_name,
               (SELECT COUNT(*) FROM students st
                 WHERE st.department = s.department AND st.semester = s.semester) AS enrolled,
               COUNT(f.feedback_id)  AS responses,
               AVG(f.teaching) AS teaching, AVG(f.knowledge) AS knowledge,
               AVG(f.communication) AS communication, AVG(f.punctuality) AS punctuality,
               AVG(f.overall) AS overall, AVG({SCORE_SQL}) AS score,
               COALESCE(SUM(f.sentiment_label = 'Positive'), 0) AS positive,
               COALESCE(SUM(f.sentiment_label = 'Negative'), 0) AS negative
        FROM subjects s
        LEFT JOIN faculty fa ON fa.faculty_id = s.faculty_id
        LEFT JOIN feedback f ON f.subject_id = s.subject_id AND f.term = ?
        WHERE {where}
        GROUP BY s.subject_id
        ORDER BY s.department, s.semester, s.code""", params)
    result = []
    for r in rows:
        item = dict(r)
        item["rate"] = round(100 * r["responses"] / r["enrolled"]) if r["enrolled"] else 0
        item["grade"] = grade(r["score"])
        result.append(item)
    return result


def faculty_rows(term, department=None):
    """Faculty leaderboard for a term, including change since the previous term."""
    where, params = "1=1", [term]
    if department:
        where, params = "fa.department = ?", [term, department]
    rows = query_all(f"""
        SELECT fa.faculty_id, fa.name, fa.department, fa.designation,
               (SELECT COUNT(*) FROM subjects s WHERE s.faculty_id = fa.faculty_id) AS subjects,
               COUNT(f.feedback_id) AS responses,
               AVG({SCORE_SQL}) AS score,
               COALESCE(SUM(f.sentiment_label = 'Positive'), 0) AS positive
        FROM faculty fa
        LEFT JOIN feedback f ON f.faculty_id = fa.faculty_id AND f.term = ?
        WHERE {where}
        GROUP BY fa.faculty_id
        ORDER BY score IS NULL, score DESC""", params)

    previous = previous_term(term)
    old_scores = {}
    if previous:
        for r in query_all(f"SELECT f.faculty_id, AVG({SCORE_SQL}) AS score FROM feedback f "
                           "WHERE f.term = ? GROUP BY f.faculty_id", (previous,)):
            old_scores[r["faculty_id"]] = r["score"]

    result = []
    for rank, r in enumerate(rows, start=1):
        item = dict(r)
        item["rank"] = rank if r["score"] is not None else None
        item["grade"] = grade(r["score"])
        old = old_scores.get(r["faculty_id"])
        item["delta"] = round(r["score"] - old, 2) if (old is not None and r["score"] is not None) else None
        result.append(item)
    return result


def all_terms():
    """Every term that has feedback, newest first (plus the current term)."""
    rows = query_all("SELECT term FROM feedback GROUP BY term ORDER BY MIN(submitted_at) DESC")
    terms = [r["term"] for r in rows]
    current = query_one("SELECT value FROM settings WHERE key = 'current_term'")
    if current and current["value"] not in terms:
        terms.insert(0, current["value"])
    return terms


def previous_term(term):
    """The term whose feedback was collected just before `term`."""
    row = query_one("""
        SELECT term FROM feedback GROUP BY term
        HAVING MIN(submitted_at) < (SELECT MIN(submitted_at) FROM feedback WHERE term = ?)
        ORDER BY MIN(submitted_at) DESC LIMIT 1""", (term,))
    return row["term"] if row else None


def daily_counts(term, days=14):
    """Number of submissions per day for the last `days` days (for the line chart)."""
    rows = query_all("""
        SELECT date(submitted_at) AS day, COUNT(*) AS n FROM feedback
        WHERE term = ? AND date(submitted_at) >= date('now', 'localtime', ?)
        GROUP BY day""", (term, f"-{days - 1} days"))
    counts = {r["day"]: r["n"] for r in rows}
    today = date.today()
    points = []
    for i in range(days - 1, -1, -1):
        day = today - timedelta(days=i)
        points.append({"label": day.strftime("%d %b"), "value": counts.get(day.isoformat(), 0)})
    return points


def insights(summary, compare=None, compare_name="the department", previous=None, rate=None):
    """
    Turn numbers into short readable sentences.
    Each insight: {"tone": good/bad/info, "icon": name, "text": sentence}
    """
    tips = []
    if not summary["responses"]:
        return [{"tone": "info", "icon": "clock", "text": "No feedback has been submitted for this selection yet."}]

    averages = {k: v for k, v in summary["averages"].items() if v is not None}
    labels = {c["key"]: c["label"] for c in CRITERIA}
    best = max(averages, key=averages.get)
    worst = min(averages, key=averages.get)

    tips.append({"tone": "good", "icon": "award",
                 "text": f"Strongest area is {labels[best]} ({averages[best]:.2f} / 5)."})
    if averages[worst] < 3.5:
        tips.append({"tone": "bad", "icon": "alert",
                     "text": f"{labels[worst]} needs attention: it averages only {averages[worst]:.2f} / 5."})
    elif best != worst:
        tips.append({"tone": "info", "icon": "target",
                     "text": f"Lowest area is {labels[worst]} ({averages[worst]:.2f}), still a healthy rating."})

    if compare and compare["score"] is not None and summary["score"] is not None:
        diff = summary["score"] - compare["score"]
        if abs(diff) < 0.05:
            text = f"Overall score is in line with {compare_name} average ({compare['score']:.2f})."
            tone = "info"
        else:
            word = "above" if diff > 0 else "below"
            text = f"Overall score is {abs(diff):.2f} points {word} {compare_name} average ({compare['score']:.2f})."
            tone = "good" if diff > 0 else "bad"
        tips.append({"tone": tone, "icon": "layers", "text": text})

    if previous and previous["score"] is not None:
        diff = summary["score"] - previous["score"]
        if abs(diff) >= 0.05:
            word = "improved" if diff > 0 else "dropped"
            tips.append({"tone": "good" if diff > 0 else "bad", "icon": "trend",
                         "text": f"Score has {word} by {abs(diff):.2f} since last term ({previous['score']:.2f})."})

    analysed = sum(summary["sentiment"].values())
    if analysed:
        tips.append({"tone": "good" if summary["positive_pct"] >= 50 else "info", "icon": "message",
                     "text": f"{summary['positive_pct']}% of {analysed} written comments are positive, "
                             f"{summary['sentiment']['Negative']} negative."})

    if rate is not None and rate < 60:
        tips.append({"tone": "bad", "icon": "users",
                     "text": f"Only {rate}% of students have responded so far. Results may change."})
    return tips
