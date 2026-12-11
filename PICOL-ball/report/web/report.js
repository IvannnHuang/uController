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
    { name: "a forehand", axis: "z", a0: -35, a1: 70, end: [380, -1900, -213], bump: 420 },
    { name: "a backhand", axis: "z", a0: 35, a1: -70, end: [-380, -1900, -213], bump: 420 },
    { name: "a smash", axis: "x", a0: -45, a1: 85, end: [140, -1250, -213], bump: 40 },
    { name: "a dink", axis: "x", a0: -14, a1: 18, end: [0, -1100, -213], bump: 260 }];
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

  // ---------- pipeline: 2D block diagram; scroll walks one sample through it ----------
  var SVGNS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent, text) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function along(pts, t) {
    var lens = [], total = 0, i;
    for (i = 1; i < pts.length; i++) { var l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); lens.push(l); total += l; }
    var d = clamp(t, 0, 1) * total;
    for (i = 0; i < lens.length; i++) {
      if (d <= lens[i] || i === lens.length - 1) { var u = lens[i] ? d / lens[i] : 0; return lerp3(pts[i].concat(0), pts[i + 1].concat(0), clamp(u, 0, 1)); }
      d -= lens[i];
    }
  }
  function phase(p, s) {
    var ats = s.pills.map(function (li) { return parseFloat(li.dataset.at); }), cur = 0;
    ats.forEach(function (a, i) { if (p >= a) cur = i; });
    return { cur: cur, frac: seg(p, ats[cur], cur + 1 < ats.length ? ats[cur + 1] : 1) };
  }
  var FLOW_NODES = [
    ["Sense", "MPU-6050 · 200 Hz", "pico", "Accelerometer and gyro, read 200 times a second over I²C."],
    ["Fuse", "orientation", "pico", "The gyro tracks rotation every 5 ms; gravity corrects tilt while the paddle is calm."],
    ["Detect", "forward swing", "pico", "Opens at 150 °/s, needs a 250 °/s peak, closes at half the peak. Small waggles are ignored."],
    ["Hit", "timing · force", "pico", "Timing against the ball picks the grade, force sets the pace, and direction picks forehand, backhand, smash or dink."],
    ["Play", "physics · rules · CPU", "pico", "Ball flight, bounces, net, outs, CPU players and score, 100 times a second."],
    ["Render", "court · crowd · sound", "pc", "20 snapshots a second arrive over USB. The PC draws the court, crowd and players and plays the hit sounds."],
    ["Two paddles", "swing relay", "pc", "Paddle 2's swings are relayed to paddle 1, which runs the shared match: versus or 2v2."],
    ["Style label", "DTW templates", "pico", "Each swing is still compared with recorded templates, but only to name its style. It never blocks a hit."],
    ["Motion Lab", "record · validate", "pc", "Record and check labelled swings; they become the templates in the next firmware build."]];
  var FLOW_LAYOUTS = {
    wide: { vb: [1000, 500], r: 9, lanes: [[10, 10, 980, 290, "Pico W · inside the paddle"], [10, 320, 980, 170, "PC · next to the screen"]],
      nodes: [[20, 56, 150, 84], [216, 56, 150, 84], [412, 56, 150, 84], [608, 56, 150, 84], [804, 56, 150, 84],
        [804, 372, 150, 84], [608, 372, 150, 84], [314, 196, 150, 74], [216, 372, 150, 84]],
      edges: [[[170, 98], [216, 98]], [[366, 98], [412, 98]], [[562, 98], [608, 98]], [[758, 98], [804, 98]],
        [[879, 140], [879, 372]], [[487, 140], [487, 168], [430, 168], [430, 196]], [[683, 372], [683, 140]], [[340, 372], [340, 270]]],
      labels: [[4, 889, 262, "USB · 20 / s"], [6, 693, 262, "relay"], [7, 350, 330, "templates"]] },
    tall: { vb: [400, 800], r: 7, lanes: [[6, 6, 388, 500, "Pico W · inside the paddle"], [6, 520, 388, 274, "PC · next to the screen"]],
      nodes: [[20, 44, 180, 70], [20, 134, 180, 70], [20, 224, 180, 70], [20, 314, 180, 70], [20, 404, 180, 70],
        [20, 566, 180, 70], [214, 566, 172, 70], [214, 224, 172, 70], [214, 680, 172, 70]],
      edges: [[[110, 114], [110, 134]], [[110, 204], [110, 224]], [[110, 294], [110, 314]], [[110, 384], [110, 404]],
        [[110, 474], [110, 566]], [[200, 259], [214, 259]], [[214, 601], [207, 601], [207, 349], [200, 349]], [[386, 715], [392, 715], [392, 259], [386, 259]]],
      labels: [[4, 118, 528, "USB"]] }
  };
  function buildFlow(box, name) {
    var L = FLOW_LAYOUTS[name], parts = { name: name, L: L, nodes: [], edges: [] };
    box.innerHTML = "";
    var svg = el("svg", { viewBox: "0 0 " + L.vb[0] + " " + L.vb[1], "class": "flow-svg " + name }, box);
    var defs = el("defs", {}, svg);
    ["fa", "fa-on"].forEach(function (id) {
      var m = el("marker", { id: id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" }, defs);
      el("path", { d: "M0 0 L10 5 L0 10 z", "class": id }, m);
    });
    L.lanes.forEach(function (ln) {
      el("rect", { x: ln[0], y: ln[1], width: ln[2], height: ln[3], rx: 14, "class": "lane" }, svg);
      el("text", { x: ln[0] + 14, y: ln[1] + 24, "class": "lane-t" }, svg, ln[4]);
    });
    L.edges.forEach(function (pts, i) {
      parts.edges.push(el("path", { d: "M" + pts.map(function (q) { return q.join(" "); }).join(" L"), "class": "edge" + (i === 5 || i === 7 ? " dash" : ""), "marker-end": "url(#fa)" }, svg));
    });
    (L.labels || []).forEach(function (lb) { el("text", { x: lb[1], y: lb[2], "class": "edge-t" }, svg, lb[3]); });
    L.nodes.forEach(function (b, i) {
      var n = FLOW_NODES[i], g = el("g", { "class": "fn " + n[2] }, svg);
      el("rect", { x: b[0], y: b[1], width: b[2], height: b[3], rx: 12 }, g);
      el("text", { x: b[0] + b[2] / 2, y: b[1] + b[3] / 2 - 4, "class": "fn-t" }, g, n[0]);
      el("text", { x: b[0] + b[2] / 2, y: b[1] + b[3] / 2 + (name === "tall" ? 16 : 20), "class": "fn-s" }, g, n[1]);
      parts.nodes.push(g);
    });
    parts.packet = el("circle", { r: L.r, "class": "packet" }, svg);
    box.dataset.layout = name;
    return parts;
  }
  var flow = null;
  story("pipeline", {
    update: function (p, sc, parts, s) {
      var box = $("#flow"), name = box.clientWidth < 620 ? "tall" : "wide";
      if (!flow || box.dataset.layout !== name) flow = buildFlow(box, name);
      var ph = phase(p, s), cur = ph.cur, f = ph.frac, L = flow.L, n = FLOW_NODES[cur];
      flow.nodes.forEach(function (g, i) { g.setAttribute("class", "fn " + FLOW_NODES[i][2] + (i === cur ? " on" : i < cur ? " done" : "")); });
      var lit = [cur > 0 || f > 0.5, cur > 1 || (cur === 1 && f > 0.5), cur > 2 || (cur === 2 && f > 0.5), cur > 3 || (cur === 3 && f > 0.5),
        cur > 4 || (cur === 4 && f > 0.5), cur >= 7, cur >= 6, cur >= 8];
      flow.edges.forEach(function (e, i) {
        e.setAttribute("class", "edge" + (i === 5 || i === 7 ? " dash" : "") + (lit[i] ? " lit" : ""));
        e.setAttribute("marker-end", lit[i] ? "url(#fa-on)" : "url(#fa)");
      });
      // The packet is drawn only while it travels an edge; the lit node shows where it rests.
      var edge = cur <= 4 ? cur : cur === 6 ? 6 : cur === 7 ? 5 : cur === 8 ? 7 : -1;
      var t = cur <= 4 ? (f - 0.5) / 0.5 : seg(f, 0.1, 0.8), moving = edge >= 0 && t > 0 && t < 1;
      flow.packet.style.opacity = moving ? 1 : 0;
      if (moving) { var at = along(L.edges[edge], ease(t)); flow.packet.setAttribute("cx", at[0].toFixed(1)); flow.packet.setAttribute("cy", at[1].toFixed(1)); }
      $("#pipeCard").innerHTML = "<span class='where " + n[2] + "'>" + (n[2] === "pico" ? "Pico W" : "PC") + "</span><b>" + n[0] + "</b>" + n[3];
    }
  });

  // ---------- rally: one simulated point, stepped by scroll ----------
  // Physics is a port of firmware/sdk/game.cpp ball_step / solve_launch with desktop/config.py values.
  var RC = { G: 9.81 * 0.7 * 0.7, R: 0.037, REST: 0.62, FRIC: 0.85, DT: 1 / 240, NET_SIDE: 0.914, NET_MID: 0.864,
    W: 6.10, HALF_L: 6.705, KITCHEN: 2.13, CZ: 0.9, PLAYER_Y: -6.2, AI_Y: 6.0, PADDLE_V: 5.0, AI_V: 3.6 };
  function rSolve(pos, target, apex) {
    apex = Math.max(apex, pos[2] + 0.05);
    var vz = Math.sqrt(2 * RC.G * (apex - pos[2])), flight = vz / RC.G + Math.sqrt(2 * Math.max(0, apex - RC.R) / RC.G);
    return [(target[0] - pos[0]) / flight, (target[1] - pos[1]) / flight, vz];
  }
  function rNet(x) { return RC.NET_MID + (RC.NET_SIDE - RC.NET_MID) * Math.min(1, Math.abs(x) / (RC.W / 2)); }
  // Fly a ball until it falls through contact height after one bounce; returns samples and events.
  function rFly(pos, vel, t0, path) {
    var p = pos.slice(), v = vel.slice(), t = t0, bounced = null, net = null;
    for (var i = 0; i < 2400; i++) {
      path.push({ t: t, p: p.slice() });
      v[2] -= RC.G * RC.DT;
      var n = [p[0] + v[0] * RC.DT, p[1] + v[1] * RC.DT, p[2] + v[2] * RC.DT];
      if ((p[1] < 0) !== (n[1] < 0) && !net) { var f = Math.abs(p[1]) / Math.abs(n[1] - p[1]); net = { t: t, z: p[2] + (n[2] - p[2]) * f, x: p[0] }; }
      if (n[2] < RC.R && v[2] < 0) { n[2] = RC.R; v = [v[0] * RC.FRIC, v[1] * RC.FRIC, -v[2] * RC.REST]; if (!bounced) bounced = { t: t + RC.DT, p: n.slice() }; }
      p = n; t += RC.DT;
      if (bounced && v[2] <= 0 && p[2] <= RC.CZ) { path.push({ t: t, p: p.slice() }); return { end: t, at: p, bounce: bounced, net: net }; }
    }
    return { end: t, at: p, bounce: bounced, net: net };
  }
  function rToward(a, b, step) { return Math.abs(b - a) <= step ? b : a + (b > a ? step : -step); }
  var RALLY = (function () {
    var path = [], cpuAt = [0.8, RC.AI_Y, RC.CZ];
    var s1 = rFly(cpuAt, rSolve(cpuAt, [-0.9, -3.2], 2.0), 0, path);           // CPU shot to you
    var hit = s1.at.slice(), n1 = path.length;
    var s2 = rFly(hit, rSolve(hit, [1.7, 3.0], 2.3), s1.end, path);            // your return
    // Paddle and CPU move toward their predicted contact points, per axis, like toward() in game.cpp.
    var pad = [0, RC.PLAYER_Y], cpu = [0.8, RC.AI_Y], padAt = [], cpuAt2 = [];
    var padGoal = [hit[0], hit[1] - 0.06];
    path.forEach(function (s) {
      var home = s.t > s1.end + 0.25;
      var g = home ? [pad[0] * 0.98, RC.PLAYER_Y] : padGoal, step = RC.PADDLE_V * RC.DT;
      pad = [rToward(pad[0], g[0], step), rToward(pad[1], g[1], step)];
      var cg = s.t >= s1.end ? [s2.at[0], s2.at[1]] : [0.8, RC.AI_Y];
      cpu = [rToward(cpu[0], cg[0], RC.AI_V * RC.DT), rToward(cpu[1], cg[1], RC.AI_V * RC.DT)];
      padAt.push(pad.slice()); cpuAt2.push(cpu.slice());
    });
    return { path: path, n1: n1, s1: s1, s2: s2, hit: hit, pad: padAt, cpu: cpuAt2 };
  })();
  function rIndex(t) {
    var P = RALLY.path, lo = 0, hi = P.length - 1;
    while (lo < hi) { var m = (lo + hi + 1) >> 1; if (P[m].t <= t) lo = m; else hi = m - 1; }
    return lo;
  }
  var RSTEPS = [
    { k: ["imu", "fuse", "physics", "send", "recv", "draw"], c: [0, 1, 2], title: "One loop, three clocks",
      code: "if (now >= game_at + 1000000 / C::DEVICE_GAME_HZ) {\n    uint64_t start = time_us_64();\n    float dt = (now - game_at) / 1e6f;\n    if (dt > .02f)\n        ++game_overruns;\n    game_at = now;",
      file: "firmware/sdk/main.cpp · main loop (sensor read at 200 Hz, game at 100 Hz)" },
    { k: ["cpu", "physics"], c: [1], title: "CPU aims its shot",
      code: "target = {x, uniform(-7.4f, -4), 0};\napex = uniform(1.6f, 2.6f);\n...\nVec solve_launch(Vec pos, Vec target, float apex, float gravity) {\n    apex = std::max(apex, pos.z + .05f);\n    float vz = std::sqrt(2 * gravity * (apex - pos.z));",
      file: "firmware/sdk/game.cpp · Game::ai_shot, solve_launch" },
    { k: ["predict"], c: [1], title: "Predict the contact point",
      code: "while (time < C::CONTACT_PREDICTION_S) {\n    Vec previous = ball.pos;\n    Collision event = ball_step(ball, C::PHYSICS_DT);\n    time += C::PHYSICS_DT;\n    ...\n    if (bounced && (time >= latest_ideal || (ball.vel.z <= 0 &&\n                    ball.pos.z <= C::CONTACT_Z) || ...))\n        return {true, time, ball.pos};",
      file: "firmware/sdk/game.cpp · plan_contact" },
    { k: ["move", "physics"], c: [1], title: "Slide the paddle there",
      code: "goal = (follow ? ball.pos : contact.pos) -\n       Vec{0, C::BALL_R + C::PADDLE_DRAW_HALF_DEPTH, 0};\n...\nfloat step = flash > C::CONTACT_RECOVERY_S ? 0 : speed * dt;\npaddle = {toward(paddle.x, goal.x, step), toward(paddle.y, goal.y, step),\n          toward(paddle.z, goal.z, step)};",
      file: "firmware/sdk/game.cpp · Game::move_paddle" },
    { k: ["physics", "rules", "move"], c: [1], title: "Gravity and the net",
      code: "if (!ball.rolling)\n    vel.z -= ball.gravity * dt;\nVec next = pos + vel * dt;\nif ((pos.y < 0) != (next.y < 0) && std::fabs(pos.x) < C::NET_POST_X) {\n    ...\n    if (z - C::BALL_R < net_height(x)) {\n        event.net = true;",
      file: "firmware/sdk/game.cpp · ball_step" },
    { k: ["physics", "rules"], c: [1], title: "Bounce",
      code: "if (next.z < C::BALL_R && vel.z < 0) {\n    next.z = C::BALL_R;\n    event.bounce = true;\n    event.position = next;\n    vel.z = -vel.z * C::RESTITUTION;\n    vel.x *= C::BOUNCE_FRICTION;\n    vel.y *= C::BOUNCE_FRICTION;",
      file: "firmware/sdk/game.cpp · ball_step" },
    { k: ["imu", "fuse", "detect"], c: [0], title: "Find the forward swing",
      code: "if (!track.active) {\n    if (now < swing_refractory || magnitude < C::SWING_START_DPS)\n        return {};\n    ...\nif (magnitude > track.peak) {\n    track.peak = magnitude;\n    track.peak_time = now;\n...\nif (magnitude >= track.peak * C::SWING_END_FRACTION &&\n    now - track.start < C::SWING_MAX_S)\n    return {};",
      file: "firmware/sdk/motion.cpp · Motion::detect" },
    { k: ["rules", "physics"], c: [1], title: "Grade the timing, launch the return",
      code: "for (int i = 0; i < buffered; ++i) {\n    float offset = buffer[i].time - target;\n    if (offset >= -early_limit() && offset <= late_limit() &&\n        buffer[i].peak >= strongest * C::SWING_PREFER_RATIO)\n        pick = i;\n}\n...\npending = buffer[pick];\nerror = offset;",
      file: "firmware/sdk/game.cpp · Game::choose" },
    { k: ["send", "recv", "interp", "draw", "sound"], c: [2], title: "Draw it on the PC (Python)",
      code: "display_now = now + host - last_received - C.DEVICE_INTERPOLATION_S\nfraction = (display_now - previous_now) / max(.001, now - previous_now)\nrenderer.draw(interpolate(previous_match, match, fraction),\n              paddle, display_now, debug)",
      file: "desktop/device.py · _run_display (sounds: desktop/audio.py)" },
    { k: ["cpu", "predict", "move", "physics"], c: [1], title: "The CPU does the same",
      code: "ai_goal = contact.pos;\nif (ai_miss)\n    ai_goal.x += std::copysign(C::AI_REACH * 1.6f,\n                               ai_goal.x == 0 ? 1.0f : ai_goal.x);\n...\nai.x = toward(ai.x, ai_goal.x, C::AI_SPEED * dt);\nai.y = toward(ai.y, ai_goal.y, C::AI_SPEED * dt);",
      file: "firmware/sdk/game.cpp · Game::move_cpu" }];
  // Simulated-time range [from, to] covered by each step.
  function rTimes() {
    var b = RALLY.s1.bounce.t, c = RALLY.s1.end, e = RALLY.s2.end;
    return [[0, 0], [0, 0], [0, 0], [0, 0.45 * b], [0.45 * b, b - 0.03], [b - 0.03, b + 0.12], [b + 0.12, c],
      [c, c + 0.35], [c + 0.35, c + 0.75], [c + 0.75, e]];
  }
  function SXr(y) { return 500 + y * 62; } function SZr(z) { return 250 - z * 62; } function TYr(x) { return 410 + x * 32; }
  var rv = null;
  function buildRally(box) {
    box.innerHTML = "";
    var svg = el("svg", { viewBox: "0 0 1000 540", "class": "rally-svg" }, box), o = {};
    el("text", { x: 24, y: 28, "class": "rv-t" }, svg, "SIDE VIEW · height");
    el("text", { x: 24, y: 292, "class": "rv-t" }, svg, "TOP VIEW · where on court");
    // side view
    el("line", { x1: 20, y1: 250, x2: 980, y2: 250, "class": "ground" }, svg);
    [-RC.HALF_L, -RC.KITCHEN, RC.KITCHEN, RC.HALF_L].forEach(function (y) { el("line", { x1: SXr(y), y1: 250, x2: SXr(y), y2: 258, "class": "tick" }, svg); });
    o.netS = el("rect", { x: SXr(0) - 2.5, y: SZr(RC.NET_SIDE), width: 5, height: RC.NET_SIDE * 62, "class": "rnet" }, svg);
    el("text", { x: SXr(-5.6), y: 272, "class": "rv-l" }, svg, "your side");
    el("text", { x: SXr(5.6), y: 272, "class": "rv-l" }, svg, "CPU side");
    // top view
    el("rect", { x: SXr(-RC.HALF_L), y: TYr(-RC.W / 2), width: SXr(RC.HALF_L) - SXr(-RC.HALF_L), height: TYr(RC.W / 2) - TYr(-RC.W / 2), "class": "tcourt" }, svg);
    el("rect", { x: SXr(-RC.KITCHEN), y: TYr(-RC.W / 2), width: SXr(RC.KITCHEN) - SXr(-RC.KITCHEN), height: TYr(RC.W / 2) - TYr(-RC.W / 2), "class": "tkitchen" }, svg);
    el("path", { d: "M" + SXr(-RC.HALF_L) + " 410 H" + SXr(-RC.KITCHEN) + " M" + SXr(RC.KITCHEN) + " 410 H" + SXr(RC.HALF_L), "class": "tline" }, svg);
    o.netT = el("line", { x1: SXr(0), y1: TYr(-RC.W / 2) - 8, x2: SXr(0), y2: TYr(RC.W / 2) + 8, "class": "tnet" }, svg);
    // predicted paths, trails, markers
    function pts(a, b) { return RALLY.path.slice(a, b).map(function (s) { return s.p; }); }
    function line(list, side) { return list.map(function (q) { return SXr(q[1]).toFixed(1) + "," + (side ? SZr(q[2]) : TYr(q[0])).toFixed(1); }).join(" "); }
    var b1 = rIndex(RALLY.s1.bounce.t), n1 = RALLY.n1;
    o.g1 = [el("polyline", { points: line(pts(0, b1 + 1), 1), "class": "ghost" }, svg), el("polyline", { points: line(pts(0, b1 + 1), 0), "class": "ghost" }, svg)];
    o.g2 = [el("polyline", { points: line(pts(b1, n1), 1), "class": "ghost" }, svg), el("polyline", { points: line(pts(b1, n1), 0), "class": "ghost" }, svg)];
    o.g3 = [el("polyline", { points: line(pts(n1, RALLY.path.length), 1), "class": "ghost" }, svg), el("polyline", { points: line(pts(n1, RALLY.path.length), 0), "class": "ghost" }, svg)];
    o.trail = [el("polyline", { "class": "rtrail" }, svg), el("polyline", { "class": "rtrail" }, svg)];
    o.snaps = el("g", { "class": "snaps" }, svg);
    function mark(q, cls, label) {
      var g = el("g", { "class": "mark " + cls }, svg);
      [[SXr(q[1]), SZr(q[2])], [SXr(q[1]), TYr(q[0])]].forEach(function (c) {
        el("path", { d: "M" + (c[0] - 7) + " " + (c[1] - 7) + " l14 14 M" + (c[0] + 7) + " " + (c[1] - 7) + " l-14 14", "class": "x" }, g);
      });
      el("text", { x: SXr(q[1]), y: SZr(q[2]) - 14, "class": "mark-t" }, g, label);
      return g;
    }
    o.m1 = mark(RALLY.hit, "", "predicted contact");
    o.m2 = mark(RALLY.s2.at, "cpu", "CPU's contact");
    var bp = RALLY.s1.bounce.p;
    o.burst = el("g", { "class": "burst" }, svg);
    el("circle", { cx: SXr(bp[1]), cy: 250, r: 16 }, o.burst);
    el("text", { x: SXr(bp[1]), y: 236, "class": "mark-t" }, o.burst, "vz × 0.62 · vxy × 0.85");
    o.netT2 = el("text", { x: SXr(0) + 8, y: SZr(RC.NET_SIDE) - 8, "class": "mark-t start" }, svg, "");
    // players
    o.padS = el("rect", { width: 7, height: 30, rx: 3, "class": "rpad" }, svg);
    o.padT = el("rect", { width: 9, height: 22, rx: 3, "class": "rpad" }, svg);
    o.cpuS = el("rect", { width: 7, height: 30, rx: 3, "class": "rcpu" }, svg);
    o.cpuT = el("circle", { r: 9, "class": "rcpu" }, svg);
    // ball (PC's late copy first, so the real ball draws on top)
    o.lateS = el("circle", { r: 7, "class": "rlate" }, svg); o.lateT = el("circle", { r: 6, "class": "rlate" }, svg);
    o.lateL = el("text", { "class": "mark-t late" }, svg, "PC draws here (50 ms late)");
    o.shadow = el("ellipse", { rx: 7, ry: 2.5, cy: 251, "class": "rshadow" }, svg);
    o.ballS = el("circle", { r: 7, "class": "rball" }, svg); o.ballT = el("circle", { r: 6, "class": "rball" }, svg);
    o.vel = el("line", { "class": "vec" }, svg); o.grav = el("line", { "class": "vec g" }, svg);
    o.gravL = el("text", { "class": "mark-t start" }, svg, "g");
    // swing inset (step 7)
    o.inset = el("g", { "class": "inset", transform: "translate(625 -6)" }, svg);
    el("rect", { x: 30, y: 40, width: 300, height: 150, rx: 10, "class": "inset-bg" }, o.inset);
    el("text", { x: 42, y: 58, "class": "rv-t" }, o.inset, "GYRO · turn speed");
    var th = function (d) { return 178 - d / 1000 * 110; };
    el("line", { x1: 40, y1: th(150), x2: 320, y2: th(150), "class": "ith" }, o.inset);
    el("text", { x: 318, y: th(150) - 4, "class": "itx end" }, o.inset, "opens 150 °/s");
    el("line", { x1: 40, y1: th(250), x2: 320, y2: th(250), "class": "ith hi" }, o.inset);
    el("text", { x: 318, y: th(250) - 4, "class": "itx end" }, o.inset, "needs 250 °/s");
    o.icurve = el("polyline", { "class": "icurve" }, o.inset);
    o.ipeak = el("circle", { r: 5, "class": "ipeak" }, o.inset);
    o.ievent = el("text", { x: 42, y: 76, "class": "itx ev" }, o.inset, "");
    o.th = th;
    o.readout = el("text", { x: 976, y: 28, "class": "rv-r" }, svg, "");
    return o;
  }
  // Synthetic gyro curve around contact: takeaway, then the forward swing peaking 120 ms early.
  function rGyro(dt) { return 20 + 430 * Math.exp(-Math.pow((dt + 0.37) / 0.06, 2)) + 700 * Math.exp(-Math.pow((dt + 0.07) / 0.05, 2)); }
  story("rally", {
    update: function (p, sc, parts, s) {
      if (!rv) rv = buildRally($("#rcourt"));
      var ph = phase(p, s), cur = ph.cur, T = rTimes()[cur], t = lerp(T[0], T[1], ph.frac), st = RSTEPS[cur];
      var i = rIndex(t), b = RALLY.path[i].p, P = RALLY.path, c = RALLY.s1.end;
      function show(e, on) { (e.length ? e : [e]).forEach(function (x) { x.style.opacity = on ? 1 : 0; }); }
      show(rv.g1, cur >= 1 && cur <= 4); show(rv.g2, cur >= 2 && cur <= 6); show(rv.g3, cur >= 7);
      show(rv.m1, cur >= 2 && cur <= 7); show(rv.m2, cur >= 9);
      show(rv.burst, cur === 5);
      // ball, its shadow and trail
      rv.ballS.setAttribute("cx", SXr(b[1])); rv.ballS.setAttribute("cy", SZr(b[2]));
      rv.ballT.setAttribute("cx", SXr(b[1])); rv.ballT.setAttribute("cy", TYr(b[0]));
      rv.shadow.setAttribute("cx", SXr(b[1]));
      var from = t >= c ? RALLY.n1 : 0, tr = P.slice(from, i + 1).map(function (q) { return q.p; });
      rv.trail[0].setAttribute("points", tr.map(function (q) { return SXr(q[1]).toFixed(1) + "," + SZr(q[2]).toFixed(1); }).join(" "));
      rv.trail[1].setAttribute("points", tr.map(function (q) { return SXr(q[1]).toFixed(1) + "," + TYr(q[0]).toFixed(1); }).join(" "));
      // vectors during flight
      var nb = P[Math.min(P.length - 1, i + 1)].p, vy = (nb[1] - b[1]) / RC.DT, vz = (nb[2] - b[2]) / RC.DT;
      var flying = cur === 4;
      show([rv.vel, rv.grav, rv.gravL], flying);
      rv.vel.setAttribute("x1", SXr(b[1])); rv.vel.setAttribute("y1", SZr(b[2]));
      rv.vel.setAttribute("x2", SXr(b[1]) + vy * 8); rv.vel.setAttribute("y2", SZr(b[2]) - vz * 8);
      rv.grav.setAttribute("x1", SXr(b[1])); rv.grav.setAttribute("y1", SZr(b[2]));
      rv.grav.setAttribute("x2", SXr(b[1])); rv.grav.setAttribute("y2", SZr(b[2]) + 34);
      rv.gravL.setAttribute("x", SXr(b[1]) + 6); rv.gravL.setAttribute("y", SZr(b[2]) + 34);
      var net = RALLY.s1.net, crossing = flying && Math.abs(b[1]) < 1.2;
      rv.netS.setAttribute("class", "rnet" + (crossing ? " check" : ""));
      rv.netT2.textContent = crossing ? "clears the net by " + Math.round((net.z - RC.R - rNet(net.x)) * 100) + " cm" : "";
      // players
      var pd = RALLY.pad[i], cp = RALLY.cpu[i];
      rv.padS.setAttribute("x", SXr(pd[1]) - 3.5); rv.padS.setAttribute("y", SZr(RC.CZ) - 15);
      rv.padT.setAttribute("x", SXr(pd[1]) - 4.5); rv.padT.setAttribute("y", TYr(pd[0]) - 11);
      rv.cpuS.setAttribute("x", SXr(cp[1]) - 3.5); rv.cpuS.setAttribute("y", SZr(RC.CZ) - 15);
      rv.cpuT.setAttribute("cx", SXr(cp[1])); rv.cpuT.setAttribute("cy", TYr(cp[0]));
      rv.padS.setAttribute("class", "rpad" + (cur === 3 ? " hot" : "")); rv.padT.setAttribute("class", "rpad" + (cur === 3 ? " hot" : ""));
      rv.cpuT.setAttribute("class", "rcpu" + (cur === 9 || cur === 1 ? " hot" : ""));
      // step 9: the PC's copy of the ball, 50 ms behind, and 20 Hz snapshot ticks
      var toScreen = cur === 8, lb = P[rIndex(t - 0.05)].p;
      show([rv.lateS, rv.lateT, rv.lateL], toScreen);
      rv.lateS.setAttribute("cx", SXr(lb[1])); rv.lateS.setAttribute("cy", SZr(lb[2]));
      rv.lateT.setAttribute("cx", SXr(lb[1])); rv.lateT.setAttribute("cy", TYr(lb[0]));
      rv.lateL.setAttribute("x", SXr(lb[1])); rv.lateL.setAttribute("y", SZr(lb[2]) + 24);
      rv.snaps.innerHTML = "";
      if (toScreen) for (var k = Math.ceil(c / 0.05) * 0.05; k <= t; k += 0.05) {
        var q = P[rIndex(k)].p;
        el("circle", { cx: SXr(q[1]), cy: SZr(q[2]), r: 3 }, rv.snaps); el("circle", { cx: SXr(q[1]), cy: TYr(q[0]), r: 3 }, rv.snaps);
      }
      // step 7: gyro inset fills as the swing happens
      var swingOn = cur === 6 || cur === 7;
      show(rv.inset, swingOn);
      if (swingOn) {
        var pts = [], now = Math.min(t, c), gx = function (d) { return 40 + (d + 0.55) / 0.6 * 280; };
        for (var d = -0.55; d <= now - c + 1e-6; d += 0.005) pts.push(gx(d).toFixed(1) + "," + rv.th(rGyro(d)).toFixed(1));
        rv.icurve.setAttribute("points", pts.join(" "));
        var fired = now - c >= -0.035;
        rv.ipeak.setAttribute("cx", gx(-0.07)); rv.ipeak.setAttribute("cy", rv.th(rGyro(-0.07)));
        show(rv.ipeak, fired);
        rv.ievent.textContent = fired ? "forehand · 720 °/s · 1.4 g → power 0.41" : now - c > -0.42 ? "takeaway… (not the hit)" : "";
        if (cur === 7) rv.ievent.textContent = "e = −120 ms → GOOD";
      }
      var speed = Math.hypot(vy, vz, (nb[0] - b[0]) / RC.DT);
      rv.readout.textContent = "t = " + t.toFixed(2) + " s · ball " + b[2].toFixed(2) + " m high · " + speed.toFixed(1) + " m/s";
      // side panel
      $$("#rally .lanes2 li").forEach(function (li) { li.classList.toggle("on", st.k.indexOf(li.dataset.k) >= 0); });
      $$("#rally .clocks span").forEach(function (sp) { sp.classList.toggle("on", st.c.indexOf(+sp.dataset.c) >= 0); });
      $("#rcodeT").textContent = st.title; $("#rcodeC").textContent = st.code; $("#rcodeF").textContent = st.file;
    }
  });

  // ---------- why: the Dec 10 change, on a sketched turn-speed trace ----------
  var WHY = [
    ["WAIT", "#94a3b8", "for a match", "The swing is compared with recorded templates first. Only a recognised stroke may hit."],
    ["UNKNOWN", "#ff8a3d", "point lost", "This forehand scored only 0.0066 closer than smash; the rule needed 0.015. Rejected, so no hit."],
    ["≈300 ms", "#d9f24a", "takeaway → forward swing", "Replaying 64 recordings: the 130 ms template window was catching the backswing, not the hit."],
    ["HIT", "#10b981", "at the forward-swing peak", "The detector opens at 150 °/s and waits for a peak above 250 °/s. That peak is the moment of contact."],
    ["60 / 64", "#d9f24a", "strokes picked by direction", "Turn speed and acceleration set the pace. The swing's direction picks the stroke: right for 60 of 64 recordings."],
    ["STYLE", "#00d4ff", "label only", "Templates still name the swing on screen and in Motion Lab. They can no longer lose you a point."]];
  function whyX(ms) { return 50 + (ms + 520) / 740 * 530; }
  function whyY(dps) { return 250 - dps / 1000 * 215; }
  function speed(ms) { return 20 + 520 * Math.exp(-Math.pow((ms + 300) / 55, 2)) + 920 * Math.exp(-Math.pow(ms / 50, 2)); }
  var why = null;
  function buildWhy(box) {
    box.innerHTML = "";
    var svg = el("svg", { viewBox: "0 0 600 300", "class": "trace-svg" }, box), o = {};
    el("line", { x1: 50, y1: 250, x2: 585, y2: 250, "class": "axis" }, svg);
    el("line", { x1: 50, y1: 30, x2: 50, y2: 250, "class": "axis" }, svg);
    el("text", { x: 56, y: 26, "class": "ax-t" }, svg, "turn speed");
    el("text", { x: 585, y: 270, "class": "ax-t end" }, svg, "time →");
    o.win = el("rect", { x: whyX(-400), y: 32, width: whyX(-270) - whyX(-400), height: 218, "class": "win" }, svg);
    o.winT = el("text", { x: whyX(-335), y: 270, "class": "win-t" }, svg, "130 ms template window");
    o.th = el("line", { x1: 50, y1: whyY(250), x2: 585, y2: whyY(250), "class": "th" }, svg);
    o.thT = el("text", { x: 58, y: whyY(250) - 6, "class": "th-t start" }, svg, "250 °/s peak needed");
    var pts = [];
    for (var ms = -520; ms <= 220; ms += 5) pts.push(whyX(ms).toFixed(1) + " " + whyY(speed(ms)).toFixed(1));
    o.curve = el("path", { d: "M" + pts.join(" L"), "class": "curve" }, svg);
    o.gap = el("g", { "class": "gap" }, svg);
    el("path", { d: "M" + whyX(-300) + " " + whyY(650) + " V" + whyY(1000) + " H" + whyX(0) + " V" + whyY(960), "class": "brk" }, o.gap);
    el("text", { x: (whyX(-300) + whyX(0)) / 2, y: whyY(1000) - 6, "class": "brk-t" }, o.gap, "≈ 300 ms");
    o.tk = el("text", { x: whyX(-300), y: whyY(540) - 8, "class": "pk-t" }, svg, "takeaway");
    o.fw = el("text", { x: whyX(0) + 10, y: whyY(940) + 4, "class": "pk-t start" }, svg, "forward swing");
    o.hit = el("circle", { cx: whyX(0), cy: whyY(speed(0)), r: 9, "class": "hit" }, svg);
    box.appendChild(svg);
    o.len = o.curve.getTotalLength ? o.curve.getTotalLength() : 1200;
    o.curve.style.strokeDasharray = o.len;
    return o;
  }
  story("gate", {
    update: function (p, sc, parts, s) {
      var box = $("#whyTrace");
      if (!why) why = buildWhy(box);
      var ph = phase(p, s), cur = ph.cur, w = WHY[cur];
      why.curve.style.strokeDashoffset = (why.len * (1 - ease(seg(p, 0.02, 0.13)))).toFixed(1);
      function show(e, on) { e.style.opacity = on ? 1 : 0; }
      show(why.win, cur <= 2); show(why.winT, cur <= 2);
      why.win.setAttribute("class", "win" + (cur === 1 ? " bad" : ""));
      show(why.gap, cur === 2); show(why.tk, cur >= 2); show(why.fw, cur >= 2);
      show(why.th, cur >= 3); show(why.thT, cur >= 3); show(why.hit, cur >= 3);
      var v = $("#whyVerdict"); v.innerHTML = w[0] + "<small>" + w[2] + "</small>"; v.style.color = w[1];
      $("#whyText").textContent = w[3];
    }
  });

  // ---------- modes: a 2D court; scroll steps through the ways to play ----------
  var P1 = "#d9f24a", P2 = "#00d4ff", CPU = "#ff8a3d";
  var MODES = [
    { name: "You vs CPU", kick: "Solo", text: "One paddle against one CPU player. Serves wait until you swing, and the ball speeds up as a rally goes on.", stat: "Simulated: 63 points in 20 minutes",
      slots: [[100, 150, "P1", P1, 1], [100, 150, "", P2, 0], [420, 150, "CPU", CPU, 1], [420, 150, "", CPU, 0]], balls: 1 },
    { name: "Paddle vs paddle", kick: "Versus", text: "Two people, two paddles, split screen. Paddle 1 runs the match and the PC relays paddle 2's swings.", stat: "Both boards: 200 readings a second",
      slots: [[100, 150, "P1", P1, 1], [100, 150, "", P2, 0], [420, 150, "P2", P2, 1], [420, 150, "", CPU, 0]], balls: 1 },
    { name: "Two paddles vs two CPUs", kick: "2v2", text: "Both players on one team against two CPU players, on one shared screen.", stat: "Simulated: 60 points in 20 minutes",
      slots: [[100, 100, "P1", P1, 1], [100, 200, "P2", P2, 1], [420, 100, "CPU", CPU, 1], [420, 200, "CPU", CPU, 1]], balls: 1 },
    { name: "Two balls at once", kick: "Any mode", text: "Turn on a second ball in solo, versus or 2v2. Both balls decide the point.", stat: "Simulated: 44–46 points in 20 minutes",
      slots: [[100, 100, "P1", P1, 1], [100, 200, "P2", P2, 1], [420, 100, "CPU", CPU, 1], [420, 200, "CPU", CPU, 1]], balls: 2 },
    { name: "At the net", kick: "Rallies", text: "Short balls draw both sides to the kitchen line for fast volleys. Badly timed or off-centre hits can go wide, long or into the net.", stat: "Best simulated rallies: 25–38 shots",
      slots: [[205, 105, "P1", P1, 1], [205, 195, "P2", P2, 1], [315, 105, "CPU", CPU, 1], [315, 195, "CPU", CPU, 1]], balls: 1 },
    { name: "The venue", kick: "Graphics", text: "Stands behind and beside the court fill with a crowd that reacts to points. Drawn by the PC; the game itself is unchanged.", stat: "Plus a sound for every stroke",
      slots: [[100, 100, "P1", P1, 1], [100, 200, "P2", P2, 1], [420, 100, "CPU", CPU, 1], [420, 200, "CPU", CPU, 1]], balls: 1 }];
  var court = null;
  function buildCourt(box) {
    box.innerHTML = "";
    var svg = el("svg", { viewBox: "0 0 520 300", "class": "court-svg" }, box), o = { crowd: [], players: [], balls: [] };
    for (var r = 0; r < 2; r++) for (var c = 0; c < 34; c++) {
      [[14 + r * 12, 0], [286 - r * 12, 1]].forEach(function (row, k) {
        o.crowd.push(el("circle", { cx: 32 + c * 13.6, cy: row[0], r: 4.2, "class": "fan f" + ((c * 7 + r * 3 + k) % 4) }, svg));
      });
    }
    el("rect", { x: 40, y: 50, width: 440, height: 200, "class": "court-bg" }, svg);
    el("rect", { x: 190, y: 50, width: 140, height: 200, "class": "kitchen" }, svg);
    el("path", { d: "M40 150 H190 M330 150 H480", "class": "cline" }, svg);
    el("line", { x1: 260, y1: 42, x2: 260, y2: 258, "class": "net" }, svg);
    el("text", { x: 225, y: 64, "class": "court-t dim" }, svg, "kitchen");
    for (var i = 0; i < 2; i++) {
      var g = el("g", { "class": "ballg" }, svg);
      el("ellipse", { rx: 7, ry: 3, "class": "shadow" }, g); el("circle", { r: 6.5, "class": "ball" }, g);
      o.balls.push(g);
    }
    for (var j = 0; j < 4; j++) {
      var pg = el("g", { "class": "pl" }, svg);
      el("circle", { r: 15 }, pg); el("text", { y: 4 }, pg);
      o.players.push(pg);
    }
    return o;
  }
  story("modes", {
    update: function (p, sc, parts, s) {
      if (!court) court = buildCourt($("#court"));
      var ph = phase(p, s), cur = ph.cur, f = ph.frac, m = MODES[cur], prev = MODES[Math.max(0, cur - 1)], k = ease(seg(f, 0, 0.3));
      var pos = m.slots.map(function (sl, i) { var a = prev.slots[i]; return [lerp(a[0], sl[0], k), lerp(a[1], sl[1], k)]; });
      court.players.forEach(function (g, i) {
        var sl = m.slots[i];
        g.setAttribute("transform", "translate(" + pos[i][0].toFixed(1) + " " + pos[i][1].toFixed(1) + ")");
        g.style.opacity = sl[4] ? 1 : 0;
        g.firstChild.setAttribute("fill", sl[3]);
        g.lastChild.textContent = sl[2];
      });
      // Each ball rallies between one left and one right player, driven by scroll.
      court.balls.forEach(function (g, b) {
        var on = b < m.balls;
        g.style.opacity = on ? 1 : 0;
        if (!on) return;
        var L = pos[m.balls === 2 ? b : 0], R = pos[m.balls === 2 ? 3 - b : 2];
        var u = (f * 3 + b * 0.5) % 2, t = u < 1 ? u : 2 - u;
        var x = lerp(L[0] + 18, R[0] - 18, t), y = lerp(L[1], R[1], t), h = Math.sin(t * Math.PI) * (cur === 4 ? 10 : 34);
        g.firstChild.setAttribute("cx", x.toFixed(1)); g.firstChild.setAttribute("cy", (y + 4).toFixed(1));
        g.lastChild.setAttribute("cx", x.toFixed(1)); g.lastChild.setAttribute("cy", (y - h).toFixed(1));
      });
      court.crowd.forEach(function (c, i) {
        c.style.opacity = cur === 5 ? 1 : 0.12;
        c.style.transform = cur === 5 ? "translateY(" + (-3 * Math.max(0, Math.sin(i * 0.4 - f * 24))).toFixed(2) + "px)" : "";
      });
      $("#modeKick").textContent = m.kick; $("#modeName").textContent = m.name;
      $("#modeText").textContent = m.text; $("#modeStat").textContent = m.stat;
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

  // ---------- timing: the ball rides along the hit window ----------
  // Zones from desktop/config.py: Perfect ±70, Good ±180, OK -500/+400, Rescue -800/+560 ms.
  var ZONES = [[-950, -800, 0.06, COL.grey], [-800, -500, 0.3, COL.purple], [-500, -180, 0.5, COL.orange], [-180, -70, 0.75, COL.cyan],
    [-70, 70, 1.05, COL.ball], [70, 180, 0.75, COL.cyan], [180, 400, 0.5, COL.orange], [400, 560, 0.3, COL.purple], [560, 700, 0.06, COL.grey]];
  function zoneAt(ms) { for (var i = 0; i < ZONES.length; i++) if (ms <= ZONES[i][1]) return ZONES[i]; return ZONES[ZONES.length - 1]; }
  story("timing", {
    build: function (sc) {
      sc.set({ yaw: -18, pitch: 24, dist: 13.5, target: [0, 0, 0.4], near: 0.05, far: 300 });
      var parts = {};
      ZONES.forEach(function (z) { sc.add(S3.box(z[0] / 100, z[1] / 100, -0.6, 0.6, 0, z[2]), { color: z[3], emi: 0.12 }); });
      sc.add(S3.grid(-10, 7.5, -2, 2, 0.5, -0.01, 0.01), { color: COL.cyan, alpha: 0.2, emi: 0.7 });
      [-800, -500, -180, 0, 180, 400, 560].forEach(function (ms) { sc.label((ms > 0 ? "+" : "") + ms + " ms", [ms / 100, -0.95, 0], "tag dim"); });
      sc.label("±70 ms", [0, 0, 1.55], "tag");
      parts.ball = sc.add(S3.sphere(0.28), { color: [1, 1, 1], emi: 0.35 });
      return parts;
    },
    update: function (p, sc, parts) {
      var ms = Math.round(lerp(-950, 700, seg(p, 0.05, 0.95))), a = Math.abs(ms), label, color;
      if (ms < -800 || ms > 560) { label = "MISSED"; color = "#94a3b8"; }
      else if (a <= 70) { label = "PERFECT"; color = "#d9f24a"; }
      else if (a <= 180) { label = "GOOD"; color = "#00d4ff"; }
      else if (ms >= -500 && ms <= 400) { label = "OK"; color = "#ff8a3d"; }
      else { label = "RESCUE"; color = "#8b5cf6"; }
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

  // ---------- results: one plain stat tile per phase, numbers count up ----------
  story("numbers", {
    update: function (p, sc, parts, s) {
      var ph = phase(p, s);
      $$("#numbers .stat").forEach(function (tile, i) {
        var k = i < ph.cur ? 1 : i === ph.cur ? ease(seg(ph.frac, 0, 0.6)) : 0;
        tile.classList.toggle("in", i <= ph.cur); tile.classList.toggle("cur", i === ph.cur);
        var c = $(".cnt", tile);
        c.textContent = (parseFloat(c.dataset.to) * k).toFixed(+c.dataset.dp);
        $$(".sbar i", tile).forEach(function (b) { b.style.width = "calc(var(--w) * " + k.toFixed(3) + ")"; });
      });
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
