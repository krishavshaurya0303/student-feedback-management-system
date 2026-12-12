/*
  confetti.js - A small celebration after a student submits feedback.
  Draws ~160 coloured rectangles on a <canvas> and lets them fall.
*/
(function () {
  "use strict";
  var marker = document.getElementById("celebrate");
  if (!marker || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  var canvas = document.createElement("canvas");
  canvas.className = "confetti-canvas";
  document.body.appendChild(canvas);
  var ctx = canvas.getContext("2d");
  var W = canvas.width = window.innerWidth;
  var H = canvas.height = window.innerHeight;
  var colours = ["#7c5cff", "#22d3ee", "#f472b6", "#34d399", "#fbbf24", "#60a5fa"];
  var count = marker.dataset.allDone === "1" ? 320 : 160;   // more if everything is done
  var pieces = [];

  for (var i = 0; i < count; i++) {
    pieces.push({
      x: W / 2 + (Math.random() - 0.5) * 200,
      y: H * 0.35,
      vx: (Math.random() - 0.5) * 16,
      vy: Math.random() * -14 - 4,
      size: Math.random() * 7 + 5,
      spin: Math.random() * Math.PI,
      vspin: (Math.random() - 0.5) * 0.3,
      colour: colours[i % colours.length]
    });
  }

  var frames = 0;
  function draw() {
    ctx.clearRect(0, 0, W, H);
    pieces.forEach(function (p) {
      p.vy += 0.35;          // gravity
      p.vx *= 0.99;          // air resistance
      p.x += p.vx; p.y += p.vy; p.spin += p.vspin;
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.spin);
      ctx.fillStyle = p.colour;
      ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2);
      ctx.restore();
    });
    frames++;
    if (frames < 220) requestAnimationFrame(draw);
    else canvas.remove();
  }
  draw();
})();
