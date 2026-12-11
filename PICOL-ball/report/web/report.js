/* PICOL-ball report: scroll-driven 3D stories (pattern from zkarim28.github.io
   docs/scroll-driven-design.md). Each .story is a tall section with a sticky stage;
   scroll progress p (0..1) drives its 3D scene, caption, pills and progress bar.
   Scenes are built when their section comes near the screen and released when far,
   so phones never hold many WebGL contexts. Without html.sy (reduced motion) every
   story shows its final state. */
(function () {
  "use strict";
  var SY = document.documentElement.classList.contains("sy");
  var S3 = window.Scene3D, M = window.PICOL_MODEL, D = window.PICOL_STROKES;
  var hex = S3.hex;
  var COL = { ball: hex("#d9f24a"), cyan: hex("#00d4ff"), purple: hex("#8b5cf6"), green: hex("#10b981"), orange: hex("#ff8a3d"),
    cream: [0.93, 0.9, 0.84], lid: [0.55, 0.42, 0.95], dim: hex("#1e3a5f"), grey: hex("#475569") };
  function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
  function seg(p, a, b) { return clamp((p - a) / (b - a), 0, 1); }
  function ease(t) { return t * t * (3 - 2 * t); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function lerp3(a, b, t) { return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; }
  function shade(c, k) { return [c[0] * k, c[1] * k, c[2] * k]; }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  var paddleGeo = null;
  function paddleParts(scene) {
    if (!paddleGeo) paddleGeo = { paddle: S3.model(M.paddle), lid: S3.model(M.lid),
      stack: S3.box(M.stack.x0, M.stack.x1, M.stack.y0, M.stack.y1, M.stack.z0, M.stack.z1) };
    return { paddle: scene.add(paddleGeo.paddle, { color: COL.cream }), lid: scene.add(paddleGeo.lid, { color: COL.lid }),
      stack: scene.add(paddleGeo.stack, { color: hex("#1fb86b") }) };
  }
  function hinge(deg) {
    return S3.chain(S3.translate(0, M.hinge.y, M.hinge.z), S3.rot("x", -deg), S3.translate(0, -M.hinge.y, -M.hinge.z));
  }

  // ---------- story registry ----------
  var stories = [];
  function story(id, o) {
    var sec = document.getElementById(id);
    if (!sec) return;
    stories.push({ id: id, sec: sec, o: o, last: -1, scene: null, parts: null, failed: false,
      pills: $$(".pills li", sec), caption: $(".caption", sec), bar: $(".bar i", sec), hint: $(".hint", sec) });
  }
  function progress(s) {
    var forced = window.__forceP; // test hook: {storyId: p}
    if (forced && s.id in forced) return forced[s.id];
    if (!SY || !s.pills.length) return 1;
    var r = s.sec.getBoundingClientRect(), total = s.sec.offsetHeight - innerHeight;
    return total > 0 ? clamp(-r.top / total, 0, 1) : 1;
  }
  function ensure(s, near) {
    var canvas = $("canvas", s.sec);
    if (!canvas || s.failed) return;
    if (near && !s.scene) {
      try {
        s.scene = new S3.Scene(canvas, { interactive: !!s.o.interactive });
        s.parts = s.o.build(s.scene);
        s.last = -1;
      } catch (e) {
        s.failed = true; s.scene = null; s.sec.classList.add("nogl");
      }
    } else if (!near && s.scene) {
      s.scene.dispose();
      var fresh = canvas.cloneNode(false);
      canvas.parentNode.replaceChild(fresh, canvas);
      s.scene = null; s.parts = null;
    }
  }
  function tick() {
    ticking = false;
    stories.forEach(function (s) {
      var r = s.sec.getBoundingClientRect();
      ensure(s, r.height > 0 && r.bottom > -1.5 * innerHeight && r.top < 2.5 * innerHeight);
      var p = progress(s);
      if (Math.abs(p - s.last) < 1e-4) return;
      s.last = p;
      var on = 0;
      s.pills.forEach(function (li, i) { if (p >= parseFloat(li.dataset.at)) on = i; });
      s.pills.forEach(function (li, i) { li.className = i === on ? "on" : i < on ? "done" : ""; });
      if (s.caption && s.pills[on]) s.caption.innerHTML = s.pills[on].dataset.caption;
      if (s.bar) s.bar.style.width = (p * 100).toFixed(1) + "%";
      if (s.hint) s.hint.style.opacity = p > 0.9 ? 0 : 1;
      if (s.o.update) s.o.update(p, s.scene, s.parts, s);
      if (s.scene) s.scene.request();
    });
    var max = document.documentElement.scrollHeight - innerHeight;
    $("#progress").style.width = (max > 0 ? scrollY / max * 100 : 0) + "%";
    var current = null;
    $$("main > [data-nav]").forEach(function (sec) { if (sec.getBoundingClientRect().top < innerHeight * 0.4) current = sec.dataset.nav; });
    $$("#nav a").forEach(function (a) { a.classList.toggle("on", a.getAttribute("href") === "#" + current); });
  }
  var ticking = false;
  function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(tick); } }

  // ---------- videos: play only while on screen; never with reduced motion ----------
  var RM = !SY;
  function startVideo(v) {
    if (!v.getAttribute("src") && v.dataset.src) v.src = v.dataset.src;
    v.dataset.on = "1";
    if (!RM && v.play) { var q = v.play(); if (q && q.catch) q.catch(function () {}); }
  }
  var watch = window.IntersectionObserver ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      var v = e.target;
      if (!v.dataset.on) return;
      if (e.isIntersecting) { if (!RM) { var q = v.play(); if (q && q.catch) q.catch(function () {}); } } else v.pause();
    });
  }) : null;
  $$("video").forEach(function (v) { if (watch) watch.observe(v); });
  // Videos outside scroll stories start the first time they come near the screen.
  var lazyVideos = $$("#printed video");
  if (window.IntersectionObserver) {
    var starter = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { startVideo(e.target); starter.unobserve(e.target); } });
    }, { rootMargin: "200px" });
    lazyVideos.forEach(function (v) { starter.observe(v); });
  } else lazyVideos.forEach(startVideo);

  // ---------- hero: full-screen lab video; scroll pushes in and lifts the title ----------
  story("hero", {
    update: function (p) {
      var v = $("#heroVideo"), media = $("#hero .hero-media");
      if (!v.dataset.on) {
        var tall = innerHeight > innerWidth * 1.05;
        v.poster = tall ? v.dataset.tallPoster : v.dataset.widePoster;
        v.dataset.src = tall ? v.dataset.tall : v.dataset.wide;
        startVideo(v);
      }
      media.style.setProperty("--zoom", (1 + 0.14 * p).toFixed(4));
      $("#hero .hero-copy").style.setProperty("--lift", ease(seg(p, 0.78, 1)).toFixed(3));
    }
  });

  // ---------- opener: lines replace each other while tiles slide in ----------
  story("opener", {
    update: function (p) {
      var lines = $$("#opener .line"), cur = Math.min(lines.length - 1, Math.floor(p * lines.length));
      lines.forEach(function (l, i) { l.classList.toggle("on", i === cur); });
      var at = [0.02, 0.22, 0.47, 0.55, 0.72, 0.8];
      $$("#opener .tile").forEach(function (t, i) {
        var show = p >= at[i];
        t.classList.toggle("in", show);
        var v = $("video", t);
        if (v && show && !v.dataset.on) startVideo(v);
      });
    }
  });

  // ---------- swing: the 3D paddle plays each stroke and the ball flies ----------
  var STROKES = [
    { name: "a forehand", axis: "z", a0: 70, a1: -35, end: [380, -1900, -213], bump: 420 },
    { name: "a backhand", axis: "z", a0: -70, a1: 35, end: [-380, -1900, -213], bump: 420 },
    { name: "a smash", axis: "x", a0: 85, a1: -45, end: [140, -1250, -213], bump: 40 },
    { name: "a dink", axis: "x", a0: 18, a1: -14, end: [0, -1100, -213], bump: 260 }];
  var BALL_START = [0, -70, 150];
  story("swing", {
    build: function (sc) {
      sc.set({ target: [0, -520, 60], yaw: 128, pitch: 13, dist: 1150, near: 10, far: 20000, fit: 1.1 });
      var parts = paddleParts(sc);
      parts.stack.visible = false;
      parts.floor = sc.add(S3.grid(-1000, 1000, -2400, 400, 200, -250, 4), { color: COL.cyan, alpha: 0.28, emi: 0.7 });
      parts.net = sc.add(S3.box(-800, 800, -1000, -994, -250, -130), { color: [0.85, 0.9, 1], alpha: 0.18, emi: 0.4 });
      parts.ball = sc.add(S3.sphere(37), { color: COL.ball, emi: 0.25 });
      parts.trail = sc.add(S3.tube([[0, 0, 0], [0, 0, 1]], 5), { color: COL.ball, alpha: 0.55, emi: 0.6 });
      return parts;
    },
    update: function (p, sc, parts) {
      var f = seg(p, 0, 0.8) * 4, i = Math.min(3, Math.floor(f)), u = p >= 0.8 ? 1 : f - i, st = STROKES[i];
      $("#swingVerb").innerHTML = "Swing <span>" + st.name + "</span>.";
      if (!sc) return;
      var angle = lerp(st.a0, st.a1, ease(seg(u, 0, 0.7)));
      var m = S3.chain(S3.rot(st.axis, angle), S3.rot("x", 90), S3.translate(0, 0, -7.2));
      parts.paddle.matrix = m; parts.lid.matrix = m;
      var w = seg(u, 0.5, 1);
      function at(t) { var q = lerp3(BALL_START, st.end, t); q[2] += 4 * st.bump * t * (1 - t); return q; }
      var b = at(w);
      parts.ball.matrix = S3.translate(b[0], b[1], b[2]);
      var pts = [];
      for (var k = 0; k <= 30; k++) pts.push(at(w * k / 30));
      parts.trail.visible = w > 0.02;
      if (w > 0.02) parts.trail.set(S3.tube(pts, 5, 8));
      // Tall phone canvases centre nearer the paddle so it stays in frame.
      var tall = sc.canvas.clientHeight > sc.canvas.clientWidth;
      sc.set({ yaw: 128 + p * 22, target: tall ? [0, -240, 60] : [0, -520, 60] });
    }
  });

  // ---------- pipeline: a data packet travels through ten stages ----------
  var STAGES = [
    ["MPU-6050", "pico", "Accel and gyro, 200 Hz, I²C 400 kHz"], ["Calibrate", "pico", "2 s still: gyro bias and rest gravity"],
    ["Fuse", "pico", "Quaternion, gated gravity feedback"], ["Segment", "pico", "Rotation burst becomes a swing window"],
    ["Match", "pico", "Banded DTW against templates, then a stroke check"], ["Shot", "pico", "Stroke, timing, power become a launch"],
    ["Play", "pico", "Physics, rules, opponent, score at 100 Hz"], ["Snapshot", "pc", "JSON over USB at 20 Hz"],
    ["Render", "pc", "pygame draws with a 50 ms buffer"], ["Train", "pc", "Motion Lab records new templates"]];
  story("pipeline", {
    build: function (sc) {
      sc.set({ yaw: -22, pitch: 30, dist: 7, target: [0, 0, 0.2], near: 0.1, far: 200 });
      var parts = { blocks: [], labels: [] }, n = STAGES.length;
      sc.add(S3.tube([[0, 0, 0.22], [(n - 1) * 1.5, 0, 0.22]], 0.035), { color: COL.dim, emi: 0.5 });
      sc.add(S3.grid(-2, (n - 1) * 1.5 + 2, -2, 2, 0.5, -0.01, 0.008), { color: COL.cyan, alpha: 0.2, emi: 0.7 });
      var geo = S3.box(-0.55, 0.55, -0.4, 0.4, 0, 0.45);
      STAGES.forEach(function (st, i) {
        parts.blocks.push(sc.add(geo, { color: st[1] === "pico" ? COL.green : COL.purple }));
        parts.labels.push(sc.label(st[0], [i * 1.5, 0, 0.9], "tag"));
      });
      parts.packet = sc.add(S3.sphere(0.13), { color: COL.ball, emi: 0.7 });
      return parts;
    },
    update: function (p, sc, parts) {
      var n = STAGES.length, f = seg(p, 0.02, 0.95) * (n - 1), cur = Math.round(f), st = STAGES[cur];
      $("#pipeCard").innerHTML = "<span class='where " + st[1] + "'>" + (st[1] === "pico" ? "Pico W" : "PC") + "</span><b>" + st[0] + "</b>" + st[2];
      if (!sc) return;
      parts.blocks.forEach(function (b, i) {
        var base = STAGES[i][1] === "pico" ? COL.green : COL.purple, lift = Math.max(0, 1 - Math.abs(f - i)) * 0.35;
        b.matrix = S3.translate(i * 1.5, 0, lift);
        b.color = shade(base, i <= cur ? 1 : 0.4); b.emi = i === cur ? 0.35 : 0;
        parts.labels[i].pos = [i * 1.5, 0, 0.95 + lift];
        parts.labels[i].el.classList.toggle("on", i === cur);
      });
      parts.packet.matrix = S3.translate(f * 1.5, 0, 0.62 + Math.sin(f * Math.PI) * 0.06);
      sc.set({ target: [f * 1.5, 0, 0.2], yaw: -22 + Math.sin(p * Math.PI) * 14 });
    }
  });

  // ---------- drift: the integrated position runs away from the real paddle ----------
  var A_B = 0.15 * 9.81, DIR = (function () { var d = [0.28, 1, 0.16], l = Math.hypot(d[0], d[1], d[2]); return [d[0] / l, d[1] / l, d[2] / l]; })();
  function driftPos(t) { var x = 0.5 * A_B * t * t; return [DIR[0] * x, DIR[1] * x, 0.1 + DIR[2] * x]; }
  story("drift", {
    build: function (sc) {
      sc.set({ yaw: 38, pitch: 28, dist: 3, target: [0, 0.3, 0.1], near: 0.02, far: 200 });
      sc.add(S3.grid(-3, 3, -1.5, 7.5, 0.5, 0, 0.012), { color: COL.cyan, alpha: 0.3, emi: 0.7 });
      var parts = {};
      parts.truth = sc.add(S3.box(-0.05, 0.05, -0.05, 0.05, 0.05, 0.15), { color: COL.green, emi: 0.3 });
      parts.reach = sc.add(S3.sphere(0.7, 32, 18), { color: COL.green, alpha: 0.22, emi: 0.5, matrix: S3.translate(0, 0, 0.1) });
      parts.est = sc.add(S3.sphere(0.07), { color: COL.cyan, emi: 0.5 });
      parts.trail = sc.add(S3.tube([[0, 0, 0.1], [0, 0, 0.11]], 0.015), { color: COL.cyan, emi: 0.6 });
      sc.label("real paddle", [0, 0, 0.32], "tag");
      sc.label("arm's reach, 0.7 m", [0.72, 0, 0.1], "tag dim");
      parts.estLabel = sc.label("IMU estimate", [0, 0, 0.3], "tag hot");
      return parts;
    },
    update: function (p, sc, parts) {
      var t = 3 * seg(p, 0.1, 0.86), x = 0.5 * A_B * t * t;
      $("#driftReadout").innerHTML = "t = " + t.toFixed(2) + " s<small>v = " + (A_B * t).toFixed(2) + " m/s</small><small>x = " + x.toFixed(2) + " m</small>";
      if (!sc) return;
      var q = driftPos(t), pts = [];
      for (var k = 0; k <= 40; k++) pts.push(driftPos(t * k / 40));
      parts.est.matrix = S3.translate(q[0], q[1], q[2]);
      parts.trail.visible = t > 0.05;
      if (t > 0.05) parts.trail.set(S3.tube(pts, 0.015, 8));
      parts.estLabel.pos = [q[0], q[1], q[2] + 0.2];
      sc.set({ target: [q[0] / 2, q[1] / 2, 0.15], dist: 2.6 + 1.25 * x, yaw: 38 + p * 18 });
    }
  });

  // ---------- strokes: recorded traces as a 3D waterfall, then DTW ----------
  var ORDER = ["forehand", "backhand", "smash", "dink"], SCOL = { forehand: COL.ball, backhand: COL.cyan, smash: COL.orange, dink: COL.purple };
  story("strokes", {
    build: function (sc) {
      sc.set({ yaw: -35, pitch: 22, dist: 8.5, target: [-0.8, 1.6, 0.9], near: 0.05, far: 200 });
      var parts = { ribbons: {}, labels: {} };
      sc.add(S3.grid(-4.5, 2.5, -0.5, 4, 0.5, 0, 0.01), { color: COL.cyan, alpha: 0.22, emi: 0.7 });
      parts.wallLabels = [];
      parts.walls = [500, 1000, 1500].map(function (g) {
        parts.wallLabels.push(sc.label(g + " °/s", [-4.6, 4, g / 500], "tag dim right"));
        return sc.add(S3.box(-4.5, 2.5, 3.98, 4.0, g / 500 - 0.006, g / 500 + 0.006), { color: COL.dim, emi: 0.6 });
      });
      parts.peak = sc.add(S3.box(-0.006, 0.006, -0.5, 4, 0, 3), { color: COL.grey, alpha: 0.4, emi: 0.5 });
      ORDER.forEach(function (k, i) {
        parts.ribbons[k] = sc.add(S3.ribbon([0, 1], [0, 0], 0, 0.1), { color: SCOL[k] });
        var tr = D.traces[k];
        parts.labels[k] = sc.label(k, [tr.t[tr.t.length - 1] / 100 + 0.35, i * 1.1, 0.1], "tag");
      });
      // DTW group: two recorded forehands, 20 points each.
      var a = D.dtw.a, b = D.dtw.b;
      function A(i) { return [i * 0.3 - 2.85, 0, 1.9 + a[i] / 600]; }
      function B(i) { return [i * 0.3 - 2.85, 0.9, b[i] / 600]; }
      var dot = S3.sphere(0.06, 12, 8);
      parts.dtw = [sc.add(S3.tube(a.map(function (v, i) { return A(i); }), 0.03), { color: COL.ball, emi: 0.3 }),
        sc.add(S3.tube(b.map(function (v, i) { return B(i); }), 0.03), { color: COL.cyan, emi: 0.3 })];
      a.forEach(function (v, i) { var q = A(i); parts.dtw.push(sc.add(dot, { color: COL.ball, emi: 0.3, matrix: S3.translate(q[0], q[1], q[2]) })); });
      b.forEach(function (v, i) { var q = B(i); parts.dtw.push(sc.add(dot, { color: COL.cyan, emi: 0.3, matrix: S3.translate(q[0], q[1], q[2]) })); });
      parts.links = sc.add(S3.tube([[0, 0, 0], [0, 0, 0.01]], 0.01), { color: COL.ball, alpha: 0.6, emi: 0.6 });
      parts.linkSegs = D.dtw.path.map(function (pr) { return [A(pr[0]), B(pr[1])]; });
      parts.dtwLabels = [sc.label("forehand A", [3.15, 0, 2.2], "tag"), sc.label("forehand B", [3.15, 0.9, 0.3], "tag")];
      return parts;
    },
    update: function (p, sc, parts) {
      var dtwOn = p >= 0.62, f = seg(p, 0, 0.6) * 4, cur = Math.min(3, Math.floor(f)), tr = D.traces[ORDER[cur]];
      var n = Math.round(seg(p, 0.66, 0.95) * D.dtw.path.length);
      $("#strokeReadout").innerHTML = dtwOn ? "warp links " + n + " / " + D.dtw.path.length + "<small>band |i − j| ≤ 6</small>"
        : ORDER[cur] + "<small>peak " + Math.round(Math.max.apply(null, tr.g)) + " °/s</small><small>" + tr.n + " recordings</small>";
      $("#dtwEq").classList.toggle("show", dtwOn);
      if (!sc) return;
      ORDER.forEach(function (k, i) {
        var r = parts.ribbons[k], t = D.traces[k], grow = i < cur ? 1 : i === cur ? ease(seg(f - i, 0, 0.8)) : 0;
        var m = Math.max(2, Math.round(t.t.length * grow));
        r.visible = !dtwOn && grow > 0;
        if (r.visible) r.set(S3.ribbon(t.t.slice(0, m).map(function (x) { return x / 100; }), t.g.slice(0, m).map(function (g) { return g / 500; }), i * 1.1 - 0.15, i * 1.1 + 0.15));
        r.color = shade(SCOL[k], i === cur ? 1 : 0.45); r.emi = i === cur ? 0.2 : 0;
        parts.labels[k].visible = !dtwOn && grow > 0;
      });
      parts.peak.visible = !dtwOn;
      parts.walls.forEach(function (o) { o.visible = !dtwOn; });
      parts.wallLabels.forEach(function (l) { l.visible = !dtwOn; });
      parts.dtw.forEach(function (o) { o.visible = dtwOn; });
      parts.dtwLabels.forEach(function (l) { l.visible = dtwOn; });
      parts.links.visible = dtwOn && n > 0;
      if (dtwOn && n > 0) parts.links.set(S3.merge(parts.linkSegs.slice(0, n).map(function (sgm) { return S3.tube(sgm, 0.012, 6); })));
      var k2 = ease(seg(p, 0.6, 0.68));
      sc.set({ yaw: lerp(-35 + seg(p, 0, 0.6) * 60, -12, k2), pitch: lerp(22, 14, k2), dist: lerp(8.5, 7.2, k2),
        target: lerp3([-0.8, 1.6, 0.9], [0, 0.45, 1.85], k2) });
    }
  });

  // ---------- gate: Dec 10 benchmark. A motion walks through the stroke check ----------
  // Thresholds and the close-call margin are from the firmware/config and PROMPT_LOG;
  // the twist and compact-stroke meter values are illustrative.
  function meter(id, value, max, fmt, state) {
    var el = $(id);
    el.style.setProperty("--fill", Math.min(100, value / max * 100).toFixed(1) + "%");
    $(".mv", el).textContent = fmt(value);
    el.classList.toggle("pass", state === "pass"); el.classList.toggle("fail", state === "fail");
    el.classList.toggle("dim", state === "dim");
  }
  story("gate", {
    update: function (p) {
      var deg = function (v) { return v.toFixed(0) + "°"; }, ms = function (v) { return v.toFixed(0) + " ms"; }, mg = function (v) { return v.toFixed(4); };
      var name, note, verdict, vcol, sub = "", sw = [0, "dim"], ac = [0, "dim"], mr = [0, "dim"], peakGone = p >= 0.64;
      if (p < 0.12) {
        name = "Ready pose"; note = "edge-on, head up, thin edge toward the screen"; verdict = "READY"; vcol = "#94a3b8"; sub = "press R to recenter";
      } else if (p < 0.3) {
        var t = ease(seg(p, 0.13, 0.26));
        name = "Wrist twist"; note = "fast spin about the handle, little sweep";
        sw = [5 * t, "fail"]; ac = [20 * t, "fail"];
        verdict = "NO HIT"; vcol = "#ff8a3d"; sub = "fails both checks";
      } else if (p < 0.48) {
        var u = ease(seg(p, 0.31, 0.44));
        name = "Compact forehand"; note = "short, but the blade really travels";
        sw = [18 * u, u > 0.67 ? "pass" : "fail"]; ac = [70 * u, u > 0.64 ? "pass" : "fail"];
        var ok = u > 0.67;
        verdict = ok ? "FOREHAND" : "…"; vcol = ok ? "#10b981" : "#94a3b8"; sub = ok ? "passes the stroke check" : "";
      } else if (p < 0.64) {
        var w = ease(seg(p, 0.49, 0.6));
        name = "Edge-on forehand"; note = "smash template scored almost as close";
        sw = [18, "pass"]; ac = [70, "pass"]; mr = [0.0066 * w, "fail"];
        verdict = "UNKNOWN"; vcol = "#ff8a3d"; sub = "margin 0.0066 < 0.015";
      } else if (p < 0.8) {
        name = "Same forehands, rescored"; note = "peak speed weight 0.05 → 0";
        verdict = "+1"; vcol = "#d9f24a"; sub = "forehand recovered";
      } else {
        name = "10 recorded checks"; note = "2 per stroke, 4 forehands";
        verdict = "0"; vcol = "#10b981"; sub = "extra hits";
      }
      meter("#mSweep", sw[0], 24, deg, sw[1]);
      meter("#mAccel", ac[0], 90, ms, ac[1]);
      meter("#mMargin", mr[0], 0.03, mg, mr[1]);
      $("#gateName").textContent = name; $("#gateNote").textContent = note;
      var v = $("#gateVerdict"); v.innerHTML = verdict + (sub ? "<small>" + sub + "</small>" : ""); v.style.color = vcol;
      $("#gateWeights").classList.toggle("dim", p < 0.64);
      $("#wPeak").classList.toggle("gone", peakGone);
      $("#wPeak b").textContent = peakGone ? "0" : "0.05";
      // Results grid fills one dot at a time.
      var dots = $$("#gateTrials i"), shown = Math.round(seg(p, 0.8, 0.95) * dots.length), hits = 0;
      dots.forEach(function (d, i) {
        var on = i < shown, good = d.dataset.ok === "1";
        d.className = on ? (good ? "ok" : "miss") : "";
        if (on && good) hits++;
      });
      $("#gateTrials").classList.toggle("dim", p < 0.8);
      $("#gateSum").innerHTML = hits + " / " + dots.length + "<small>recognised · no extra hits</small>";
    }
  });

  // ---------- timing: the ball rides along the hit window ----------
  var ZONES = [[-750, -610, 0.06, COL.grey], [-610, -200, 0.35, COL.orange], [-200, -45, 0.65, COL.cyan],
    [-45, 45, 1.05, COL.ball], [45, 200, 0.65, COL.cyan], [200, 560, 0.35, COL.orange], [560, 700, 0.06, COL.grey]];
  function zoneAt(ms) { for (var i = 0; i < ZONES.length; i++) if (ms <= ZONES[i][1]) return ZONES[i]; return ZONES[ZONES.length - 1]; }
  story("timing", {
    build: function (sc) {
      sc.set({ yaw: -18, pitch: 24, dist: 12, target: [0, 0, 0.4], near: 0.05, far: 300 });
      var parts = {};
      ZONES.forEach(function (z) { sc.add(S3.box(z[0] / 100, z[1] / 100, -0.6, 0.6, 0, z[2]), { color: z[3], emi: 0.12 }); });
      sc.add(S3.grid(-8, 7.5, -2, 2, 0.5, -0.01, 0.01), { color: COL.cyan, alpha: 0.2, emi: 0.7 });
      [-610, -200, 0, 200, 560].forEach(function (ms) { sc.label((ms > 0 ? "+" : "") + ms + " ms", [ms / 100, -0.95, 0], "tag dim"); });
      sc.label("±45 ms", [0, 0, 1.55], "tag");
      parts.ball = sc.add(S3.sphere(0.28), { color: [1, 1, 1], emi: 0.35 });
      return parts;
    },
    update: function (p, sc, parts) {
      var ms = Math.round(lerp(-750, 700, seg(p, 0.05, 0.95))), a = Math.abs(ms), label, color;
      if (ms < -610 || ms > 560) { label = "NO HIT"; color = "#94a3b8"; }
      else if (a <= 45) { label = "PERFECT"; color = "#d9f24a"; }
      else if (a <= 200) { label = "GOOD"; color = "#00d4ff"; }
      else { label = ms < 0 ? "EARLY" : "LATE"; color = "#ff8a3d"; }
      var g = $("#timingGrade"); g.textContent = label; g.style.color = color;
      $("#timingReadout").innerHTML = "e = " + (ms > 0 ? "+" : "") + ms + " ms";
      if (!sc) return;
      parts.ball.matrix = S3.translate(ms / 100, 0, zoneAt(ms)[2] + 0.28);
      sc.set({ target: [ms / 200, 0, 0.4] });
    }
  });

  // ---------- paddle story: scroll moves the camera and the lid ----------
  story("paddle3d", {
    build: function (sc) {
      sc.set({ near: 2, far: 5000, fit: 1.3 });
      return paddleParts(sc);
    },
    update: function (p, sc, parts) {
      if (!sc) return;
      var span = M.paddle.max[1], s = M.stack, c = [0, span / 2, M.size.height / 2];
      var handle = [0, (s.y0 + s.y1) / 2, M.size.height / 2], head = [0, span - 55, M.size.height / 2];
      var keys = [
        { at: 0.00, yaw: -40, pitch: 30, dist: 1.35, lid: 0, t: c }, { at: 0.16, yaw: 10, pitch: 26, dist: 1.25, lid: 0, t: c },
        { at: 0.30, yaw: 62, pitch: 18, dist: 0.8, lid: 0, t: handle }, { at: 0.46, yaw: 78, pitch: 20, dist: 0.9, lid: 90, t: handle },
        { at: 0.62, yaw: 25, pitch: 55, dist: 0.95, lid: 90, t: handle }, { at: 0.80, yaw: 165, pitch: 58, dist: 0.95, lid: 20, t: head },
        { at: 1.00, yaw: 215, pitch: 30, dist: 1.35, lid: 0, t: c }];
      var i = 0;
      while (i < keys.length - 2 && p > keys[i + 1].at) i++;
      var A = keys[i], B = keys[i + 1], u = ease(seg(p, A.at, B.at));
      parts.lid.matrix = hinge(lerp(A.lid, B.lid, u));
      sc.set({ yaw: lerp(A.yaw, B.yaw, u), pitch: lerp(A.pitch, B.pitch, u), dist: lerp(A.dist, B.dist, u) * span, target: lerp3(A.t, B.t, u) });
    }
  });

  // ---------- results: pillars rise and count ----------
  var PILLARS = [[199.66, 2, " Hz", "paddle 1 sampling", 3 * 199.66 / 200, COL.cyan], [200.38, 2, " Hz", "paddle 2 sampling", 3 * 200.38 / 200, COL.cyan],
    [0, 0, "", "I²C errors", 0.03, COL.green], [0, 0, "", "game overruns", 0.03, COL.green],
    [104, 0, "", "tests passing", 2.4, COL.ball], [33, 0, "", "templates", 1.4, COL.purple]];
  story("numbers", {
    build: function (sc) {
      sc.set({ yaw: -25, pitch: 20, dist: 13, target: [0, 0, 1.3], near: 0.05, far: 300, fit: 1.6 });
      var parts = { cols: [], labels: [] }, unit = S3.box(-0.45, 0.45, -0.45, 0.45, 0, 1);
      sc.add(S3.grid(-6.5, 6.5, -2, 2, 0.5, -0.01, 0.01), { color: COL.cyan, alpha: 0.2, emi: 0.7 });
      sc.add(S3.box(-5.8, -2.2, -0.8, 0.8, 2.995, 3.005), { color: COL.ball, alpha: 0.18, emi: 0.6 });
      sc.label("200 Hz target", [-4, -0.8, 3.2], "tag dim");
      PILLARS.forEach(function (pl, i) {
        var x = -5 + i * 2;
        parts.cols.push(sc.add(unit, { color: pl[5], emi: 0.15, matrix: S3.scale(1, 1, 0.001) }));
        parts.labels.push(sc.label("", [x, 0, 0.3], "tag big"));
      });
      return parts;
    },
    update: function (p, sc, parts) {
      if (!sc) return;
      PILLARS.forEach(function (pl, i) {
        var a = 0.04 + i * 0.13, t = ease(seg(p, a, a + 0.12)), x = -5 + i * 2, h = Math.max(0.001, pl[4] * t);
        parts.cols[i].matrix = S3.chain(S3.translate(x, 0, 0), S3.scale(1, 1, h));
        parts.labels[i].pos = [x, 0, h + 0.35];
        parts.labels[i].visible = t > 0;
        parts.labels[i].el.innerHTML = (pl[0] * t).toFixed(pl[1]) + pl[2] + "<small>" + pl[3] + "</small>";
      });
      sc.set({ yaw: -25 + p * 40 });
    }
  });

  // ---------- free viewer ----------
  story("model", {
    interactive: true,
    build: function (sc) {
      var span = M.paddle.max[1], c = [0, span / 2, M.size.height / 2], parts = paddleParts(sc);
      function home() { sc.set({ yaw: -35, pitch: 32, dist: 1.45 * span, target: c.slice() }); }
      sc.set({ near: 2, far: 5000, fit: 1.3 });
      sc.zoomLimits = [0.35 * span, 4 * span];
      home();
      sc.onReset = home;
      var lid = $("#lidRange"), out = $("#lidOut"), stack = $("#stackToggle");
      function setLid(v) { lid.value = v; out.textContent = v + "°"; parts.lid.matrix = hinge(+v); sc.request(); }
      parts.stack.visible = stack.checked;
      setLid(lid.value);
      lid.oninput = function () { setLid(lid.value); };
      stack.onchange = function () { parts.stack.visible = stack.checked; sc.request(); };
      $("#vReset").onclick = function () { home(); setLid(0); };
      $("#vTop").onclick = function () { sc.set({ yaw: 0, pitch: 85, dist: 1.4 * span }); };
      $("#vSide").onclick = function () { sc.set({ yaw: 90, pitch: 4, dist: 1.4 * span }); };
      $("#vOpen").onclick = function () {
        setLid(90); sc.set({ yaw: 55, pitch: 35, dist: 0.75 * span, target: [0, (M.stack.y0 + M.stack.y1) / 2, M.size.height / 2] });
      };
      return parts;
    }
  });

  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll);
  tick();
})();
