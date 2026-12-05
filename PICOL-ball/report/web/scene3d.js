/* Tiny WebGL 1 scene engine for the PICOL-ball report. No libraries; classic script,
   so it works from file://. World up is +Z. Exposes window.Scene3D. */
(function () {
  "use strict";

  // ---------- 4x4 column-major matrices ----------
  function ident() { return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); }
  function mul(a, b) {
    var o = new Float32Array(16);
    for (var c = 0; c < 4; c++) for (var r = 0; r < 4; r++)
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    return o;
  }
  function chain() { var m = ident(); for (var i = 0; i < arguments.length; i++) m = mul(m, arguments[i]); return m; }
  function translate(x, y, z) { var m = ident(); m[12] = x; m[13] = y; m[14] = z; return m; }
  function scale(x, y, z) { var m = ident(); m[0] = x; m[5] = y; m[10] = z; return m; }
  function rot(axis, deg) {
    var a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), m = ident();
    if (axis === "x") { m[5] = c; m[6] = s; m[9] = -s; m[10] = c; }
    else if (axis === "y") { m[0] = c; m[2] = -s; m[8] = s; m[10] = c; }
    else { m[0] = c; m[1] = s; m[4] = -s; m[5] = c; }
    return m;
  }
  function persp(fov, asp, n, f) {
    var t = 1 / Math.tan(fov / 2), m = new Float32Array(16);
    m[0] = t / asp; m[5] = t; m[10] = (f + n) / (n - f); m[11] = -1; m[14] = 2 * f * n / (n - f);
    return m;
  }
  function lookAt(e, c, u) {
    var zx = e[0] - c[0], zy = e[1] - c[1], zz = e[2] - c[2], l = Math.hypot(zx, zy, zz);
    zx /= l; zy /= l; zz /= l;
    var xx = u[1] * zz - u[2] * zy, xy = u[2] * zx - u[0] * zz, xz = u[0] * zy - u[1] * zx;
    l = Math.hypot(xx, xy, xz); xx /= l; xy /= l; xz /= l;
    var yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    return new Float32Array([xx, yx, zx, 0, xy, yy, zy, 0, xz, yz, zz, 0,
      -(xx * e[0] + xy * e[1] + xz * e[2]), -(yx * e[0] + yy * e[1] + yz * e[2]), -(zx * e[0] + zy * e[1] + zz * e[2]), 1]);
  }
  function apply(m, p) {
    return [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
      m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14], m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]];
  }

  // ---------- geometry: {pos, nor, count} ----------
  // Flat-shaded triangles from a flat list of vertex coordinates.
  function flat(v) {
    var pos = new Float32Array(v), nor = new Float32Array(v.length);
    for (var i = 0; i < v.length; i += 9) {
      var ux = v[i + 3] - v[i], uy = v[i + 4] - v[i + 1], uz = v[i + 5] - v[i + 2];
      var wx = v[i + 6] - v[i], wy = v[i + 7] - v[i + 1], wz = v[i + 8] - v[i + 2];
      var nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.hypot(nx, ny, nz) || 1;
      for (var k = 0; k < 9; k += 3) { nor[i + k] = nx / l; nor[i + k + 1] = ny / l; nor[i + k + 2] = nz / l; }
    }
    return { pos: pos, nor: nor, count: v.length / 3 };
  }
  function quad(v, a, b, c, d) { v.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], a[0], a[1], a[2], c[0], c[1], c[2], d[0], d[1], d[2]); }
  function boxVerts(v, x0, x1, y0, y1, z0, z1) {
    quad(v, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]);
    quad(v, [x0, y1, z0], [x1, y1, z0], [x1, y0, z0], [x0, y0, z0]);
    quad(v, [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]);
    quad(v, [x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]);
    quad(v, [x1, y1, z0], [x0, y1, z0], [x0, y1, z1], [x1, y1, z1]);
    quad(v, [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]);
  }
  function box(x0, x1, y0, y1, z0, z1) { var v = []; boxVerts(v, x0, x1, y0, y1, z0, z1); return flat(v); }
  // Floor grid of thin bars in the plane z.
  function grid(x0, x1, y0, y1, step, z, w) {
    var v = [], h = w / 2;
    for (var x = x0; x <= x1 + 1e-9; x += step) boxVerts(v, x - h, x + h, y0, y1, z - h, z + h);
    for (var y = y0; y <= y1 + 1e-9; y += step) boxVerts(v, x0, x1, y - h, y + h, z - h, z + h);
    return flat(v);
  }
  function sphere(r, seg, rings) {
    seg = seg || 20; rings = rings || 12;
    var pos = [], nor = [];
    function pt(i, j) {
      var th = j / rings * Math.PI, ph = i / seg * 2 * Math.PI;
      return [Math.sin(th) * Math.cos(ph), Math.sin(th) * Math.sin(ph), Math.cos(th)];
    }
    for (var j = 0; j < rings; j++) for (var i = 0; i < seg; i++) {
      var a = pt(i, j), b = pt(i + 1, j), c = pt(i + 1, j + 1), d = pt(i, j + 1);
      [a, b, c, a, c, d].forEach(function (n) { pos.push(n[0] * r, n[1] * r, n[2] * r); nor.push(n[0], n[1], n[2]); });
    }
    return { pos: new Float32Array(pos), nor: new Float32Array(nor), count: pos.length / 3 };
  }
  // Smooth tube along a polyline (parallel-transport frames).
  function tube(pts, r, sides) {
    sides = sides || 10;
    var n = pts.length, pos = [], nor = [];
    if (n < 2) return { pos: new Float32Array(0), nor: new Float32Array(0), count: 0 };
    function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
    function norm(a) { var l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
    function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
    var rings = [], N = null;
    for (var i = 0; i < n; i++) {
      var t = norm(sub(pts[Math.min(i + 1, n - 1)], pts[Math.max(i - 1, 0)]));
      if (!N) N = norm(cross(t, Math.abs(t[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]));
      var d = N[0] * t[0] + N[1] * t[1] + N[2] * t[2];
      N = norm([N[0] - t[0] * d, N[1] - t[1] * d, N[2] - t[2] * d]);
      var B = cross(t, N), ring = [];
      for (var k = 0; k <= sides; k++) {
        var a = k / sides * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a);
        var dir = [N[0] * c + B[0] * s, N[1] * c + B[1] * s, N[2] * c + B[2] * s];
        ring.push([pts[i][0] + dir[0] * r, pts[i][1] + dir[1] * r, pts[i][2] + dir[2] * r, dir]);
      }
      rings.push(ring);
    }
    for (i = 0; i < n - 1; i++) for (var k2 = 0; k2 < sides; k2++) {
      var A = rings[i][k2], Bv = rings[i][k2 + 1], C = rings[i + 1][k2 + 1], D = rings[i + 1][k2];
      [A, Bv, C, A, C, D].forEach(function (q) { pos.push(q[0], q[1], q[2]); nor.push(q[3][0], q[3][1], q[3][2]); });
    }
    return { pos: new Float32Array(pos), nor: new Float32Array(nor), count: pos.length / 3 };
  }
  // Area under a curve as a slab: x along xs, height zs, depth from y0 to y1.
  function ribbon(xs, zs, y0, y1) {
    var v = [];
    for (var i = 0; i < xs.length - 1; i++) {
      var a = xs[i], b = xs[i + 1], ha = zs[i], hb = zs[i + 1];
      quad(v, [a, y0, 0], [b, y0, 0], [b, y0, hb], [a, y0, ha]);
      quad(v, [b, y1, 0], [a, y1, 0], [a, y1, ha], [b, y1, hb]);
      quad(v, [a, y0, ha], [b, y0, hb], [b, y1, hb], [a, y1, ha]);
    }
    var l = xs.length - 1;
    quad(v, [xs[0], y1, 0], [xs[0], y0, 0], [xs[0], y0, zs[0]], [xs[0], y1, zs[0]]);
    quad(v, [xs[l], y0, 0], [xs[l], y1, 0], [xs[l], y1, zs[l]], [xs[l], y0, zs[l]]);
    return flat(v);
  }
  function merge(list) {
    var n = 0; list.forEach(function (g) { n += g.pos.length; });
    var pos = new Float32Array(n), nor = new Float32Array(n), o = 0;
    list.forEach(function (g) { pos.set(g.pos, o); nor.set(g.nor, o); o += g.pos.length; });
    return { pos: pos, nor: nor, count: n / 3 };
  }
  // Quantised, indexed CAD mesh from paddle_model.js -> flat-shaded triangles.
  function model(m) {
    var s = atob(m.pos), u = new Uint8Array(s.length), i;
    for (i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
    var q = new Uint16Array(u.buffer);
    s = atob(m.idx); var w = new Uint8Array(s.length);
    for (i = 0; i < s.length; i++) w[i] = s.charCodeAt(i);
    var idx = m.wide ? new Uint32Array(w.buffer) : new Uint16Array(w.buffer), v = [];
    for (i = 0; i < idx.length; i++) {
      var o = idx[i] * 3;
      for (var k = 0; k < 3; k++) v.push(m.min[k] + q[o + k] / 65535 * (m.max[k] - m.min[k]));
    }
    return flat(v);
  }

  var VS = "attribute vec3 p;attribute vec3 n;uniform mat4 mv;uniform mat4 pr;uniform mat3 nm;" +
    "varying vec3 vn;varying vec3 vp;void main(){vec4 q=mv*vec4(p,1.0);vp=q.xyz;vn=nm*n;gl_Position=pr*q;}";
  var FS = "precision mediump float;uniform vec3 col;uniform float alpha;uniform float emi;varying vec3 vn;varying vec3 vp;void main(){" +
    "vec3 n=normalize(vn);if(!gl_FrontFacing)n=-n;vec3 v=normalize(-vp);" +
    "vec3 k=normalize(vec3(-0.45,0.75,0.55));vec3 f=normalize(vec3(0.7,-0.2,0.5));" +
    "float d=max(dot(n,k),0.0)*0.78+max(dot(n,f),0.0)*0.28;float h=0.5+0.5*n.y;" +
    "float sp=pow(max(dot(n,normalize(k+v)),0.0),40.0)*0.35;float rim=pow(1.0-max(dot(n,v),0.0),3.0)*0.3;" +
    "vec3 c=col*(0.22+0.16*h+d)*(1.0-emi)+col*emi*1.15+vec3(sp)*(1.0-emi)+vec3(0.35,0.75,1.0)*rim;gl_FragColor=vec4(c,alpha);}";

  function Scene(canvas, opts) {
    opts = opts || {};
    var attrs = { antialias: true, alpha: true, premultipliedAlpha: false };
    var gl = null;
    try { gl = canvas.getContext("webgl", attrs) || canvas.getContext("experimental-webgl", attrs); } catch (e) { gl = null; }
    if (!gl) throw new Error("no webgl");
    function sh(type, src) {
      var o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o);
      if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o));
      return o;
    }
    var prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("link");
    this.gl = gl; this.prog = prog; this.canvas = canvas; this.objects = []; this.labels = [];
    this.loc = { p: gl.getAttribLocation(prog, "p"), n: gl.getAttribLocation(prog, "n"),
      mv: gl.getUniformLocation(prog, "mv"), pr: gl.getUniformLocation(prog, "pr"), nm: gl.getUniformLocation(prog, "nm"),
      col: gl.getUniformLocation(prog, "col"), alpha: gl.getUniformLocation(prog, "alpha"), emi: gl.getUniformLocation(prog, "emi") };
    this.cam = { yaw: -30, pitch: 25, dist: 10, target: [0, 0, 0], fov: 0.62, near: 0.05, far: 500, fit: 1.3 };
    var host = canvas.parentNode;
    this.layer = document.createElement("div");
    this.layer.className = "labels";
    host.appendChild(this.layer);
    this.queued = false;
    var self = this;
    this._resize = function () { self.request(); };
    window.addEventListener("resize", this._resize);
    if (opts.interactive) this._interact();
  }
  Scene.prototype.add = function (geo, o) {
    o = o || {};
    var gl = this.gl, obj = { p: gl.createBuffer(), n: gl.createBuffer(), count: 0, color: o.color || [1, 1, 1],
      alpha: o.alpha == null ? 1 : o.alpha, emi: o.emi || 0, matrix: o.matrix || ident(), visible: o.visible !== false };
    obj.set = function (g) {
      gl.bindBuffer(gl.ARRAY_BUFFER, obj.p); gl.bufferData(gl.ARRAY_BUFFER, g.pos, gl.DYNAMIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER, obj.n); gl.bufferData(gl.ARRAY_BUFFER, g.nor, gl.DYNAMIC_DRAW);
      obj.count = g.count;
    };
    obj.set(geo);
    this.objects.push(obj);
    return obj;
  };
  Scene.prototype.label = function (html, pos, cls) {
    var el = document.createElement("div");
    el.className = "lbl " + (cls || "");
    el.innerHTML = html;
    this.layer.appendChild(el);
    var l = { el: el, pos: pos, visible: true };
    this.labels.push(l);
    return l;
  };
  Scene.prototype.set = function (o) { for (var k in o) this.cam[k] = o[k]; this.request(); };
  Scene.prototype.request = function () {
    if (this.queued || this.dead) return;
    this.queued = true;
    var self = this;
    function go() { if (!self.queued) return; self.queued = false; if (!self.dead) self.render(); }
    requestAnimationFrame(go);
    setTimeout(go, 150); // fallback for throttled frames (background iframes, some headless runs)
  };
  Scene.prototype.render = function () {
    var gl = this.gl, c = this.canvas, cam = this.cam, L = this.loc;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var cw = c.clientWidth, ch = c.clientHeight;
    var w = Math.max(1, Math.round(cw * dpr)), h = Math.max(1, Math.round(ch * dpr));
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST); gl.useProgram(this.prog);
    gl.enableVertexAttribArray(L.p); gl.enableVertexAttribArray(L.n);
    // Portrait canvases back the camera off so wide scenes still fit across.
    var d = cam.dist * Math.max(1, cam.fit * h / w);
    var yaw = cam.yaw * Math.PI / 180, pit = cam.pitch * Math.PI / 180, t = cam.target;
    var eye = [t[0] + d * Math.cos(pit) * Math.sin(yaw), t[1] - d * Math.cos(pit) * Math.cos(yaw), t[2] + d * Math.sin(pit)];
    // The clip planes move back with the camera, or a backed-off scene falls past "far".
    var k = d / cam.dist, view = lookAt(eye, t, [0, 0, 1]), pr = persp(cam.fov, w / h, cam.near * k, cam.far * k);
    var opaque = [], clear = [];
    this.objects.forEach(function (o) { if (o.visible && o.count) (o.alpha < 1 ? clear : opaque).push(o); });
    function draw(o) {
      var mv = mul(view, o.matrix);
      gl.uniformMatrix4fv(L.mv, false, mv); gl.uniformMatrix4fv(L.pr, false, pr);
      gl.uniformMatrix3fv(L.nm, false, new Float32Array([mv[0], mv[1], mv[2], mv[4], mv[5], mv[6], mv[8], mv[9], mv[10]]));
      gl.uniform3fv(L.col, o.color); gl.uniform1f(L.alpha, o.alpha); gl.uniform1f(L.emi, o.emi);
      gl.bindBuffer(gl.ARRAY_BUFFER, o.p); gl.vertexAttribPointer(L.p, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, o.n); gl.vertexAttribPointer(L.n, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, o.count);
    }
    gl.disable(gl.BLEND); gl.depthMask(true);
    opaque.forEach(draw);
    if (clear.length) {
      gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
      clear.forEach(draw);
      gl.depthMask(true);
    }
    var vp = mul(pr, view);
    this.labels.forEach(function (l) {
      var q = apply(vp, l.pos), show = l.visible && q[3] > 0;
      l.el.style.display = show ? "" : "none";
      if (show) l.el.style.transform = "translate(" + ((q[0] / q[3] * 0.5 + 0.5) * cw).toFixed(1) + "px," + ((0.5 - q[1] / q[3] * 0.5) * ch).toFixed(1) + "px)";
    });
  };
  Scene.prototype.dispose = function () {
    this.dead = true;
    window.removeEventListener("resize", this._resize);
    var ext = this.gl.getExtension("WEBGL_lose_context");
    if (ext) ext.loseContext();
    if (this.layer.parentNode) this.layer.parentNode.removeChild(this.layer);
  };
  // Drag to orbit, shift/right-drag to pan, click then wheel or pinch to zoom, double-click to reset.
  Scene.prototype._interact = function () {
    var self = this, c = this.canvas, pts = {}, last = null, pinch = 0, active = false;
    c.addEventListener("pointerdown", function (e) {
      active = true;
      if (c.setPointerCapture) c.setPointerCapture(e.pointerId);
      pts[e.pointerId] = [e.clientX, e.clientY]; last = [e.clientX, e.clientY]; pinch = 0;
    });
    c.addEventListener("pointermove", function (e) {
      if (!pts[e.pointerId]) return;
      pts[e.pointerId] = [e.clientX, e.clientY];
      var ids = Object.keys(pts), cam = self.cam;
      if (ids.length === 2) {
        var a = pts[ids[0]], b = pts[ids[1]], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (pinch) self.zoom(pinch / d);
        pinch = d; return;
      }
      var dx = e.clientX - last[0], dy = e.clientY - last[1]; last = [e.clientX, e.clientY];
      if (e.shiftKey || e.buttons === 2) {
        var s = cam.dist / c.clientHeight, yaw = cam.yaw * Math.PI / 180, t = cam.target;
        self.set({ target: [t[0] - dx * s * Math.cos(yaw), t[1] - dx * s * Math.sin(yaw), t[2] + dy * s] });
      } else {
        self.set({ yaw: cam.yaw - dx * 0.4, pitch: Math.max(-85, Math.min(85, cam.pitch + dy * 0.4)) });
      }
    });
    function up(e) { delete pts[e.pointerId]; pinch = 0; var k = Object.keys(pts); last = k.length ? pts[k[0]] : null; }
    c.addEventListener("pointerup", up); c.addEventListener("pointercancel", up);
    c.addEventListener("pointerleave", function () { active = false; });
    c.addEventListener("contextmenu", function (e) { e.preventDefault(); });
    c.addEventListener("dblclick", function () { if (self.onReset) self.onReset(); });
    c.addEventListener("wheel", function (e) {
      if (!active) return; // the page keeps scrolling until the model is clicked
      e.preventDefault(); self.zoom(Math.exp(e.deltaY * 0.0012));
    }, { passive: false });
  };
  Scene.prototype.zoom = function (f) {
    var lim = this.zoomLimits || [0, Infinity];
    this.set({ dist: Math.min(lim[1], Math.max(lim[0], this.cam.dist * f)) });
  };

  window.Scene3D = {
    Scene: Scene, box: box, grid: grid, sphere: sphere, tube: tube, ribbon: ribbon, merge: merge, model: model,
    ident: ident, mul: mul, chain: chain, translate: translate, scale: scale, rot: rot,
    hex: function (h) { return [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255]; }
  };
})();
