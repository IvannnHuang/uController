// Interactive CAD viewer adapted from the team's original WebGL report.
(function () {
  "use strict";
  const section = document.querySelector("#model");
  const $ = selector => section.querySelector(selector);
  const S3 = window.Scene3D, M = window.PICOL_MODEL;
  const COL = { cream: [0.93, 0.9, 0.84], lid: [0.55, 0.42, 0.95] };
  try {
    const hex = S3.hex;
    $("canvas").addEventListener("webglcontextlost", () => section.classList.add("nogl"));
    const sc = new S3.Scene($("canvas"), {interactive:true});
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
      $("#vTop").onclick = function () { sc.set({ target: c.slice(), yaw: 0, pitch: 85, dist: 1.4 * span }); };
      $("#vSide").onclick = function () { sc.set({ target: c.slice(), yaw: 90, pitch: 4, dist: 1.4 * span }); };
      $("#vOpen").onclick = function () {
        setLid(90); sc.set({ yaw: 55, pitch: 35, dist: 1.12 * span, target: [0, (M.stack.y0 + M.stack.y1) / 2, 24] });
      };

    new ResizeObserver(() => sc.request()).observe($("canvas"));
  } catch (error) {
    section.classList.add("nogl");
    console.warn("Using the paddle preview", error);
  }
})();
