"""
sentiment.py - A simple, rule-based sentiment analyser for feedback comments.

No AI and no external library: we keep two word lists (positive / negative)
and count how many of each appear in the comment.

Rules:
  1. Each positive word = +1, each negative word = -1.
  2. Negation: if "not", "never", "no" ... appears up to 3 words before,
     in the same clause, the value is flipped ("not good" -> negative,
     "never late" -> positive). A clause ends at , . ; ! ? or the word "but".
  3. Intensifier: "very", "really", "extremely" ... directly before a word
     makes it stronger ("very good" = +1.5).
  4. Final score = average value of the matched words, kept between -1 and +1.
     score > 0.3 -> Positive, score < -0.3 -> Negative, otherwise Neutral.
"""
import re

POSITIVE_WORDS = {
    "good", "great", "excellent", "clear", "clearly", "helpful", "best", "amazing",
    "interesting", "engaging", "patient", "knowledgeable", "punctual", "love", "loved",
    "enjoy", "enjoyed", "nice", "awesome", "supportive", "easy", "understandable",
    "friendly", "organized", "organised", "fantastic", "brilliant", "perfect",
    "informative", "motivating", "inspiring", "useful", "practical", "confident",
    "regular", "well", "approachable", "simple", "thorough", "favourite", "favorite",
    "outstanding", "wonderful", "detailed", "structured", "fun", "superb", "excited",
    "smooth", "encouraging", "kind", "lucid", "enthusiastic", "impressive",
}

NEGATIVE_WORDS = {
    "bad", "boring", "poor", "late", "confusing", "confused", "difficult", "unclear",
    "rude", "worst", "hard", "slow", "monotonous", "irregular", "absent", "lack",
    "lacks", "lacking", "struggle", "struggling", "hate", "waste", "useless",
    "disorganized", "disorganised", "rushed", "rush", "problem", "incomplete",
    "fast", "strict", "skip", "skips", "skipped", "cancelled", "canceled", "noisy",
    "inaudible", "unprepared", "careless", "terrible", "horrible", "annoying",
    "dull", "complicated", "lost", "worse", "unhelpful", "messy", "weak",
}

NEGATIONS = {
    "not", "no", "never", "dont", "don't", "doesnt", "doesn't", "isnt", "isn't",
    "wasnt", "wasn't", "cannot", "can't", "cant", "didnt", "didn't", "hardly",
    "without", "nor", "barely",
}

INTENSIFIERS = {
    "very": 1.5, "really": 1.5, "extremely": 2.0, "so": 1.3, "too": 1.3,
    "highly": 1.5, "super": 1.5, "quite": 1.2, "absolutely": 1.8, "most": 1.3,
}

WORD_PATTERN = re.compile(r"[a-z']+")
CLAUSE_SPLIT = re.compile(r"[.,;!?]|\bbut\b")


def tokenize(text):
    """Lower-case the text and split it into words."""
    return WORD_PATTERN.findall((text or "").lower())


def analyse(text):
    """
    Analyse one comment.
    Returns a dict: {"score": float -1..1, "label": str,
                     "positive": [words], "negative": [words]}
    """
    total = 0.0
    hits = 0
    found_positive, found_negative = [], []

    # Work clause by clause so "never late, always punctual" is read correctly
    for clause in CLAUSE_SPLIT.split((text or "").lower()):
        words = tokenize(clause)
        for i, word in enumerate(words):
            result = word_value(words, i)
            if result is None:          # not a sentiment word
                continue
            value, negated = result
            shown = ("not " + word) if negated else word
            (found_positive if value > 0 else found_negative).append(shown)
            total += value
            hits += 1
    return finish(total, hits, found_positive, found_negative)


def word_value(words, i):
    """Return (value, negated) for words[i], or None if it is not in our lists."""
    word = words[i]
    if word in POSITIVE_WORDS:
        value = 1.0
    elif word in NEGATIVE_WORDS:
        value = -1.0
    else:
        return None

    # Rule 2: look at the 3 words before this one for a negation
    window = words[max(0, i - 3):i]
    negated = any(w in NEGATIONS for w in window)
    if negated:
        value = -value

    # Rule 3: an intensifier directly before the word
    if i > 0 and words[i - 1] in INTENSIFIERS:
        value *= INTENSIFIERS[words[i - 1]]
    return value, negated


def finish(total, hits, found_positive, found_negative):
    """Rule 4: turn the total into a score between -1 and +1 and a label."""
    score = 0.0 if hits == 0 else max(-1.0, min(1.0, total / hits))

    if score > 0.3:
        label = "Positive"
    elif score < -0.3:
        label = "Negative"
    else:
        label = "Neutral"

    return {
        "score": round(score, 2),
        "label": label,
        "positive": found_positive,
        "negative": found_negative,
    }


if __name__ == "__main__":
    # Quick manual check:  python sentiment.py
    for sample in ["Very clear and helpful classes",
                   "Classes are boring and often late",
                   "Never late, always punctual",
                   "Not good at explaining"]:
        print(sample, "->", analyse(sample))
