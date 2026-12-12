# Testing Checklist

## A. Automated tests (run before the demo)
```bash
python -m unittest discover -s tests -v
```
Expected result: `Ran 37 tests ... OK`. Each test uses its own temporary database, so your data is safe.

## B. Manual checklist (tick each item)
Reset the data first with `python init_db.py`, then start the app with `python app.py`.

### Login and security
- [ ] Login page loads. The demo buttons fill the form for each role.
- [ ] Wrong password → red toast "Invalid ID or password".
- [ ] Each role lands on its own dashboard.
- [ ] While logged in as a student, open `/admin/dashboard` → "403 Access denied" page.
- [ ] Log out, then press the browser Back button and refresh → you are sent to login.
- [ ] Open `/anything` → 404 page.

### Student (25CSE001 / student123)
- [ ] Dashboard shows **2/5** in the ring. CS301 and CS302 show "Submitted"; the other three show "Pending".
- [ ] Open CS303. Submit stays disabled until all 5 criteria are rated.
- [ ] The progress bar and live average ring update with each click.
- [ ] Type "very clear and helpful" → mood turns **green / Positive**. Type "boring and confusing" → **red / Negative**.
- [ ] Submit → success toast + confetti. The ring now shows 3/5.
- [ ] Type `/student/feedback/<id of CS303>` in the address bar again → "already submitted" warning.
- [ ] My Feedback shows the new entry at the top, with stars and comment.

### Faculty (meera.iyer@college.edu / faculty123)
- [ ] Report shows score, responses, positive %, change since last term.
- [ ] Radar shows two shapes (faculty vs CSE average).
- [ ] Switch term to 2025-26 EVEN → numbers change.
- [ ] No student names appear anywhere.
- [ ] Print / PDF opens a clean print preview.

### Admin (admin / admin123)
- [ ] Dashboard: counts, line chart, participation ring, radar, donut, leaderboard, needs attention, live feed.
- [ ] Close window → banner turns red. Log in as a student → the feedback buttons say "Not available". Re-open the window.
- [ ] Students: search "aarav" filters rows. The department filter works. Clicking a header sorts.
- [ ] Add a student with a bad email and semester → errors appear next to the fields.
- [ ] Add a valid student → success toast. The student appears in the list and can log in.
- [ ] Try to delete 25CSE001 → confirm dialog → "Cannot delete … feedback kept for reports".
- [ ] Delete the student you just added → removed.
- [ ] Faculty: add, edit and delete work the same way.
- [ ] Subjects: edit CS506 and assign Dr. Neha Gupta → a CSE Sem 5 student can now give CS506 feedback.
- [ ] Reports: the heatmap colours make sense (CS305 is red-ish). Change the department filter to ECE.
- [ ] Click a subject → subject report with radar, insights, comments, word cloud.
- [ ] Feedback explorer: Mood = Negative + "With comments only" → only negative comments.
- [ ] CSV export downloads and opens in Excel.
- [ ] Settings: an invalid term "abc" → error. A valid "2026-27 EVEN" → new round starts (students show 0/5).
- [ ] Theme toggle (moon/sun) switches light/dark and is remembered after a refresh.
- [ ] Ctrl+K opens the command palette. Type "sub" and press Enter → Subjects page.
- [ ] Narrow the browser to phone width → the sidebar becomes a ☰ menu.

## C. Test cases and results
The full table of 31 documented test cases with inputs, expected results and results is in
`docs/PROJECT_NOTES.md`, section 22. Every one of them has an automated test in `tests/test_app.py`.

## D. Issues found and fixed during development
| Issue | Cause | Fix |
|-------|-------|-----|
| "Never late, always punctual" was labelled Neutral | The negation "never" also flipped "punctual" | Sentences are now split into clauses at punctuation and "but" before negation is checked |
| A comment mixing praise and complaint ("very clear … but often late") counted as Positive | A threshold of 0.25 was too low for mixed comments | Thresholds changed to > 0.3 / < −0.3 |
| A square glow appeared behind the progress rings | SVG filter clipped by the element box | `overflow: visible` on the ring SVG and a smaller glow |
