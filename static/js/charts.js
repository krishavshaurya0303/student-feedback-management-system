/*
  charts.js - Three tiny chart types drawn as SVG, written from scratch
  (no Chart.js, works fully offline).

  Any element with data-chart="radar" | "donut" | "line" is turned into a chart.
  The numbers come from data-* attributes filled in by the Jinja template.

  SVG basics used here:
    <polygon points="x1,y1 x2,y2 ...">   a closed shape (radar)
    <circle stroke-dasharray="a b">       a ring drawn in pieces (donut)
    <path d="M x,y L x,y ...">            a line through points (line chart)
*/
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function el(name, attrs, parent) {
    var node = document.createElementNS(NS, name);
    for (var k in attrs) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function css(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function svgFor(box, w, h) {
    box.innerHTML = "";
    return el("svg", { viewBox: "0 0 " + w + " " + h, width: "100%", height: "100%", role: "img" }, box);
  }
  function legend(box, series) {
    var div = document.createElement("div");
    div.className = "chart-legend";
    series.forEach(function (s) {
      var span = document.createElement("span");
      span.innerHTML = "<i style='background:" + s.color + "'></i>" + s.name;
      div.appendChild(span);
    });
    box.appendChild(div);
  }

  /* ---------------- Radar: one axis per criterion, value 0..5 ---------------- */
  function radar(box) {
    var labels = JSON.parse(box.dataset.labels);
    var series = JSON.parse(box.dataset.series);
    var W = 420, H = 340, cx = W / 2, cy = H / 2 + 6, R = 120, n = labels.length;
    var svg = svgFor(box, W, H);
    var grid = css("--grid-line"), text = css("--muted");

    function point(i, value) {
      var angle = -Math.PI / 2 + i * 2 * Math.PI / n;      // start at the top
      var r = R * value / 5;
      return [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
    }
    // background rings for 1..5
    for (var level = 1; level <= 5; level++) {
      var pts = [];
      for (var i = 0; i < n; i++) pts.push(point(i, level).join(","));
      el("polygon", { points: pts.join(" "), fill: "none", stroke: grid, "stroke-width": 1 }, svg);
    }
    // axes + labels
    for (i = 0; i < n; i++) {
      var end = point(i, 5), lab = point(i, 6.1);
      el("line", { x1: cx, y1: cy, x2: end[0], y2: end[1], stroke: grid }, svg);
      var t = el("text", { x: lab[0], y: lab[1] + 4, "text-anchor": "middle", fill: text, "font-size": 12 }, svg);
      t.textContent = labels[i];
    }
    // one polygon per data series
    series.forEach(function (s, si) {
      var pts = s.values.map(function (v, i) { return point(i, v || 0).join(","); }).join(" ");
      var g = el("g", { class: "radar-series", style: "animation-delay:" + (si * 0.15) + "s; transform-origin:" + cx + "px " + cy + "px" }, svg);
      el("polygon", { points: pts, fill: s.color, "fill-opacity": si === 0 ? 0.28 : 0.1, stroke: s.color,
                      "stroke-width": 2, "stroke-dasharray": si === 0 ? "" : "5 4" }, g);
      s.values.forEach(function (v, i) {
        var p = point(i, v || 0);
        var dot = el("circle", { cx: p[0], cy: p[1], r: 4, fill: s.color }, g);
        el("title", {}, dot).textContent = s.name + " · " + labels[i] + ": " + (v == null ? "—" : v.toFixed(2));
      });
    });
    if (series.length > 1) legend(box, series);
  }

  /* ---------------- Donut: share of each segment ---------------- */
  function donut(box) {
    var segments = JSON.parse(box.dataset.segments);
    var total = segments.reduce(function (a, s) { return a + s.value; }, 0);
    var svg = svgFor(box, 200, 200);
    var r = 70, C = 2 * Math.PI * r, offset = 0;
    el("circle", { cx: 100, cy: 100, r: r, fill: "none", stroke: css("--grid-line"), "stroke-width": 26 }, svg);
    segments.forEach(function (s, i) {
      if (!total || !s.value) return;
      var len = C * s.value / total;
      var c = el("circle", {
        cx: 100, cy: 100, r: r, fill: "none", stroke: s.color, "stroke-width": 26,
        "stroke-dasharray": len + " " + (C - len), "stroke-dashoffset": -offset,
        transform: "rotate(-90 100 100)", class: "donut-seg", style: "animation-delay:" + (i * 0.12) + "s"
      }, svg);
      el("title", {}, c).textContent = s.label + ": " + s.value + " (" + Math.round(100 * s.value / total) + "%)";
      offset += len;
    });
    var big = el("text", { x: 100, y: 98, "text-anchor": "middle", "font-size": 30, "font-weight": 700, fill: css("--text") }, svg);
    big.textContent = total;
    var small = el("text", { x: 100, y: 120, "text-anchor": "middle", "font-size": 12, fill: css("--muted") }, svg);
    small.textContent = "comments";
    legend(box, segments.map(function (s) {
      return { name: s.label + " " + (total ? Math.round(100 * s.value / total) : 0) + "%", color: s.color };
    }));
  }

  /* ---------------- Line: values over time ---------------- */
  function line(box) {
    var points = JSON.parse(box.dataset.points);
    var W = 640, H = 240, pad = { l: 34, r: 14, t: 16, b: 30 };
    var svg = svgFor(box, W, H);
    var max = Math.max.apply(null, points.map(function (p) { return p.value; }).concat([4]));
    max = Math.ceil(max / 4) * 4;
    var iw = W - pad.l - pad.r, ih = H - pad.t - pad.b;
    function x(i) { return pad.l + (points.length === 1 ? iw / 2 : i * iw / (points.length - 1)); }
    function y(v) { return pad.t + ih - v / max * ih; }

    for (var g = 0; g <= 4; g++) {             // horizontal grid lines + numbers
      var gv = max * g / 4;
      el("line", { x1: pad.l, x2: W - pad.r, y1: y(gv), y2: y(gv), stroke: css("--grid-line") }, svg);
      el("text", { x: pad.l - 8, y: y(gv) + 4, "text-anchor": "end", "font-size": 11, fill: css("--muted") }, svg).textContent = gv;
    }
    points.forEach(function (p, i) {           // every 2nd date label
      if (i % 2 === 0 || i === points.length - 1)
        el("text", { x: x(i), y: H - 8, "text-anchor": "middle", "font-size": 11, fill: css("--muted") }, svg).textContent = p.label;
    });

    var defs = el("defs", {}, svg);
    var grad = el("linearGradient", { id: "area-grad", x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
    el("stop", { offset: "0%", "stop-color": "#7c5cff", "stop-opacity": 0.45 }, grad);
    el("stop", { offset: "100%", "stop-color": "#7c5cff", "stop-opacity": 0 }, grad);

    var d = points.map(function (p, i) { return (i ? "L" : "M") + x(i) + "," + y(p.value); }).join(" ");
    el("path", { d: d + " L" + x(points.length - 1) + "," + y(0) + " L" + x(0) + "," + y(0) + " Z", fill: "url(#area-grad)", class: "line-area" }, svg);
    el("path", { d: d, fill: "none", stroke: "#7c5cff", "stroke-width": 3, "stroke-linejoin": "round", class: "line-path", pathLength: 1 }, svg);
    points.forEach(function (p, i) {
      var c = el("circle", { cx: x(i), cy: y(p.value), r: 4, fill: css("--surface-solid"), stroke: "#22d3ee", "stroke-width": 2, class: "line-dot" }, svg);
      el("title", {}, c).textContent = p.label + ": " + p.value + " submissions";
    });
  }

  var drawers = { radar: radar, donut: donut, line: line };
  function drawAll() {
    document.querySelectorAll("[data-chart]").forEach(function (box) {
      var draw = drawers[box.dataset.chart];
      if (draw) draw(box);
    });
  }
  drawAll();
  document.addEventListener("themechange", drawAll);   // colours depend on the theme
})();
