/*
  feedback.js - Makes the feedback form interactive.

  - Counts how many of the 5 criteria are answered (progress bar)
  - Shows the live average in the ring on the right
  - Enables the Submit button only when all 5 are answered
  - Sends the comment to the server (fetch) and shows the detected mood

  The server checks everything again (server-side validation), so this file
  only improves the experience; it is not the security.
*/
(function () {
  "use strict";
  var form = document.getElementById("feedback-form");
  if (!form) return;

  var KEYS = ["teaching", "knowledge", "communication", "punctuality", "overall"];
  var GRADES = [[4.5, "Outstanding 🌟"], [4, "Excellent"], [3.5, "Good"], [3, "Average"], [0, "Needs improvement"]];
  var answeredEl = document.getElementById("answered");
  var fill = document.getElementById("progress-fill");
  var submit = document.getElementById("submit-btn");
  var ring = document.querySelector(".live-score .ring");
  var ringText = ring.querySelector(".ring-text strong");
  var gradeEl = document.getElementById("live-grade");

  function update() {
    var values = [];
    KEYS.forEach(function (key) {
      var checked = form.querySelector("input[name=" + key + "]:checked");
      if (checked) values.push(parseInt(checked.value, 10));
    });
    answeredEl.textContent = values.length;
    fill.style.width = (values.length / KEYS.length * 100) + "%";
    submit.disabled = values.length !== KEYS.length;

    if (values.length) {
      var avg = values.reduce(function (a, b) { return a + b; }, 0) / values.length;
      ringText.textContent = avg.toFixed(1);
      ring.style.setProperty("--pct", avg / 5 * 100);
      for (var i = 0; i < GRADES.length; i++) {
        if (avg >= GRADES[i][0]) { gradeEl.textContent = GRADES[i][1]; break; }
      }
      ring.dataset.level = avg >= 4 ? "high" : avg >= 3 ? "mid" : "low";
    }
  }
  form.addEventListener("change", update);
  update();

  // Number keys 1-5 rate the criterion that currently has keyboard focus
  form.addEventListener("keydown", function (e) {
    if (e.target.type === "radio" && /^[1-5]$/.test(e.key)) {
      var target = form.querySelector("input[name=" + e.target.name + "][value='" + e.key + "']");
      target.checked = true; target.focus(); update();
    }
  });

  // Prevent double submission
  form.addEventListener("submit", function () {
    submit.disabled = true;
    submit.textContent = "Submitting…";
  });

  /* ---- live comment mood ---- */
  var comment = document.getElementById("comment");
  var counter = document.getElementById("char-count");
  var mood = document.getElementById("mood");
  var moodEmoji = mood.querySelector(".mood-emoji");
  var moodText = mood.querySelector(".mood-text");
  var token = form.querySelector("input[name=csrf_token]").value;
  var timer = null;
  var EMOJI = { Positive: "😊", Neutral: "😐", Negative: "😟" };

  function checkMood() {
    var text = comment.value.trim();
    if (!text) {
      mood.dataset.label = "none";
      moodEmoji.textContent = "✍️";
      moodText.textContent = "Start typing to see the detected mood…";
      return;
    }
    // fetch() sends a request to our Flask route without reloading the page
    fetch(form.dataset.sentimentUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
      body: JSON.stringify({ text: text })
    })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        mood.dataset.label = data.label.toLowerCase();
        moodEmoji.textContent = EMOJI[data.label];
        // show which words were detected: +good words, -bad words
        var words = data.positive.map(function (w) { return "+" + w; })
          .concat(data.negative.map(function (w) { return "\u2212" + w; }));
        moodText.textContent = data.label + " tone" + (words.length ? " · " + words.slice(0, 5).join("  ") : "");
      })
      .catch(function () { moodText.textContent = "Mood check unavailable"; });
  }

  comment.addEventListener("input", function () {
    counter.textContent = comment.value.length;
    clearTimeout(timer);
    timer = setTimeout(checkMood, 350);   // wait until the user pauses typing
  });
  counter.textContent = comment.value.length;
  if (comment.value) checkMood();
})();
