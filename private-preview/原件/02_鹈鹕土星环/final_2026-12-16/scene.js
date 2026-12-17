(function () {
  "use strict";

  /* ------------------------------------------------------------------
     Geometry & smooth-motion model
     ------------------------------------------------------------------
     The outer ring is one ellipse in the tilted ring plane. Motion is
     parameterised by ARC LENGTH (constant ground speed), not raw angle,
     and the rider is a side-elevation pedal cycle kept upright. The lane is
     phase-shifted so its two screen-x extrema are exactly p = 0 and p = 0.5;
     screen travel reverses there while the rider pivots through a
     front-facing apex, profile-left -> apex -> profile-right at 0.5 and the
     reverse at the wrap seam. No tangent rotation and no upside-down pose.
  ------------------------------------------------------------------ */
  const TAU = Math.PI * 2;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const CX = 800;
  const CY = 455;
  const TILT = -0.24;
  const COS_T = Math.cos(TILT);
  const SIN_T = Math.sin(TILT);
  const PLANET_R = 177;
  const ORBIT_A = 636;
  const ORBIT_B = 238;
  const RING_K = ORBIT_B / ORBIT_A;
  const LANE_LO = 612;
  const LANE_HI = 660;
  const LAP_SECONDS = 20;
  const RIG_BASE = 1.0;
  const TURN_SPAN = 0.07; // fraction of a lap spent pivoting at each bend

  function ringToScreen(lx, ly) {
    return {
      x: CX + lx * COS_T - ly * SIN_T,
      y: CY + lx * SIN_T + ly * COS_T,
    };
  }

  /* Arc-length table for the ellipse, 4-point Gauss-Legendre per segment. */
  const ARC_N = 1440;
  const GL_X = [-0.8611363116, -0.3399810436, 0.3399810436, 0.8611363116];
  const GL_W = [0.3478548451, 0.6521451549, 0.6521451549, 0.3478548451];
  const dsPerAngle = function (th) {
    return Math.hypot(ORBIT_A * Math.sin(th), ORBIT_B * Math.cos(th));
  };
  const arcTable = new Float64Array(ARC_N + 1);
  for (let i = 0; i < ARC_N; i++) {
    const t0 = (i * TAU) / ARC_N;
    const t1 = ((i + 1) * TAU) / ARC_N;
    const mid = (t0 + t1) / 2;
    const half = (t1 - t0) / 2;
    let sum = 0;
    for (let j = 0; j < 4; j++) sum += GL_W[j] * dsPerAngle(mid + half * GL_X[j]);
    arcTable[i + 1] = arcTable[i] + sum * half;
  }
  const PERIMETER = arcTable[ARC_N];
  const BASE_SPEED = PERIMETER / LAP_SECONDS;

  // Screen-x extrema of the tilted ellipse: the spots where a profile cyclist
  // must swing from facing one way to facing the other. We align phase 0.500
  // with the left-hand extremum and phase 0 / 1 with the right-hand extremum.
  const XTURN_THETA = Math.atan2(ORBIT_B * (-SIN_T), ORBIT_A * COS_T);
  function arcBetween(th0, th1) {
    const parts = 64;
    const step = (th1 - th0) / parts;
    let total = 0;
    for (let i = 0; i < parts; i++) {
      const mid = th0 + (i + 0.5) * step;
      const half = step / 2;
      let s = 0;
      for (let j = 0; j < 4; j++) s += GL_W[j] * dsPerAngle(mid + half * GL_X[j]);
      total += s * half;
    }
    return total;
  }
  const ARC_SHIFT = arcBetween(0, XTURN_THETA) / PERIMETER;

  /* Arc-length fraction -> ellipse angle. Cubic Hermite between table nodes
     keeps theta(s) C1; p is wrapped modulo one lap for the closed loop. */
  const thetaCache = new Map();
  function thetaForArc(p) {
    const frac = p - Math.floor(p);
    const key = Math.round(frac * 100000);
    const hit = thetaCache.get(key);
    if (hit !== undefined) return hit;
    const target = frac * PERIMETER;
    let lo = 0;
    let hi = ARC_N;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (arcTable[mid] <= target) lo = mid;
      else hi = mid;
    }
    const s0 = arcTable[lo];
    const s1 = arcTable[lo + 1];
    const seg = s1 - s0;
    const u = clamp((target - s0) / seg, 0, 1);
    const t0 = (lo * TAU) / ARC_N;
    const t1 = ((lo + 1) * TAU) / ARC_N;
    const u2 = u * u;
    const u3 = u2 * u;
    const h00 = 2 * u3 - 3 * u2 + 1;
    const h10 = u3 - 2 * u2 + u;
    const h01 = -2 * u3 + 3 * u2;
    const h11 = u3 - u2;
    const theta =
      h00 * t0 +
      h10 * (seg / dsPerAngle(t0)) +
      h01 * t1 +
      h11 * (seg / dsPerAngle(t1));
    thetaCache.set(key, theta);
    return theta;
  }

  /* Travel is arc-length uniform around the same ellipse. The phase is shifted
     by ARC_SHIFT so p = 0 is the right screen-x extremum and p = 0.5 is the
     left screen-x extremum (the highlighted halfway bend).
     p = 0 -> 0.5: foreground arc, travelling leftward (facing left).
     p = 0.5 -> 1: far arc, travelling rightward (facing right).
     Both direction reversals are handled by a smooth profile-to-front pivot. */
  function laneState(p) {
    const theta = thetaForArc(p + ARC_SHIFT);
    const lx = ORBIT_A * Math.cos(theta);
    const ly = ORBIT_B * Math.sin(theta);
    const pt = ringToScreen(lx, ly);
    const dlx = -ORBIT_A * Math.sin(theta);
    const dly = ORBIT_B * Math.cos(theta);
    const vx = dlx * COS_T - dly * SIN_T;
    const vy = dlx * SIN_T + dly * COS_T;
    const heading = Math.atan2(vy, vx);
    return {
      theta: theta,
      lx: lx,
      ly: ly,
      x: pt.x,
      y: pt.y,
      vx: vx,
      vy: vy,
      heading: heading,
      depth: ly / ORBIT_B,
    };
  }

  function smooth01(x) {
    const v = clamp(x, 0, 1);
    return v * v * (3 - 2 * v);
  }

  // A turnaround completes exactly at its bend (p = 0.5 or p = 1 = 0).
  // r = 0 is the old profile-facing pose, r = 0.5 is the front-facing apex,
  // r = 1 is the new mirror-facing pose.
  function turnState(p) {
    const T = TURN_SPAN;
    if (p >= 0.5 - T && p < 0.5) {
      return { turn: true, bend: "mid", r: (p - (0.5 - T)) / T, oldFacing: -1, newFacing: 1 };
    }
    if (p >= 1 - T && p < 1) {
      return { turn: true, bend: "seam", r: (p - (1 - T)) / T, oldFacing: 1, newFacing: -1 };
    }
    return { turn: false, bend: null, r: 0, facing: p < 0.5 ? -1 : 1 };
  }

  /* ------------------------------------------------------------------
     Palette / art constants
  ------------------------------------------------------------------ */
  const INK = "#0A1725";
  const CREAM = "#FAF1DF";
  const TEAL = "#2F9D93";
  const TEAL_LIGHT = "#82D1C3";
  const GOLD = "#EABD7B";
  const CORAL = "#E85A4F";
  const CORAL_DARK = "#B8483F";
  const CORAL_LIGHT = "#F7B5A3";
  const ORANGE = "#ED994C";

  /* ------------------------------------------------------------------
     Canvas setup / responsive viewport
  ------------------------------------------------------------------ */
  const canvas = document.getElementById("scene");
  const ctx = canvas.getContext("2d");
  const cache = document.createElement("canvas");
  const cctx = cache.getContext("2d");
  const view = { cssW: 0, cssH: 0, dpr: 1, scale: 1, ox: 0, oy: 0 };
  let cacheReady = false;

  function setupView() {
    const cssW = canvas.clientWidth || window.innerWidth;
    const cssH = canvas.clientHeight || window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(cssW * dpr));
    canvas.height = Math.max(1, Math.round(cssH * dpr));
    cache.width = canvas.width;
    cache.height = canvas.height;
    // Landscape shows the full 1600x900 poster. Portrait crops the outer sky
    // margins (world x 70..1530) so the ring and the profile rider stay larger,
    // while the rider's bill/tail at the two bends still fit inside the crop.
    const portrait = cssW / cssH < 0.92;
    let scale = portrait
      ? Math.min(cssW / 1460, cssH / 900)
      : Math.min(cssW / 1600, cssH / 900);

    // Keep the poster's painted lower edge (trail halo at world y ~746) above
    // the floating dock while staying clear of the title block. If the poster
    // is too tall for the window, shrink it symmetrically instead of sliding
    // it upward beneath the headline.
    // At the top of the far arc the rider's head/wing rises to roughly world
    // y 65, so the safe painted ceiling must include it on very short windows.
    const SAFE_TOP = 60;
    const SAFE_BOTTOM = 746;
    const dockEl = document.querySelector(".dock");
    const dockTop = dockEl ? dockEl.getBoundingClientRect().top : cssH;
    const availableBottom = dockTop - 10;
    const dockFitScale = (availableBottom - cssH / 2) / (SAFE_BOTTOM - 450);
    let oy;
    if (dockFitScale > 0 && dockFitScale < scale) {
      scale = dockFitScale;
      oy = (cssH - 900 * scale) / 2;
    } else if (dockFitScale <= 0) {
      // Extremely short windows: fit the content between the top edge and dock.
      const fitScale = (availableBottom - 6) / (SAFE_BOTTOM - SAFE_TOP);
      scale = Math.min(scale, Math.max(fitScale, 0.12));
      oy = 6 - SAFE_TOP * scale;
    } else {
      oy = (cssH - 900 * scale) / 2;
    }
    const ox = (cssW - 1600 * scale) / 2;

    view.cssW = cssW;
    view.cssH = cssH;
    view.dpr = dpr;
    view.scale = scale;
    view.ox = ox;
    view.oy = oy;
    buildCache();
    cacheReady = true;
  }

  /* ------------------------------------------------------------------
     Stars, grain, far moons, Saturn & rings, riding lane (static cache)
  ------------------------------------------------------------------ */
  const rngStars = mulberry32(0x5a7a11);
  const STARS = [];
  for (let i = 0; i < 220; i++) {
    const nx = rngStars();
    const ny = rngStars();
    const rr = rngStars();
    const pick = rngStars();
    const color = pick < 0.62 ? "#F8EEDC" : pick < 0.84 ? "#E8BB7E" : "#A5DFD4";
    STARS.push({
      nx: nx,
      ny: ny,
      r: 0.35 + rr * rr * 2.25,
      alpha: 0.22 + rngStars() * 0.62,
      color: color,
      twSpeed: 0.6 + rngStars() * 1.8,
      twPhase: rngStars() * TAU,
    });
  }
  const TWINKLE_STARS = STARS.filter(function (s, i) { return i % 4 === 0; });

  function makeGrainTile() {
    const size = 96;
    const c = document.createElement("canvas");
    c.width = c.height = size;
    const g = c.getContext("2d");
    const img = g.createImageData(size, size);
    const rnd = mulberry32(0x9e3779b9);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const i = (y * size + x) * 4;
        const bright = rnd() < 0.52;
        const v = bright ? 255 : 0;
        img.data[i] = v;
        img.data[i + 1] = v;
        img.data[i + 2] = v;
        img.data[i + 3] = Math.floor(rnd() * 34);
      }
    }
    g.putImageData(img, 0, 0);
    return c;
  }
  const GRAIN_TILE = makeGrainTile();

  function drawSky(c, v) {
    const W = v.cssW;
    const H = v.cssH;
    const base = c.createLinearGradient(0, 0, 0, H);
    base.addColorStop(0, "#06121D");
    base.addColorStop(0.38, "#081A2B");
    base.addColorStop(0.7, "#0B2035");
    base.addColorStop(1, "#071521");
    c.fillStyle = base;
    c.fillRect(0, 0, W, H);

    const satX = v.ox + CX * v.scale;
    const satY = v.oy + CY * v.scale;

    const halo = c.createRadialGradient(satX, satY, 20, satX, satY, Math.max(W, H) * 0.6);
    halo.addColorStop(0, "rgba(228, 176, 103, 0.20)");
    halo.addColorStop(0.26, "rgba(228, 176, 103, 0.10)");
    halo.addColorStop(0.55, "rgba(200, 148, 96, 0.04)");
    halo.addColorStop(1, "rgba(200, 148, 96, 0)");
    c.fillStyle = halo;
    c.fillRect(0, 0, W, H);

    const cool = c.createRadialGradient(W * 0.18, H * 0.16, 0, W * 0.18, H * 0.16, W * 0.52);
    cool.addColorStop(0, "rgba(74, 132, 148, 0.09)");
    cool.addColorStop(0.5, "rgba(67, 117, 136, 0.035)");
    cool.addColorStop(1, "rgba(67, 117, 136, 0)");
    c.fillStyle = cool;
    c.fillRect(0, 0, W, H);

    const warm = c.createRadialGradient(W * 0.86, H * 0.72, 0, W * 0.86, H * 0.72, W * 0.4);
    warm.addColorStop(0, "rgba(190, 117, 77, 0.05)");
    warm.addColorStop(1, "rgba(190, 117, 77, 0)");
    c.fillStyle = warm;
    c.fillRect(0, 0, W, H);
  }

  function drawStaticStars(c, v) {
    const W = v.cssW;
    const H = v.cssH;
    c.save();
    for (const s of STARS) {
      const x = s.nx * W;
      const y = s.ny * H;
      c.globalAlpha = s.alpha;
      c.fillStyle = s.color;
      c.beginPath();
      c.arc(x, y, s.r, 0, TAU);
      c.fill();
      if (s.r > 1.35) {
        c.globalAlpha = s.alpha * 0.5;
        c.strokeStyle = s.color;
        c.lineWidth = 0.7;
        c.lineCap = "round";
        const ray = s.r * 2.6;
        c.beginPath();
        c.moveTo(x - ray, y);
        c.lineTo(x + ray, y);
        c.moveTo(x, y - ray);
        c.lineTo(x, y + ray);
        c.stroke();
      }
    }
    c.restore();
    c.globalAlpha = 1;
  }

  function drawTwinkles(c, v, t) {
    const W = v.cssW;
    const H = v.cssH;
    c.save();
    c.globalCompositeOperation = "lighter";
    for (const s of TWINKLE_STARS) {
      const x = s.nx * W;
      const y = s.ny * H;
      const wave = 0.5 + 0.5 * Math.sin(t * s.twSpeed + s.twPhase);
      const a = s.alpha * (0.12 + 0.72 * wave);
      if (a < 0.01) continue;
      c.globalAlpha = Math.min(1, a);
      c.fillStyle = s.color;
      c.beginPath();
      c.arc(x, y, s.r * (0.8 + 0.4 * wave), 0, TAU);
      c.fill();
      if (s.r > 1.2) {
        c.globalAlpha = Math.min(1, a * 0.6);
        c.strokeStyle = s.color;
        c.lineWidth = 0.8;
        c.lineCap = "round";
        const ray = s.r * (2.4 + 2.2 * wave);
        c.beginPath();
        c.moveTo(x - ray, y);
        c.lineTo(x + ray, y);
        c.moveTo(x, y - ray);
        c.lineTo(x, y + ray);
        c.stroke();
      }
    }
    c.restore();
    c.globalAlpha = 1;
  }

  function drawMoons(c) {
    const moons = [
      { x: 1109, y: 96, r: 5.4, fill: "#EED0A2", rim: "rgba(249, 228, 190, 0.5)" },
      { x: 1486, y: 512, r: 8.4, fill: "#BED2CC", rim: "rgba(215, 241, 232, 0.55)" },
    ];
    for (const m of moons) {
      const glow = c.createRadialGradient(m.x, m.y, 0, m.x, m.y, m.r * 5.5);
      glow.addColorStop(0, "rgba(226, 193, 147, 0.2)");
      glow.addColorStop(0.45, "rgba(160, 198, 190, 0.08)");
      glow.addColorStop(1, "rgba(160, 198, 190, 0)");
      c.fillStyle = glow;
      c.beginPath();
      c.arc(m.x, m.y, m.r * 5.5, 0, TAU);
      c.fill();

      const g = c.createRadialGradient(
        m.x - m.r * 0.4, m.y - m.r * 0.45, m.r * 0.1, m.x, m.y, m.r * 1.15
      );
      g.addColorStop(0, "#FFF7E8");
      g.addColorStop(0.45, m.fill);
      g.addColorStop(1, "#7D8C8C");
      c.fillStyle = g;
      c.beginPath();
      c.arc(m.x, m.y, m.r, 0, TAU);
      c.fill();
      c.lineWidth = 1.1;
      c.strokeStyle = m.rim;
      c.stroke();
    }
  }

  /* Ring system in the tilted plane. The far half (local y < 0) sits under the
     planet; the near half (local y > 0) is drawn after the planet, occluding it. */
  const RING_BANDS = [
    { lo: 286, hi: 301, color: "#E6D1B5", alpha: 0.34 },
    { lo: 312, hi: 336, color: "#F8CC94", alpha: 0.64 },
    { lo: 342, hi: 364, color: "#EDBD86", alpha: 0.52 },
    { lo: 372, hi: 398, color: "#FCE2AF", alpha: 0.68 },
    { lo: 404, hi: 419, color: "#CE9C69", alpha: 0.48 },
    { lo: 430, hi: 470, color: "#F8D4A0", alpha: 0.62 },
    { lo: 478, hi: 494, color: "#DEB680", alpha: 0.46 },
    { lo: 502, hi: 534, color: "#F5D4A2", alpha: 0.60 },
    { lo: 544, hi: 558, color: "#EBC58E", alpha: 0.50 },
    { lo: 566, hi: 578, color: "#F8DAA9", alpha: 0.65 },
  ];
  const RINGLETS = [
    { rx: 294, color: "#F6E8CF", alpha: 0.38, w: 1.1 },
    { rx: 303, color: "#CADFD4", alpha: 0.28, w: 1.0 },
    { rx: 322, color: "#8E6A50", alpha: 0.26, w: 1.3 },
    { rx: 332, color: "#FAE1AE", alpha: 0.44, w: 1.0 },
    { rx: 354, color: "#916C52", alpha: 0.24, w: 1.4 },
    { rx: 381, color: "#FCE5B7", alpha: 0.38, w: 1.1 },
    { rx: 413, color: "#8C674D", alpha: 0.25, w: 1.3 },
    { rx: 444, color: "#F9DFAC", alpha: 0.38, w: 1.2 },
    { rx: 460, color: "#D5AA76", alpha: 0.30, w: 1.0 },
    { rx: 487, color: "#846248", alpha: 0.24, w: 1.2 },
    { rx: 512, color: "#FCE4B6", alpha: 0.38, w: 1.0 },
    { rx: 528, color: "#A17A56", alpha: 0.26, w: 1.2 },
    { rx: 552, color: "#F8DDA8", alpha: 0.38, w: 1.0 },
    { rx: 572, color: "#A88058", alpha: 0.26, w: 1.3 },
    { rx: 590, color: "#D8C4A4", alpha: 0.24, w: 1.2 },
  ];

  function fillAnnulus(c, lo, hi, color, alpha) {
    c.globalAlpha = alpha;
    c.fillStyle = color;
    c.beginPath();
    c.ellipse(0, 0, hi, hi * RING_K, 0, 0, TAU);
    c.ellipse(0, 0, lo, lo * RING_K, 0, 0, TAU);
    c.fill("evenodd");
  }

  function drawInnerRings(c, front) {
    c.save();
    c.translate(CX, CY);
    c.rotate(TILT);
    c.save();
    c.beginPath();
    if (front) c.rect(-720, 0, 1440, 350);
    else c.rect(-720, -350, 1440, 350);
    c.clip();

    const mult = front ? 1 : 0.72;
    // A faint warm haze beneath the bands keeps the gaps from reading as black grooves.
    fillAnnulus(c, 286, 582, "#DDB78A", 0.22 * mult);
    for (const b of RING_BANDS) fillAnnulus(c, b.lo, b.hi, b.color, b.alpha * mult);

    for (const r of RINGLETS) {
      c.globalAlpha = r.alpha * mult;
      c.strokeStyle = r.color;
      c.lineWidth = r.w;
      c.beginPath();
      c.ellipse(0, 0, r.rx, r.rx * RING_K, 0, 0, TAU);
      c.stroke();
    }

    c.globalAlpha = 0.28 * mult;
    c.strokeStyle = "#FFF1D3";
    c.lineWidth = 1.0;
    for (const rx of [398, 470, 534, 578]) {
      c.beginPath();
      c.ellipse(0, 0, rx, rx * RING_K, 0, 0, TAU);
      c.stroke();
    }
    c.restore();
    c.restore();
    c.globalAlpha = 1;
  }

  /* Saturn: warm banded sphere, lit from the upper-left, shaded lower-right. */
  function drawPlanet(c) {
    const x = CX;
    const y = CY;
    const R = PLANET_R;
    c.save();
    c.beginPath();
    c.arc(x, y, R, 0, TAU);
    c.clip();

    const base = c.createRadialGradient(x - 62, y - 76, 12, x + 22, y + 26, R * 1.55);
    base.addColorStop(0, "#FCE5B6");
    base.addColorStop(0.22, "#F4CF98");
    base.addColorStop(0.48, "#E8B67B");
    base.addColorStop(0.7, "#D39C6C");
    base.addColorStop(0.88, "#BA845D");
    base.addColorStop(1, "#8F5346");
    c.fillStyle = base;
    c.fillRect(x - R, y - R, R * 2, R * 2);

    // Gas bands curve with the tilted ring plane.
    c.save();
    c.translate(x, y);
    c.rotate(TILT);
    const bands = [
      { yy: -140, rx: 320, ry: 22, color: "rgba(111, 62, 45, 0.24)" },
      { yy: -110, rx: 360, ry: 26, color: "rgba(250, 229, 197, 0.28)" },
      { yy: -80, rx: 400, ry: 22, color: "rgba(85, 42, 34, 0.30)" },
      { yy: -48, rx: 420, ry: 26, color: "rgba(247, 217, 171, 0.28)" },
      { yy: -16, rx: 430, ry: 18, color: "rgba(247, 205, 150, 0.25)" },
      { yy: 6, rx: 430, ry: 20, color: "rgba(95, 47, 37, 0.32)" },
      { yy: 36, rx: 410, ry: 26, color: "rgba(204, 128, 90, 0.30)" },
      { yy: 76, rx: 380, ry: 26, color: "rgba(116, 64, 49, 0.28)" },
      { yy: 110, rx: 340, ry: 20, color: "rgba(247, 218, 172, 0.22)" },
      { yy: 138, rx: 300, ry: 20, color: "rgba(105, 58, 43, 0.24)" },
    ];
    for (const b of bands) {
      c.fillStyle = b.color;
      c.beginPath();
      c.ellipse(0, b.yy, b.rx, b.ry, 0, 0, TAU);
      c.fill();
    }
    const lines = [
      { yy: -80, rx: 410, ry: 18, color: "rgba(70, 36, 30, 0.30)", w: 1.3 },
      { yy: -48, rx: 432, ry: 18, color: "rgba(110, 64, 48, 0.25)", w: 1.2 },
      { yy: 6, rx: 442, ry: 16, color: "rgba(78, 39, 31, 0.35)", w: 1.6 },
      { yy: 36, rx: 435, ry: 22, color: "rgba(150, 91, 63, 0.30)", w: 1.4 },
      { yy: 76, rx: 405, ry: 20, color: "rgba(85, 44, 36, 0.28)", w: 1.4 },
    ];
    for (const l of lines) {
      c.strokeStyle = l.color;
      c.lineWidth = l.w;
      c.beginPath();
      c.ellipse(0, l.yy, l.rx, l.ry, 0, 0, TAU);
      c.stroke();
    }
    c.restore();

    // Warm specular touch at the upper-left, deep umber shadow lower-right.
    const spec = c.createRadialGradient(x - 64, y - 82, 0, x - 64, y - 82, R * 0.85);
    spec.addColorStop(0, "rgba(255, 239, 199, 0.20)");
    spec.addColorStop(0.5, "rgba(255, 220, 170, 0.07)");
    spec.addColorStop(1, "rgba(255, 220, 170, 0)");
    c.fillStyle = spec;
    c.fillRect(x - R, y - R, R * 2, R * 2);

    const shadow = c.createRadialGradient(x + 76, y + 90, 16, x + 76, y + 90, R * 1.45);
    shadow.addColorStop(0, "rgba(45, 18, 20, 0.50)");
    shadow.addColorStop(0.42, "rgba(45, 18, 20, 0.23)");
    shadow.addColorStop(0.75, "rgba(45, 18, 20, 0)");
    shadow.addColorStop(1, "rgba(45, 18, 20, 0)");
    c.fillStyle = shadow;
    c.fillRect(x - R, y - R, R * 2, R * 2);

    c.restore();

    // Rim and a short upper-left rim light.
    c.save();
    c.beginPath();
    c.arc(x, y, R - 1, 0, TAU);
    c.strokeStyle = "rgba(248, 214, 160, 0.22)";
    c.lineWidth = 2.2;
    c.stroke();
    c.beginPath();
    c.arc(x, y, R - 2, Math.PI * 1.08, Math.PI * 1.62);
    c.strokeStyle = "rgba(255, 235, 194, 0.62)";
    c.lineWidth = 3.0;
    c.lineCap = "round";
    c.stroke();
    c.restore();
  }

  /* The riding lane: a luminous outer ribbon around Saturn. Its centreline is
     the ellipse (ORBIT_A, ORBIT_B); the whole band lies outside the planet. */
  function drawLane(c) {
    c.save();
    c.translate(CX, CY);
    c.rotate(TILT);

    // Mint halo around the ribbon.
    c.save();
    c.globalCompositeOperation = "lighter";
    c.shadowColor = "rgba(102, 205, 192, 0.9)";
    c.shadowBlur = 26;
    c.strokeStyle = "rgba(124, 218, 204, 0.24)";
    c.lineWidth = 49;
    c.beginPath();
    c.ellipse(0, 0, ORBIT_A, ORBIT_B, 0, 0, TAU);
    c.stroke();
    c.restore();

    // Golden ribbon body.
    const ribbon = c.createLinearGradient(-ORBIT_A, 0, ORBIT_A, 0);
    ribbon.addColorStop(0, "rgba(206, 166, 112, 0.82)");
    ribbon.addColorStop(0.28, "rgba(246, 212, 165, 0.94)");
    ribbon.addColorStop(0.62, "rgba(249, 217, 170, 0.92)");
    ribbon.addColorStop(1, "rgba(227, 189, 134, 0.82)");
    c.fillStyle = ribbon;
    c.beginPath();
    c.ellipse(0, 0, LANE_HI, LANE_HI * RING_K, 0, 0, TAU);
    c.ellipse(0, 0, LANE_LO, LANE_LO * RING_K, 0, 0, TAU);
    c.fill("evenodd");

    // Mint edge lines — the complementary accent that makes the lane read as a ribbon.
    c.strokeStyle = "rgba(141, 225, 212, 0.82)";
    c.lineWidth = 2.0;
    for (const rx of [LANE_HI, LANE_LO]) {
      c.beginPath();
      c.ellipse(0, 0, rx, rx * RING_K, 0, 0, TAU);
      c.stroke();
    }

    // Subtle dashed centre marking, like a quiet cycle path.
    c.save();
    c.strokeStyle = "rgba(10, 22, 34, 0.34)";
    c.lineWidth = 1.7;
    c.setLineDash([14, 11]);
    c.beginPath();
    c.ellipse(0, 0, ORBIT_A, ORBIT_B, 0, 0, TAU);
    c.stroke();
    c.restore();

    // A thin top-light glint along the centreline.
    c.save();
    c.globalCompositeOperation = "lighter";
    c.strokeStyle = "rgba(255, 236, 196, 0.18)";
    c.lineWidth = 1.2;
    c.beginPath();
    c.ellipse(0, 0, ORBIT_A, ORBIT_B, 0, 0, TAU);
    c.stroke();
    c.restore();

    c.restore();
    c.globalAlpha = 1;
  }

  function drawSystem(c) {
    const halo = c.createRadialGradient(CX, CY, PLANET_R * 0.75, CX, CY, 540);
    halo.addColorStop(0, "rgba(238, 184, 108, 0.16)");
    halo.addColorStop(0.45, "rgba(224, 170, 100, 0.08)");
    halo.addColorStop(1, "rgba(224, 170, 100, 0)");
    c.fillStyle = halo;
    c.beginPath();
    c.arc(CX, CY, 540, 0, TAU);
    c.fill();

    drawInnerRings(c, false);
    drawPlanet(c);
    drawInnerRings(c, true);
    drawLane(c);
  }

  function buildCache() {
    const v = view;
    const c = cctx;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.globalAlpha = 1;
    c.globalCompositeOperation = "source-over";
    c.clearRect(0, 0, cache.width, cache.height);

    c.setTransform(v.dpr, 0, 0, v.dpr, 0, 0);
    drawSky(c, v);
    drawStaticStars(c, v);

    c.setTransform(v.dpr * v.scale, 0, 0, v.dpr * v.scale, v.dpr * v.ox, v.dpr * v.oy);
    drawMoons(c);
    drawSystem(c);

    // Fine print-like grain, baked into the static layer.
    c.setTransform(v.dpr, 0, 0, v.dpr, 0, 0);
    c.save();
    c.globalAlpha = 0.5;
    c.fillStyle = c.createPattern(GRAIN_TILE, "repeat");
    c.fillRect(0, 0, v.cssW, v.cssH);
    c.restore();
    c.globalAlpha = 1;
  }

  /* ------------------------------------------------------------------
     Animated dust, halfway glow and comet-tail
  ------------------------------------------------------------------ */
  const MOTES = [];
  {
    const rnd = mulberry32(0x0c0ffee1);
    for (let i = 0; i < 58; i++) {
      const ang = rnd() * TAU;
      const rad = LANE_LO + 7 + rnd() * (LANE_HI - LANE_LO - 14);
      const pt = ringToScreen(rad * Math.cos(ang), rad * RING_K * Math.sin(ang));
      const pick = rnd();
      MOTES.push({
        x: pt.x,
        y: pt.y,
        r: 0.6 + rnd() * 1.7,
        alpha: 0.28 + rnd() * 0.5,
        color: pick < 0.5 ? "#A9E6D8" : pick < 0.82 ? "#F8E1B2" : "#F3ECDD",
        tw: 1.1 + rnd() * 2.3,
        ph: rnd() * TAU,
      });
    }
  }

  function drawMotes(c, t) {
    c.save();
    c.globalCompositeOperation = "lighter";
    for (const m of MOTES) {
      const wave = 0.5 + 0.5 * Math.sin(t * m.tw + m.ph);
      const sh = 0.35 + 0.65 * wave;
      const a = m.alpha * sh;
      c.globalAlpha = a;
      c.fillStyle = m.color;
      c.beginPath();
      c.arc(m.x, m.y, m.r * (0.7 + 0.5 * sh), 0, TAU);
      c.fill();
      if (m.r > 1.4 && sh > 0.55) {
        c.globalAlpha = a * 0.5;
        c.strokeStyle = m.color;
        c.lineWidth = 0.7;
        c.lineCap = "round";
        const ray = m.r * 2.6;
        c.beginPath();
        c.moveTo(m.x - ray, m.y);
        c.lineTo(m.x + ray, m.y);
        c.moveTo(m.x, m.y - ray);
        c.lineTo(m.x, m.y + ray);
        c.stroke();
      }
    }
    c.restore();
    c.globalAlpha = 1;
  }

  function drawMidGlow(c, phase, anchor) {
    const d0 = Math.abs(phase - 0.5);
    const d = Math.min(d0, 1 - d0);
    const pulse = Math.exp(-Math.pow(d / 0.07, 2));
    if (pulse < 0.04) return;
    c.save();
    c.globalCompositeOperation = "lighter";
    const g = c.createRadialGradient(anchor.x, anchor.y, 10, anchor.x, anchor.y, 170);
    g.addColorStop(0, "rgba(152, 238, 219, " + (0.32 * pulse).toFixed(3) + ")");
    g.addColorStop(0.38, "rgba(240, 211, 160, " + (0.18 * pulse).toFixed(3) + ")");
    g.addColorStop(1, "rgba(237, 204, 150, 0)");
    c.fillStyle = g;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 170, 0, TAU);
    c.fill();

    // A quiet luminous turn-aura around the bend, only while passing 0.500.
    c.globalAlpha = Math.min(1, 0.55 * pulse);
    c.strokeStyle = "#B6F2E3";
    c.lineWidth = 1.7;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 104, 0, TAU);
    c.stroke();
    c.globalAlpha = Math.min(1, 0.28 * pulse);
    c.strokeStyle = "#F0D5A4";
    c.lineWidth = 1.0;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 118, 0.12, Math.PI * 1.88);
    c.stroke();
    c.restore();
    c.globalAlpha = 1;
  }

  // A small spin halo while either profile-to-profile pivot is in progress.
  // At 0.5 the larger "MIDPOINT" aura is already live; at the wrap seam this
  // quiet halo keeps the turnaround reading as an intentional pivot.
  function drawTurnPulse(c, info, anchor) {
    if (!info.turn) return;
    const pulse = Math.sin(Math.PI * clamp(info.r, 0, 1));
    if (pulse < 0.08) return;
    c.save();
    c.globalCompositeOperation = "lighter";
    const g = c.createRadialGradient(anchor.x, anchor.y, 10, anchor.x, anchor.y, 84);
    g.addColorStop(0, "rgba(247, 222, 172, " + (0.10 * pulse).toFixed(3) + ")");
    g.addColorStop(0.6, "rgba(162, 229, 214, " + (0.06 * pulse).toFixed(3) + ")");
    g.addColorStop(1, "rgba(162, 229, 214, 0)");
    c.fillStyle = g;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 84, 0, TAU);
    c.fill();
    c.globalAlpha = Math.min(1, 0.28 * pulse);
    c.strokeStyle = "#DDF6EC";
    c.lineWidth = 1.0;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 54, 0.2, Math.PI * 1.8);
    c.stroke();
    c.restore();
    c.globalAlpha = 1;
  }

  function drawTrail(c, phase) {
    const lag = 0.11;
    const N = 46;
    c.save();
    c.globalCompositeOperation = "lighter";
    c.lineCap = "round";
    c.lineJoin = "round";
    for (let i = 1; i <= N; i++) {
      const t = i / N;
      const f0 = (i - 1) / N;
      const f1 = i / N;
      const a = laneState(phase - lag * (1 - f0));
      const b = laneState(phase - lag * (1 - f1));
      c.strokeStyle = "rgba(105, 214, 197, " + (0.17 * t * t).toFixed(3) + ")";
      c.lineWidth = 1.2 + 27 * t * t;
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.stroke();
      c.strokeStyle = "rgba(204, 249, 236, " + (0.12 + 0.78 * t * t).toFixed(3) + ")";
      c.lineWidth = 0.9 + 10.2 * t * t;
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.stroke();
    }
    // A tiny spark where the tail melts into the lane.
    const tailPoint = laneState(phase - lag);
    c.globalAlpha = 0.8;
    c.fillStyle = "#D9F7EC";
    c.beginPath();
    c.arc(tailPoint.x, tailPoint.y, 2.0, 0, TAU);
    c.fill();
    c.globalAlpha = 0.35;
    c.strokeStyle = "#D9F7EC";
    c.lineWidth = 0.9;
    c.lineCap = "round";
    const ray = 7.0;
    c.beginPath();
    c.moveTo(tailPoint.x - ray, tailPoint.y);
    c.lineTo(tailPoint.x + ray, tailPoint.y);
    c.moveTo(tailPoint.x, tailPoint.y - ray);
    c.lineTo(tailPoint.x, tailPoint.y + ray);
    c.stroke();
    c.restore();
    c.globalAlpha = 1;
  }

  /* ------------------------------------------------------------------
     Shared ink-and-fill helpers for the side-elevation rider.
  ------------------------------------------------------------------ */
  function strokeTube(c, pathFn, fill, width, outline, extra) {
    if (outline === undefined) outline = INK;
    if (extra === undefined) extra = 3.2;
    c.save();
    c.lineCap = "round";
    c.lineJoin = "round";
    pathFn();
    c.strokeStyle = outline;
    c.lineWidth = width + extra;
    c.stroke();
    pathFn();
    c.strokeStyle = fill;
    c.lineWidth = width;
    c.stroke();
    c.restore();
  }

  /* ------------------------------------------------------------------
     Rider: a side-elevation pelican on a bicycle. Local +x is forward,
     y = 0 is the lane contact line under the tyres, and negative y is up.
     A profile pedal cycle is upright, so it is never rotated by the lane
     tangent (which would turn it upside-down on the lower half).
     At the two ring bends it pivots smoothly: profile -> a front-facing
     apex pose -> mirrored profile. The apex is the midpoint of the turn.
  ------------------------------------------------------------------ */
  function drawWheel(c, cx, cy, r, angle) {
    c.save();
    const g = c.createRadialGradient(cx - 5, cy - 5, 2, cx, cy, r);
    g.addColorStop(0, "#1C2E39");
    g.addColorStop(0.58, "#0D1925");
    g.addColorStop(1, "#09141E");
    c.beginPath();
    c.arc(cx, cy, r, 0, TAU);
    c.fillStyle = g;
    c.fill();

    // tire band
    c.beginPath();
    c.arc(cx, cy, r - 2.2, 0, TAU);
    c.lineWidth = 4.8;
    c.strokeStyle = "#0B1722";
    c.stroke();
    // gold rim
    c.beginPath();
    c.arc(cx, cy, r - 4.6, 0, TAU);
    c.lineWidth = 2.6;
    c.strokeStyle = "rgba(244, 216, 176, 0.95)";
    c.stroke();
    // little rim glint
    c.beginPath();
    c.arc(cx, cy, r - 3.4, -1.05, 0.8);
    c.lineWidth = 1.2;
    c.lineCap = "round";
    c.strokeStyle = "rgba(255, 238, 207, 0.35)";
    c.stroke();

    // spokes (spin with distance travelled)
    c.save();
    c.translate(cx, cy);
    c.rotate(angle);
    const hubR = 4.9;
    const spokeEnd = r - 7.3;
    for (let k = 0; k < 12; k++) {
      const a = (k * TAU) / 12;
      c.beginPath();
      c.moveTo(Math.cos(a) * hubR, Math.sin(a) * hubR);
      c.lineTo(Math.cos(a) * spokeEnd, Math.sin(a) * spokeEnd);
      c.strokeStyle = "rgba(247, 228, 194, 0.78)";
      c.lineWidth = 1.7;
      c.lineCap = "round";
      c.stroke();
    }
    c.beginPath();
    c.arc(0, 0, spokeEnd, 0, TAU);
    c.strokeStyle = "rgba(242, 216, 178, 0.25)";
    c.lineWidth = 0.9;
    c.stroke();
    c.restore();

    // hub
    c.beginPath();
    c.arc(cx, cy, 4.3, 0, TAU);
    c.fillStyle = "#13212D";
    c.fill();
    c.lineWidth = 1.5;
    c.strokeStyle = "#DAB577";
    c.stroke();
    c.beginPath();
    c.arc(cx, cy, 1.9, 0, TAU);
    c.fillStyle = "#F8DBA8";
    c.fill();
    c.restore();
  }

  // The crank rotates once every 1.75 s; the two pedals sit on opposite arms.
  function pedalPositions(t) {
    const a = (t * TAU) / 1.75;
    return {
      near: { x: 2 + 12 * Math.cos(a), y: -27 + 12 * Math.sin(a) },
      far: { x: 2 - 12 * Math.cos(a), y: -27 - 12 * Math.sin(a) },
      angle: a,
    };
  }

  // Webbed orange foot, with its toes pointing along +x in its own frame.
  function drawFootShape(c, dx, dy, scale) {
    c.save();
    c.translate(dx, dy);
    c.scale(scale, scale);
    const foot = new Path2D();
    foot.moveTo(-5.0, 0);
    foot.bezierCurveTo(-5.0, -3.9, 0.2, -4.8, 3.6, -4.2);
    foot.bezierCurveTo(5.8, -3.8, 8.8, -3.3, 10.0, -2.8);
    foot.bezierCurveTo(10.0, -2.1, 8.0, -1.7, 5.2, -0.7);
    foot.bezierCurveTo(7.6, -0.5, 9.8, -0.4, 10.7, -0.2);
    foot.bezierCurveTo(10.7, 0.3, 8.3, 0.4, 5.4, 0.7);
    foot.bezierCurveTo(7.4, 1.3, 9.3, 2.4, 9.2, 3.2);
    foot.bezierCurveTo(8.7, 4.1, 5.0, 3.8, 2.4, 2.2);
    foot.bezierCurveTo(0, 4.4, -4.8, 3.6, -5.0, 0);
    foot.closePath();
    const fg = c.createLinearGradient(-4, -4, 9, 4);
    fg.addColorStop(0, "#F9B269");
    fg.addColorStop(0.5, "#F19A50");
    fg.addColorStop(1, "#E28540");
    c.fillStyle = fg;
    c.fill(foot);
    c.lineWidth = 1.8;
    c.strokeStyle = INK;
    c.stroke(foot);
    c.save();
    c.clip(foot);
    c.strokeStyle = "rgba(190, 100, 52, 0.8)";
    c.lineWidth = 1.0;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(0.5, -1.0);
    c.lineTo(5.2, -1.5);
    c.moveTo(0.7, 0.9);
    c.lineTo(4.8, 1.1);
    c.stroke();
    c.restore();
    c.restore();
  }

  function drawPedalPlatform(c, p, alpha) {
    c.save();
    c.globalAlpha = alpha;
    c.beginPath();
    c.ellipse(p.x, p.y, 9.4, 3.5, 0, 0, TAU);
    c.fillStyle = "#12202C";
    c.fill();
    c.lineWidth = 1.6;
    c.strokeStyle = "rgba(235, 193, 122, 0.95)";
    c.stroke();
    c.beginPath();
    c.ellipse(p.x - 1.2, p.y - 0.9, 5.8, 1.1, 0, 0, TAU);
    c.fillStyle = "rgba(247, 228, 194, 0.22)";
    c.fill();
    c.restore();
  }

  function drawSideBike(c, wheelAngle, t) {
    // Contact shadow on the lane under both tyres.
    c.save();
    c.fillStyle = "rgba(3, 9, 15, 0.34)";
    c.beginPath();
    c.ellipse(1, -2, 59, 8, 0, 0, TAU);
    c.fill();
    c.restore();

    // Side-on wheels: the clearest possible "bicycle" cue.
    drawWheel(c, -36, -20, 20, wheelAngle);
    drawWheel(c, 38, -20, 20, wheelAngle);

    // Diamond frame, drawn with dark outlines so it reads on the golden lane.
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-36, -20);
      c.lineTo(2, -27);
    }, TEAL, 4.4, INK, 3.2);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(2, -27);
      c.lineTo(-7, -50);
    }, TEAL, 4.4, INK, 3.2);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-7, -50);
      c.bezierCurveTo(4, -50, 16, -50, 30, -50);
    }, TEAL_LIGHT, 4.6, INK, 3.2);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(2, -27);
      c.bezierCurveTo(10, -36, 22, -45, 30, -50);
    }, TEAL, 4.6, INK, 3.2);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(30, -50);
      c.bezierCurveTo(32, -42, 36, -30, 38, -20);
    }, TEAL_LIGHT, 4.2, INK, 3.0);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-7, -50);
      c.lineTo(-8, -57);
    }, TEAL, 3.0, INK, 2.8);

    // chainring
    c.save();
    c.beginPath();
    c.arc(2, -27, 9.2, 0, TAU);
    c.fillStyle = "#0F1C27";
    c.fill();
    c.lineWidth = 2.2;
    c.strokeStyle = "rgba(242, 211, 168, 0.95)";
    c.stroke();
    c.strokeStyle = "rgba(237, 199, 139, 0.8)";
    c.lineWidth = 1.1;
    c.lineCap = "round";
    for (let k = 0; k < 12; k++) {
      const a = (k * TAU) / 12;
      c.beginPath();
      c.moveTo(2 + Math.cos(a) * 8.7, -27 + Math.sin(a) * 8.7);
      c.lineTo(2 + Math.cos(a) * 10.7, -27 + Math.sin(a) * 10.7);
      c.stroke();
    }
    c.restore();

    // crank arms + pedals (feet are added later, on top)
    const pp = pedalPositions(t);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(2, -27);
      c.lineTo(pp.far.x, pp.far.y);
    }, "#B89A68", 2.7, INK, 2.9);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(2, -27);
      c.lineTo(pp.near.x, pp.near.y);
    }, "#D7B77F", 2.7, INK, 2.9);
    drawPedalPlatform(c, pp.far, 0.92);
    drawPedalPlatform(c, pp.near, 1);

    // handlebar stem, curved bar, leather grip and a small brass bell
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(30, -50);
      c.bezierCurveTo(31, -54, 32, -58, 32, -62);
    }, TEAL_LIGHT, 4.2, INK, 3.0);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(26, -67);
      c.bezierCurveTo(35, -71, 43, -65, 39, -60);
    }, "#EAC88E", 4.6, INK, 3.2);

    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(37, -60);
      c.lineTo(44, -58.5);
    }, "#F3E3C7", 5.8, INK, 3.3);
    c.save();
    c.beginPath();
    c.moveTo(40, -61.2);
    c.lineTo(43.2, -60.2);
    c.strokeStyle = "rgba(255, 247, 232, 0.55)";
    c.lineWidth = 1.0;
    c.lineCap = "round";
    c.stroke();
    c.restore();

    c.save();
    c.beginPath();
    c.arc(27.5, -65.2, 3.2, 0, TAU);
    c.fillStyle = "#F2CE93";
    c.fill();
    c.lineWidth = 1.4;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.arc(26.6, -66.0, 1.0, 0, TAU);
    c.fillStyle = "rgba(255, 246, 222, 0.8)";
    c.fill();
    c.restore();

    // brown leather saddle, partly hidden under the bird but visible below it
    c.save();
    c.beginPath();
    c.ellipse(-8, -57.6, 17, 4.6, 0, 0, TAU);
    c.fillStyle = "#85573D";
    c.fill();
    c.lineWidth = 2.3;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.moveTo(-19, -59.2);
    c.quadraticCurveTo(-8, -62.0, 3, -59.2);
    c.strokeStyle = "rgba(246, 207, 155, 0.45)";
    c.lineWidth = 1.1;
    c.lineCap = "round";
    c.stroke();
    c.restore();
  }

  function drawSideTail(c, t) {
    const specs = [
      { k: -1.0, color: "#E9DCC3" },
      { k: -0.5, color: "#58545E" },
      { k: 0.5, color: "#58545E" },
      { k: 1.0, color: "#E9DCC3" },
    ];
    for (let i = 0; i < specs.length; i++) {
      const k = specs[i].k;
      const color = specs[i].color;
      const flutter = Math.sin(t * 2.1 + i * 0.65) * 0.8;
      const tipX = -66 - Math.abs(k) * 2;
      const tipY = -80 + 14 * k + flutter;
      strokeTube(c, function () {
        c.beginPath();
        c.moveTo(-28, -72 + 2.2 * k);
        c.bezierCurveTo(-40, -78 + 4 * k, -52, -80 + 8 * k + flutter, tipX, tipY);
      }, color, 3.8, INK, 3.2);
      c.save();
      c.beginPath();
      c.moveTo(tipX - 5.0, tipY - 1.2 * k);
      c.lineTo(tipX, tipY);
      c.strokeStyle = color === "#E9DCC3" ? "#444852" : "#D7C19B";
      c.lineWidth = 2.2;
      c.lineCap = "round";
      c.stroke();
      c.restore();
    }
  }

  function drawSideBody(c) {
    const bodyPath = function () {
      c.beginPath();
      c.ellipse(-9, -77, 31, 23, 0, 0, TAU);
    };
    const bg = c.createRadialGradient(-22, -91, 4, -9, -77, 37);
    bg.addColorStop(0, "#FFF8EA");
    bg.addColorStop(0.42, "#FAF1DF");
    bg.addColorStop(0.77, "#F1E5CF");
    bg.addColorStop(1, "#DED0B8");
    bodyPath();
    c.fillStyle = bg;
    c.fill();
    c.lineWidth = 2.7;
    c.strokeStyle = INK;
    c.stroke();

    c.save();
    bodyPath();
    c.clip();
    const belly = c.createRadialGradient(-4, -58, 3, -4, -62, 30);
    belly.addColorStop(0, "rgba(178, 160, 138, 0.22)");
    belly.addColorStop(0.6, "rgba(178, 160, 138, 0.10)");
    belly.addColorStop(1, "rgba(178, 160, 138, 0)");
    c.fillStyle = belly;
    c.beginPath();
    c.ellipse(-3, -61, 30, 17, 0, 0, TAU);
    c.fill();
    c.strokeStyle = "rgba(157, 143, 120, 0.45)";
    c.lineWidth = 1.4;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(-24, -83);
    c.quadraticCurveTo(-19, -81, -14, -83);
    c.stroke();
    c.beginPath();
    c.moveTo(-21, -65);
    c.quadraticCurveTo(-16, -63, -11, -65);
    c.stroke();
    c.restore();
  }

  // Folded far-side wing peeking over the back of the body.
  function drawSideFarWing(c) {
    c.save();
    const p = new Path2D();
    p.moveTo(-3, -84);
    p.bezierCurveTo(-14, -95, -30, -90, -40, -70);
    p.bezierCurveTo(-32, -64, -18, -70, -6, -78);
    p.bezierCurveTo(-2, -80, -2, -82, -3, -84);
    p.closePath();
    const g = c.createLinearGradient(-35, -90, -5, -75);
    g.addColorStop(0, "#D8C9B0");
    g.addColorStop(0.45, "#F4E9D5");
    g.addColorStop(1, "#FBF4E7");
    c.fillStyle = g;
    c.fill(p);
    c.lineWidth = 2.4;
    c.strokeStyle = INK;
    c.stroke(p);
    c.save();
    c.clip(p);
    c.strokeStyle = "rgba(68, 71, 81, 0.9)";
    c.lineWidth = 2.8;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(-20, -84);
    c.quadraticCurveTo(-29, -82, -38, -72);
    c.stroke();
    c.beginPath();
    c.moveTo(-18, -79);
    c.quadraticCurveTo(-25, -76, -35, -68);
    c.stroke();
    c.strokeStyle = "rgba(255, 247, 233, 0.5)";
    c.lineWidth = 1.8;
    c.beginPath();
    c.moveTo(-8, -84);
    c.quadraticCurveTo(-18, -88, -27, -84);
    c.stroke();
    c.restore();
    c.restore();
  }

  // Orange legs pumping the two pedals. Drawn after the body so they sit on top.
  function drawSideLegs(c, t) {
    const pp = pedalPositions(t);

    // far-side leg and foot
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-12, -52);
      c.bezierCurveTo(-14, -41, pp.far.x - 2.5, pp.far.y + 4, pp.far.x - 1.0, pp.far.y);
    }, ORANGE, 3.0, INK, 3.3);
    drawFootShape(c, pp.far.x + 1.0, pp.far.y, 1.06);

    // near-side leg and foot
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(1, -54);
      c.bezierCurveTo(0, -45, pp.near.x - 2.5, pp.near.y + 4, pp.near.x - 1.0, pp.near.y);
    }, ORANGE, 3.2, INK, 3.4);
    drawFootShape(c, pp.near.x + 1.0, pp.near.y + 0.2, 1.1);
  }

  // Near wing acting as the steering arm; its dark feather tip grips the bar.
  function drawSideNearWing(c, flap) {
    c.save();
    c.translate(2, -89);
    c.rotate(flap);
    const wpath = new Path2D();
    wpath.moveTo(0, 0);
    wpath.bezierCurveTo(9, -10, 23, 0, 36, 28);
    wpath.bezierCurveTo(30, 31, 20, 24, 7, 13);
    wpath.bezierCurveTo(2, 9, 1, 4, 0, 0);
    wpath.closePath();

    const wg = c.createLinearGradient(0, 0, 36, 28);
    wg.addColorStop(0, "#FDF7EB");
    wg.addColorStop(0.55, "#F8EFDC");
    wg.addColorStop(1, "#E1D3BB");
    c.fillStyle = wg;
    c.fill(wpath);
    c.lineWidth = 2.6;
    c.strokeStyle = INK;
    c.stroke(wpath);

    c.save();
    c.clip(wpath);
    c.strokeStyle = "rgba(65, 68, 78, 0.9)";
    c.lineWidth = 2.9;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(20, 8);
    c.quadraticCurveTo(28, 14, 36, 28);
    c.stroke();
    c.beginPath();
    c.moveTo(18, 11);
    c.quadraticCurveTo(25, 16, 33, 19);
    c.stroke();
    c.beginPath();
    c.moveTo(22, 5);
    c.quadraticCurveTo(29, 8, 35, 13);
    c.stroke();
    c.strokeStyle = "rgba(255, 247, 233, 0.56)";
    c.lineWidth = 2.2;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(2, 2);
    c.quadraticCurveTo(12, 8, 22, 9);
    c.stroke();
    c.restore();
    c.restore();
  }

  function drawSideNeck(c) {
    const ng = c.createLinearGradient(12, -88, 34, -104);
    ng.addColorStop(0, "#FAF1DF");
    ng.addColorStop(1, "#F1E4D0");
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(11, -88);
      c.bezierCurveTo(18, -94, 22, -103, 32, -105);
    }, ng, 12.0, INK, 4.5);
  }

  function drawSideCrest(c) {
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(29, -107);
      c.bezierCurveTo(25, -111, 20, -113, 15, -114);
    }, "#E8D9BE", 2.6, INK, 2.8);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(27, -110);
      c.bezierCurveTo(22, -114, 18, -116, 14, -117);
    }, "#58545E", 2.3, INK, 2.8);
  }

  // Sample a Catmull-Rom spline so a scarf ribbon can be stroked with a
  // tapering width (thin strokes look like sticks; a tapered ribbon reads
  // as cloth).
  function ribbonSamples(pts, perSeg) {
    const out = [];
    const n = pts.length;
    for (let i = 0; i < n - 1; i++) {
      const p1 = pts[i];
      const p2 = pts[i + 1];
      const p0 = pts[Math.max(0, i - 1)];
      const p3 = pts[Math.min(n - 1, i + 2)];
      const c1x = p1[0] + (p2[0] - p0[0]) / 6;
      const c1y = p1[1] + (p2[1] - p0[1]) / 6;
      const c2x = p2[0] - (p3[0] - p1[0]) / 6;
      const c2y = p2[1] - (p3[1] - p1[1]) / 6;
      for (let j = i === 0 ? 0 : 1; j <= perSeg; j++) {
        const u = j / perSeg;
        const a = 1 - u;
        const x = a * a * a * p1[0] + 3 * a * a * u * c1x + 3 * a * u * u * c2x + u * u * u * p2[0];
        const y = a * a * a * p1[1] + 3 * a * a * u * c1y + 3 * a * u * u * c2y + u * u * u * p2[1];
        out.push({ x: x, y: y, s: (i + u) / (n - 1) });
      }
    }
    return out;
  }

  function drawTaperedRibbon(c, pts, w0, w1) {
    const samples = ribbonSamples(pts, 7);
    const N = samples.length;
    if (N < 2) return;
    c.save();
    c.lineCap = "round";
    c.lineJoin = "round";
    // dark contour first
    c.strokeStyle = INK;
    for (let i = 0; i < N - 1; i++) {
      const a = samples[i];
      const b = samples[i + 1];
      const w = w0 + (w1 - w0) * (a.s + b.s) / 2;
      c.lineWidth = w + 2.6;
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.stroke();
    }
    // coral cloth over the contour, narrowing to a soft fringe
    c.strokeStyle = CORAL;
    for (let i = 0; i < N - 1; i++) {
      const a = samples[i];
      const b = samples[i + 1];
      const w = w0 + (w1 - w0) * (a.s + b.s) / 2;
      c.lineWidth = w;
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.stroke();
    }
    for (let i = 0; i < N - 1; i++) {
      const a = samples[i];
      const b = samples[i + 1];
      const w = w0 + (w1 - w0) * (a.s + b.s) / 2;
      c.strokeStyle = "rgba(248, 181, 163, 0.55)";
      c.lineWidth = Math.max(0.6, w * 0.2);
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.stroke();
    }
    // two little loose threads at the tip
    const tip = samples[N - 1];
    const prev = samples[N - 2];
    const ang = Math.atan2(tip.y - prev.y, tip.x - prev.x);
    c.strokeStyle = INK;
    c.lineWidth = 2.3;
    for (const off of [-0.32, 0.26]) {
      const a2 = ang + off;
      c.beginPath();
      c.moveTo(tip.x, tip.y);
      c.lineTo(tip.x + Math.cos(a2) * 4.4, tip.y + Math.sin(a2) * 4.4);
      c.stroke();
    }
    c.strokeStyle = CORAL;
    c.lineWidth = 1.2;
    for (const off of [-0.32, 0.26]) {
      const a2 = ang + off;
      c.beginPath();
      c.moveTo(tip.x, tip.y);
      c.lineTo(tip.x + Math.cos(a2) * 4.4, tip.y + Math.sin(a2) * 4.4);
      c.stroke();
    }
    c.restore();
  }

  // Coral scarf: two cloth tails stream backwards from the collar, fluttering.
  function drawSideScarfRibbons(c, t) {
    const sets = [
      {
        ph: 0.35,
        pts: [
          [22, -98],
          [8, -102],
          [-10, -107],
          [-28, -102],
          [-46, -93],
          [-61, -82],
        ],
        amps: [0, 2.1, 3.5, 4.4, 5.0, 5.8],
        w0: 8.2,
        w1: 1.6,
      },
      {
        ph: 1.9,
        pts: [
          [21, -93],
          [6, -91],
          [-11, -85],
          [-29, -77],
          [-45, -69],
          [-56, -61],
        ],
        amps: [0, 1.8, 2.8, 3.6, 4.4, 5.2],
        w0: 7.4,
        w1: 1.3,
      },
    ];
    for (let si = 0; si < sets.length; si++) {
      const set = sets[si];
      const w = function (k) { return Math.sin(t * 3.1 + set.ph + k * 1.45); };
      const pts = set.pts.map(function (q, i) {
        return [q[0], q[1] + set.amps[i] * w(i * 0.7)];
      });
      drawTaperedRibbon(c, pts, set.w0, set.w1);
    }
  }

  function drawSideScarfCollar(c) {
    c.save();
    c.translate(23, -96);
    c.rotate(-0.15);
    c.beginPath();
    c.ellipse(0, 0, 5.6, 17.5, 0, 0, TAU);
    c.fillStyle = CORAL;
    c.fill();
    c.lineWidth = 2.4;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.ellipse(-0.6, 0, 1.9, 13.8, 0, 0, TAU);
    c.strokeStyle = "rgba(247, 172, 157, 0.55)";
    c.lineWidth = 1.0;
    c.stroke();
    c.beginPath();
    c.arc(-5.8, -3.5, 4.2, 0, TAU);
    c.fillStyle = CORAL_DARK;
    c.fill();
    c.lineWidth = 1.9;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.arc(-6.5, -4.4, 1.2, 0, TAU);
    c.fillStyle = CORAL_LIGHT;
    c.fill();
    c.restore();
  }

  function drawSidePouchAndHead(c) {
    // Huge throat pouch hanging below the bill.
    const pouch = new Path2D();
    pouch.moveTo(42, -100);
    pouch.bezierCurveTo(43, -92, 50, -85, 60, -83);
    pouch.bezierCurveTo(70, -81, 78, -86, 81, -94);
    pouch.bezierCurveTo(83, -102, 76, -107, 64, -108);
    pouch.bezierCurveTo(54, -109, 45, -105, 42, -100);
    pouch.closePath();
    const pg = c.createRadialGradient(55, -103, 3, 60, -94, 30);
    pg.addColorStop(0, "#FDC083");
    pg.addColorStop(0.42, "#F4A96C");
    pg.addColorStop(0.82, "#DE8250");
    pg.addColorStop(1, "#C76C42");
    c.fillStyle = pg;
    c.fill(pouch);
    c.lineWidth = 2.3;
    c.strokeStyle = INK;
    c.stroke(pouch);

    c.save();
    c.clip(pouch);
    c.strokeStyle = "rgba(255, 220, 169, 0.45)";
    c.lineWidth = 2.2;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(49, -95);
    c.quadraticCurveTo(61, -88, 74, -89);
    c.stroke();
    c.strokeStyle = "rgba(196, 104, 60, 0.35)";
    c.lineWidth = 3.4;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(55, -92);
    c.quadraticCurveTo(67, -84, 80, -90);
    c.stroke();
    c.restore();

    // head
    const hg = c.createRadialGradient(29, -110, 2, 35, -105, 16);
    hg.addColorStop(0, "#FFF8EA");
    hg.addColorStop(0.55, "#F9EFDC");
    hg.addColorStop(1, "#DECFB6");
    c.beginPath();
    c.ellipse(35, -105, 12.2, 10.8, 0, 0, TAU);
    c.fillStyle = hg;
    c.fill();
    c.lineWidth = 2.5;
    c.strokeStyle = INK;
    c.stroke();

    c.beginPath();
    c.ellipse(29.5, -109.5, 3.2, 2.1, -0.3, 0, TAU);
    c.fillStyle = "rgba(255, 248, 236, 0.55)";
    c.fill();
  }

  function drawSideBill(c) {
    const bill = new Path2D();
    bill.moveTo(44, -107);
    bill.bezierCurveTo(57, -112, 75, -110, 98, -103);
    bill.bezierCurveTo(82, -100.5, 63, -99.5, 47, -98.2);
    bill.bezierCurveTo(44, -99.5, 43.5, -102.5, 44, -107);
    bill.closePath();
    const bg = c.createLinearGradient(44, -104, 98, -101);
    bg.addColorStop(0, "#E87E49");
    bg.addColorStop(0.45, "#F18F51");
    bg.addColorStop(0.8, "#F6B670");
    bg.addColorStop(1, "#F6C77E");
    c.fillStyle = bg;
    c.fill(bill);
    c.lineWidth = 2.4;
    c.strokeStyle = INK;
    c.stroke(bill);

    c.save();
    c.clip(bill);
    c.strokeStyle = "rgba(255, 232, 190, 0.5)";
    c.lineWidth = 2.0;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(48, -108.0);
    c.quadraticCurveTo(72, -110.8, 91, -103.4);
    c.stroke();
    c.strokeStyle = "rgba(181, 91, 45, 0.45)";
    c.lineWidth = 2.4;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(50, -99.6);
    c.quadraticCurveTo(70, -99.2, 90, -102.4);
    c.stroke();
    c.fillStyle = "#D47140";
    c.beginPath();
    c.ellipse(94.8, -102.9, 3.8, 2.2, 0.12, 0, TAU);
    c.fill();
    c.restore();
  }

  function drawSideEye(c) {
    c.save();
    c.beginPath();
    c.arc(39.5, -104.3, 3.3, 0, TAU);
    c.fillStyle = "#152536";
    c.fill();
    c.beginPath();
    c.arc(39.0, -105.0, 1.05, 0, TAU);
    c.fillStyle = "#FFF3DD";
    c.fill();
    c.restore();
  }

  function drawSideLocal(c, t) {
    const wheelAngle = (t * BASE_SPEED) / (20 * RIG_BASE);
    const flap = 0.045 * Math.sin(t * 2.25 + 0.6);

    drawSideBike(c, wheelAngle, t);
    drawSideTail(c, t);
    drawSideBody(c);
    drawSideFarWing(c);
    drawSideLegs(c, t);
    drawSideNearWing(c, flap);
    drawSideNeck(c);
    drawSideCrest(c);
    drawSideScarfRibbons(c, t);
    drawSideScarfCollar(c);
    drawSidePouchAndHead(c);
    drawSideBill(c);
    drawSideEye(c);
  }

  /* ------------------------------------------------------------------
     Front-facing apex pose, used only at the midpoint of each turnaround.
     Because the local pose leans toward +x, mirroring it with apexDir gives
     the right lean for both turns (left->right at 0.5, right->left at 0/1).
  ------------------------------------------------------------------ */
  function drawApexWing(c, s, flap) {
    c.save();
    if (s < 0) {
      c.translate(-8, -93);
      c.scale(-1, 1);
      c.rotate(-flap);
    } else {
      c.translate(8, -93);
      c.rotate(flap);
    }
    const wpath = new Path2D();
    wpath.moveTo(0, 0);
    wpath.bezierCurveTo(8, -1, 21, 11, 23, 29);
    wpath.bezierCurveTo(18, 34, 13, 27, 5, 18);
    wpath.bezierCurveTo(1, 13, 0, 6, 0, 0);
    wpath.closePath();

    const wg = c.createLinearGradient(0, 0, 23, 29);
    wg.addColorStop(0, "#FDF7EB");
    wg.addColorStop(0.55, "#F8EFDC");
    wg.addColorStop(1, "#E1D3BB");
    c.fillStyle = wg;
    c.fill(wpath);
    c.lineWidth = 2.6;
    c.strokeStyle = INK;
    c.stroke(wpath);

    c.save();
    c.clip(wpath);
    c.strokeStyle = "rgba(65, 68, 78, 0.9)";
    c.lineWidth = 2.9;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(14, 8);
    c.quadraticCurveTo(20, 15, 23, 29);
    c.stroke();
    c.beginPath();
    c.moveTo(13, 11);
    c.quadraticCurveTo(18, 16, 22, 21);
    c.stroke();
    c.beginPath();
    c.moveTo(15, 5);
    c.quadraticCurveTo(20, 8, 22, 14);
    c.stroke();
    c.strokeStyle = "rgba(255, 247, 233, 0.56)";
    c.lineWidth = 2.2;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(2, 1);
    c.quadraticCurveTo(9, 7, 17, 9);
    c.stroke();
    c.restore();
    c.restore();
  }

  function drawApexLocal(c, t) {
    const wheelAngle = (t * BASE_SPEED) / (20 * RIG_BASE);
    const flap = 0.04 * Math.sin(t * 2.25 + 0.6);
    const swing = Math.sin((t * TAU) / 1.75) * 2.3;

    // Ground shadow.
    c.save();
    c.fillStyle = "rgba(3, 9, 15, 0.34)";
    c.beginPath();
    c.ellipse(0, -2, 46, 8.5, 0, 0, TAU);
    c.fill();
    c.restore();

    // Front wheel, foreshortened as a vertical hoop seen from the front.
    c.save();
    c.translate(0, -20);
    c.scale(0.68, 1);
    drawWheel(c, 0, 0, 20, wheelAngle);
    c.restore();

    // fork blades, crown and stem
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-4, -21);
      c.bezierCurveTo(-4, -32, -3, -43, -2, -51);
    }, TEAL, 3.6, INK, 3.0);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(4, -21);
      c.bezierCurveTo(4, -32, 3, -43, 2, -51);
    }, TEAL, 3.6, INK, 3.0);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-8, -51);
      c.lineTo(8, -51);
    }, TEAL, 4.2, INK, 3.2);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(0, -51);
      c.lineTo(0, -64);
    }, TEAL_LIGHT, 4.2, INK, 3.2);

    // Legs, tiny pedals and webbed feet, alternating up/down as the cranks turn.
    for (const s of [-1, 1]) {
      const px = s * 15;
      const py = -32 + s * swing;
      strokeTube(c, function () {
        c.beginPath();
        c.moveTo(s * 7, -61);
        c.bezierCurveTo(s * 10, -56, px - s * 2.0, py - 2.8, px, py);
      }, ORANGE, 3.1, INK, 3.4);
      c.save();
      c.beginPath();
      c.ellipse(px, py, 7.8, 3.1, 0, 0, TAU);
      c.fillStyle = "#12202C";
      c.fill();
      c.lineWidth = 1.5;
      c.strokeStyle = "rgba(235, 193, 122, 0.95)";
      c.stroke();
      c.restore();
      c.save();
      c.translate(px, py);
      c.scale(s, 1);
      drawFootShape(c, 1.0, 0, 0.9);
      c.restore();
    }

    // Frontal body.
    const bodyPath = function () {
      c.beginPath();
      c.ellipse(0, -86, 24, 26, 0, 0, TAU);
    };
    const bg = c.createRadialGradient(-7, -98, 4, 0, -86, 36);
    bg.addColorStop(0, "#FFF8EA");
    bg.addColorStop(0.42, "#FAF1DF");
    bg.addColorStop(0.77, "#F1E5CF");
    bg.addColorStop(1, "#DED0B8");
    bodyPath();
    c.fillStyle = bg;
    c.fill();
    c.lineWidth = 2.7;
    c.strokeStyle = INK;
    c.stroke();

    c.save();
    bodyPath();
    c.clip();
    const belly = c.createRadialGradient(0, -62, 3, 0, -62, 26);
    belly.addColorStop(0, "rgba(178, 160, 138, 0.22)");
    belly.addColorStop(0.6, "rgba(178, 160, 138, 0.10)");
    belly.addColorStop(1, "rgba(178, 160, 138, 0)");
    c.fillStyle = belly;
    c.beginPath();
    c.ellipse(0, -61, 23, 15, 0, 0, TAU);
    c.fill();
    c.strokeStyle = "rgba(157, 143, 120, 0.45)";
    c.lineWidth = 1.4;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(-9, -93);
    c.quadraticCurveTo(-5, -99, 0, -97);
    c.stroke();
    c.beginPath();
    c.moveTo(8, -90);
    c.quadraticCurveTo(4, -96, -1, -96);
    c.stroke();
    c.restore();

    // handlebar bow, grips and bell across the front, visible over the belly
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-31, -63);
      c.bezierCurveTo(-16, -67, 16, -67, 31, -63);
    }, "#EAC88E", 4.6, INK, 3.2);
    for (const s of [-1, 1]) {
      strokeTube(c, function () {
        c.beginPath();
        c.moveTo(s * 27, -62);
        c.lineTo(s * 37, -62);
      }, "#F3E3C7", 6.2, INK, 3.3);
      c.save();
      c.beginPath();
      c.moveTo(s * 29, -63.4);
      c.lineTo(s * 35, -63.4);
      c.strokeStyle = "rgba(255, 247, 232, 0.55)";
      c.lineWidth = 1.0;
      c.lineCap = "round";
      c.stroke();
      c.restore();
    }
    c.save();
    c.beginPath();
    c.arc(-13, -64.4, 3.1, 0, TAU);
    c.fillStyle = "#F2CE93";
    c.fill();
    c.lineWidth = 1.4;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.arc(-14.0, -65.2, 1.0, 0, TAU);
    c.fillStyle = "rgba(255, 246, 222, 0.8)";
    c.fill();
    c.restore();

    // wings gripping left and right grips
    drawApexWing(c, -1, flap);
    drawApexWing(c, 1, flap);

    // neck
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(0, -108);
      c.bezierCurveTo(0, -114, 0, -118, 1, -121);
    }, "#F6ECDB", 12.0, INK, 4.5);

    // scarf: one ribbon whirling left/back and a collar around the neck
    const ph = 0.35;
    const w = function (k) { return Math.sin(t * 3.1 + ph + k * 1.45); };
    const pts = [
      [-9, -108],
      [-22, -110 + 1.8 * w(0.4)],
      [-36, -107 + 2.7 * w(1.1)],
      [-48, -97 + 3.4 * w(1.8)],
      [-55, -84 + 4.0 * w(2.5)],
    ];
    drawTaperedRibbon(c, pts, 8.0, 1.5);

    c.save();
    c.translate(0, -108);
    c.rotate(-0.05);
    c.beginPath();
    c.ellipse(0, 0, 17.5, 5.4, 0, 0, TAU);
    c.fillStyle = CORAL;
    c.fill();
    c.lineWidth = 2.4;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.ellipse(-1, 2.2, 11.5, 1.3, 0, 0, TAU);
    c.strokeStyle = "rgba(247, 172, 157, 0.55)";
    c.lineWidth = 1.0;
    c.stroke();
    c.beginPath();
    c.arc(-5.5, -0.8, 4.1, 0, TAU);
    c.fillStyle = CORAL_DARK;
    c.fill();
    c.lineWidth = 1.9;
    c.strokeStyle = INK;
    c.stroke();
    c.beginPath();
    c.arc(-6.2, -1.7, 1.2, 0, TAU);
    c.fillStyle = CORAL_LIGHT;
    c.fill();
    c.restore();

    // crest feathers swept back from the head
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-3, -128);
      c.bezierCurveTo(-8, -131, -12, -133, -16, -134);
    }, "#E8D9BE", 2.6, INK, 2.8);
    strokeTube(c, function () {
      c.beginPath();
      c.moveTo(-1, -131);
      c.bezierCurveTo(-5, -134, -9, -136, -13, -137);
    }, "#58545E", 2.3, INK, 2.8);

    // pouch and head, with the beak projecting forward/down toward the viewer
    const pouch = new Path2D();
    pouch.moveTo(1, -113);
    pouch.bezierCurveTo(1, -105, 7, -97, 17, -94);
    pouch.bezierCurveTo(27, -91, 36, -98, 35, -109);
    pouch.bezierCurveTo(33, -120, 18, -129, 1, -113);
    pouch.closePath();
    const pg = c.createRadialGradient(12, -112, 3, 18, -103, 28);
    pg.addColorStop(0, "#FDC083");
    pg.addColorStop(0.42, "#F4A96C");
    pg.addColorStop(0.82, "#DE8250");
    pg.addColorStop(1, "#C76C42");
    c.fillStyle = pg;
    c.fill(pouch);
    c.lineWidth = 2.3;
    c.strokeStyle = INK;
    c.stroke(pouch);
    c.save();
    c.clip(pouch);
    c.strokeStyle = "rgba(255, 220, 169, 0.45)";
    c.lineWidth = 2.2;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(6, -111);
    c.quadraticCurveTo(16, -104, 27, -109);
    c.stroke();
    c.restore();

    const hg = c.createRadialGradient(-4, -128, 2, 1, -123, 16);
    hg.addColorStop(0, "#FFF8EA");
    hg.addColorStop(0.55, "#F9EFDC");
    hg.addColorStop(1, "#DECFB6");
    c.beginPath();
    c.ellipse(1, -123, 12.5, 10.6, 0, 0, TAU);
    c.fillStyle = hg;
    c.fill();
    c.lineWidth = 2.5;
    c.strokeStyle = INK;
    c.stroke();

    const bill = new Path2D();
    bill.moveTo(4, -125);
    bill.bezierCurveTo(14, -124, 26, -116, 34, -101);
    bill.bezierCurveTo(35, -93, 28, -91, 21, -96);
    bill.bezierCurveTo(12, -103, 4, -113, 4, -125);
    bill.closePath();
    const billG = c.createLinearGradient(4, -125, 34, -96);
    billG.addColorStop(0, "#E87E49");
    billG.addColorStop(0.45, "#F18F51");
    billG.addColorStop(0.8, "#F6B670");
    billG.addColorStop(1, "#F6C77E");
    c.fillStyle = billG;
    c.fill(bill);
    c.lineWidth = 2.4;
    c.strokeStyle = INK;
    c.stroke(bill);
    c.save();
    c.clip(bill);
    c.strokeStyle = "rgba(255, 232, 190, 0.5)";
    c.lineWidth = 1.9;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(7, -120);
    c.quadraticCurveTo(17, -114, 29, -100);
    c.stroke();
    c.strokeStyle = "rgba(181, 91, 45, 0.45)";
    c.lineWidth = 2.2;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(10, -104);
    c.quadraticCurveTo(19, -100, 29, -96);
    c.stroke();
    c.fillStyle = "#D47140";
    c.beginPath();
    c.ellipse(31.2, -99.2, 3.2, 2.0, 0.5, 0, TAU);
    c.fill();
    c.restore();

    // eye high on the head, looking toward the turn direction
    c.save();
    c.beginPath();
    c.arc(5.1, -128.6, 3.0, 0, TAU);
    c.fillStyle = "#152536";
    c.fill();
    c.beginPath();
    c.arc(4.7, -129.3, 0.95, 0, TAU);
    c.fillStyle = "#FFF3DD";
    c.fill();
    c.restore();
  }

  function drawSidePose(c, st, facing, sx, alpha, t) {
    if (alpha <= 0.002 || sx <= 0.02) return;
    // Stronger perspective scaling: the far arc shrinks enough that the
    // upright rider clears the top-right badge and the hero copy; the
    // foreground arc grows into the focal point.
    const s = RIG_BASE * (1 + 0.25 * st.depth);
    c.save();
    c.globalAlpha = clamp(alpha, 0, 1);
    c.translate(st.x, st.y);
    c.scale(facing * s * sx, s);
    drawSideLocal(c, t);
    c.restore();
    c.globalAlpha = 1;
  }

  function drawApexPose(c, st, dir, alpha, t) {
    if (alpha <= 0.002) return;
    const s = RIG_BASE * (1 + 0.25 * st.depth);
    c.save();
    c.globalAlpha = clamp(alpha, 0, 1);
    c.translate(st.x, st.y);
    c.scale(dir * s, s);
    drawApexLocal(c, t);
    c.restore();
    c.globalAlpha = 1;
  }

  function rigAnchor(st, info) {
    let off;
    if (info.turn) {
      if (info.r <= 0.5) off = info.oldFacing * 10 * (1 - smooth01(info.r / 0.5));
      else off = info.newFacing * 10 * smooth01((info.r - 0.5) / 0.5);
    } else {
      off = info.facing * 10;
    }
    return { x: st.x + off, y: st.y - 60 };
  }

  function drawRider(c, st, info, t) {
    const anchor = rigAnchor(st, info);

    // Soft lift behind the rider so the cream bird and teal frame pop off the lane.
    c.save();
    c.globalCompositeOperation = "lighter";
    const glow = c.createRadialGradient(anchor.x, anchor.y, 8, anchor.x, anchor.y, 90);
    const gw = 0.07 + 0.12 * Math.max(0, st.depth);
    glow.addColorStop(0, "rgba(250, 220, 168, " + gw.toFixed(3) + ")");
    glow.addColorStop(0.6, "rgba(160, 226, 210, " + (gw * 0.5).toFixed(3) + ")");
    glow.addColorStop(1, "rgba(160, 226, 210, 0)");
    c.fillStyle = glow;
    c.beginPath();
    c.arc(anchor.x, anchor.y, 90, 0, TAU);
    c.fill();
    c.restore();

    if (!info.turn) {
      drawSidePose(c, st, info.facing, 1, 1, t);
      return;
    }

    const r = info.r;
    const apexDir = info.newFacing;
    if (r < 0.5) {
      // The old profile narrows as it turns; a short cross-fade brings in the
      // front-facing apex only near the very centre of the pivot.
      const squeeze = smooth01(r / 0.5);
      const fade = smooth01((r - 0.46) / 0.04);
      drawSidePose(c, st, info.oldFacing, 1 - 0.55 * squeeze, 1 - fade, t);
      drawApexPose(c, st, apexDir, fade, t);
    } else if (r < 0.5 + 0.001) {
      drawApexPose(c, st, apexDir, 1, t);
    } else {
      // A short cross-fade hands the apex to the new mirrored profile, which
      // then unfolds to full width as it leaves the bend.
      const fade = smooth01((r - 0.5) / 0.04);
      const sxNew = 0.45 + 0.55 * smooth01((r - 0.5) / 0.5);
      drawApexPose(c, st, apexDir, 1 - fade, t);
      drawSidePose(c, st, info.newFacing, sxNew, fade, t);
    }
  }

  /* ------------------------------------------------------------------
     Composite frame
  ------------------------------------------------------------------ */
  function renderFrame(t) {
    if (!cacheReady) return;
    const v = view;
    const dpr = v.dpr;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";
    ctx.drawImage(cache, 0, 0);

    // Twinkling stars live in CSS-pixel space so they cover the whole viewport.
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawTwinkles(ctx, v, t);

    // The world-space live layer.
    ctx.setTransform(dpr * v.scale, 0, 0, dpr * v.scale, dpr * v.ox, dpr * v.oy);
    ctx.save();
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = "source-over";

    const lp = t / LAP_SECONDS;
    const lapIndex = Math.floor(lp);
    const phase = lp - lapIndex;
    const st = laneState(phase);
    const info = turnState(phase);
    const anchor = rigAnchor(st, info);

    drawMotes(ctx, t);
    drawMidGlow(ctx, phase, anchor);
    drawTurnPulse(ctx, info, anchor);
    drawTrail(ctx, phase);
    drawRider(ctx, st, info, t);
    ctx.restore();
  }

  /* ------------------------------------------------------------------
     State, controls, keyboard, loop
  ------------------------------------------------------------------ */
  const params = new URLSearchParams(window.location.search);
  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const rawSpeed = parseFloat(params.get("speed"));
  let speed = Number.isFinite(rawSpeed) ? clamp(rawSpeed, 0.25, 2.5) : 1;
  let playing = params.has("paused") ? params.get("paused") !== "1" : !reduceMotion;
  let clock = params.has("phase")
    ? clamp(parseFloat(params.get("phase")) || 0, 0, 1) * LAP_SECONDS
    : (reduceMotion ? 0.5 * LAP_SECONDS : 0);
  let dirty = true;
  let lastNow = performance.now();

  const playBtn = document.getElementById("playBtn");
  const scrub = document.getElementById("scrub");
  const midBtn = document.getElementById("midBtn");
  const lapNo = document.getElementById("lapNo");
  const pct = document.getElementById("pct");
  const speedReadout = document.getElementById("speedReadout");
  const bendBadge = document.getElementById("bendBadge");
  const speedBtns = Array.from(document.querySelectorAll("[data-speed]"));

  function displayState() {
    const lp = clock / LAP_SECONDS;
    const lap = Math.floor(lp);
    const phase = lp - lap;
    const percent = Math.round(clamp(phase, 0, 1) * 100);
    lapNo.textContent = String(lap + 1).padStart(2, "0");
    pct.textContent = percent + "%";
    const speedText =
      Math.abs(speed * 10 - Math.round(speed * 10)) < 1e-6
        ? speed.toFixed(1)
        : speed.toFixed(2);
    speedReadout.textContent = speedText + "×";
    const shown = Math.round(clamp(phase, 0, 1) * 1000);
    scrub.value = String(shown);
    scrub.style.setProperty("--p", (clamp(phase, 0, 1) * 100).toFixed(2) + "%");
    const d0 = Math.abs(phase - 0.5);
    const wrapped = Math.min(d0, 1 - d0);
    bendBadge.classList.toggle("is-live", wrapped < 0.055);
  }

  function applySpeed(next) {
    speed = next;
    speedBtns.forEach(function (b) {
      const on = Math.abs(Number(b.dataset.speed) - speed) < 1e-6;
      b.classList.toggle("is-on", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    dirty = true;
  }
  applySpeed(speed);

  function setPlaying(next) {
    playing = next;
    playBtn.dataset.state = playing ? "playing" : "paused";
    playBtn.setAttribute("aria-label", playing ? "暂停动画" : "播放动画");
    dirty = true;
    lastNow = performance.now();
  }
  playBtn.dataset.state = playing ? "playing" : "paused";
  playBtn.setAttribute("aria-label", playing ? "暂停动画" : "播放动画");

  function togglePlay() {
    setPlaying(!playing);
  }

  // Scrub within the current lap, pausing so any point can be inspected.
  function scrubTo(value) {
    const base = Math.floor(clock / LAP_SECONDS) * LAP_SECONDS;
    const frac = value >= 1000 ? 0.999999 : clamp(value / 1000, 0, 1);
    clock = base + frac * LAP_SECONDS;
    if (playing) setPlaying(false);
    else dirty = true;
  }

  function jumpToMid() {
    const base = Math.floor(clock / LAP_SECONDS) * LAP_SECONDS;
    clock = base + 0.5 * LAP_SECONDS;
    dirty = true;
  }

  let dragging = false;
  scrub.addEventListener("pointerdown", function () { dragging = true; });
  scrub.addEventListener("pointerup", function () { dragging = false; });
  scrub.addEventListener("pointercancel", function () { dragging = false; });
  scrub.addEventListener("input", function () {
    if (!dragging && playing) setPlaying(false);
    scrubTo(Number(scrub.value));
  });

  playBtn.addEventListener("click", togglePlay);
  midBtn.addEventListener("click", jumpToMid);
  speedBtns.forEach(function (btn) {
    btn.addEventListener("click", function () { applySpeed(Number(btn.dataset.speed)); });
  });

  window.addEventListener("keydown", function (e) {
    const tag = e.target && e.target.tagName ? e.target.tagName : "";
    if (tag === "INPUT" || tag === "BUTTON" || tag === "SELECT" || tag === "TEXTAREA") return;
    if (e.code === "Space") {
      e.preventDefault();
      togglePlay();
    } else if (e.key === "m" || e.key === "M") {
      e.preventDefault();
      jumpToMid();
    }
  });

  function loop(now) {
    requestAnimationFrame(loop);
    const dt = clamp((now - lastNow) / 1000, 0, 0.05);
    lastNow = now;
    if (playing) {
      clock += dt * speed;
      dirty = true;
    }
    if (playing || dirty) {
      renderFrame(clock);
      displayState();
      dirty = false;
    }
  }

  /* ------------------------------------------------------------------
     Setup / resize / self-audit hooks
  ------------------------------------------------------------------ */
  function safeSetup() {
    setupView();
    if (params.get("audit") === "1") {
      clock = 0.5 * LAP_SECONDS;
      if (playing) setPlaying(false);
      dirty = true;
    }
    renderFrame(clock);
    displayState();
    lastNow = performance.now();
  }
  safeSetup();

  let resizeQueued = false;
  function queueResize() {
    if (resizeQueued) return;
    resizeQueued = true;
    requestAnimationFrame(function () {
      resizeQueued = false;
      setupView();
      renderFrame(clock);
      displayState();
      dirty = false;
      lastNow = performance.now();
    });
  }
  window.addEventListener("resize", queueResize);
  if (window.ResizeObserver) {
    try {
      const ro = new ResizeObserver(queueResize);
      ro.observe(canvas);
    } catch (_) { /* progressive enhancement only */ }
  }

  requestAnimationFrame(loop);

  /* ------------------------------------------------------------------
     Smoothness audit (enabled with ?audit=1)
  ------------------------------------------------------------------ */
  function wrapAngle(diff) {
    let d = diff % TAU;
    if (d > Math.PI) d -= TAU;
    if (d < -Math.PI) d += TAU;
    return d;
  }

  function curvatureAt(theta) {
    const den = Math.pow(
      ORBIT_A * ORBIT_A * Math.sin(theta) ** 2 + ORBIT_B * ORBIT_B * Math.cos(theta) ** 2,
      1.5
    );
    return (ORBIT_A * ORBIT_B) / den;
  }

  function runAudit() {
    const N = 6000;
    const h = 1 / N;
    let maxPosStep = 0;
    let maxHeadingStep = 0;
    let maxHeadingSwing = 0;
    let prevHeadingStep = null;
    let anyBad = false;

    for (let i = 0; i < N; i++) {
      const a = laneState(i * h);
      const b = laneState((i + 1) * h);
      const step = Math.hypot(b.x - a.x, b.y - a.y);
      const headingStep = wrapAngle(b.heading - a.heading);
      if (!Number.isFinite(step) || !Number.isFinite(headingStep)) anyBad = true;
      maxPosStep = Math.max(maxPosStep, step);
      maxHeadingStep = Math.max(maxHeadingStep, Math.abs(headingStep));
      if (prevHeadingStep !== null) {
        maxHeadingSwing = Math.max(maxHeadingSwing, Math.abs(headingStep - prevHeadingStep));
      }
      prevHeadingStep = headingStep;
    }

    const eps = 1e-4;
    const mid = laneState(0.5);
    const m0 = laneState(0.5 - eps);
    const m1 = laneState(0.5 + eps);
    const midHeadingStep = wrapAngle(m1.heading - mid.heading);
    const midHeadingStepBefore = wrapAngle(mid.heading - m0.heading);
    const midHeadingMismatchDeg = Math.abs(midHeadingStep - midHeadingStepBefore) * (180 / Math.PI);
    const midSpeed = Math.hypot(m1.x - m0.x, m1.y - m0.y) / (2 * eps);
    const expectedSpeed = PERIMETER;
    const midArcSpeedError = Math.abs(midSpeed - expectedSpeed);

    const seamBefore = laneState(1 - eps);
    const seamAfter = laneState(eps);
    const seamPosGap = Math.hypot(seamAfter.x - seamBefore.x, seamAfter.y - seamBefore.y);
    const seamHeadingGapDeg = Math.abs(wrapAngle(seamAfter.heading - seamBefore.heading)) * (180 / Math.PI);

    const dueQuarter = laneState(0.25);

    // Side-view turnaround checks. The two screen-x extrema are exactly the
    // bends where the profile cyclist has to swing from one heading to the
    // other; the pivot apex is the middle of each window.
    const T = TURN_SPAN;
    const apexMidPhase = 0.5 - T / 2;
    const apexSeamPhase = 1 - T / 2;
    const midApex = turnState(apexMidPhase);
    const seamApex = turnState(apexSeamPhase);
    const midEnd = turnState(0.5);
    const seamCompleted = turnState(0);
    const cornerVx = Math.max(Math.abs(laneState(0).vx), Math.abs(laneState(0.5).vx));
    const clampVx = Math.abs(laneState(0.25).vx) > 0 && Math.abs(laneState(0.75).vx) > 0;
    const seamApproach = turnState(1 - eps);
    const seamProfileContinuity =
      seamApproach.turn === true &&
      seamApproach.r > 0.99 &&
      seamApproach.newFacing === -1 &&
      seamCompleted.facing === -1;
    const facingQuarterLeft = turnState(0.25).facing === -1;
    const facingThreeQuarterRight = turnState(0.75).facing === 1;
    const turnOk =
      cornerVx < 1e-4 &&
      midApex.turn === true && Math.abs(midApex.r - 0.5) < 1e-6 &&
      midApex.oldFacing === -1 && midApex.newFacing === 1 &&
      seamApex.turn === true && Math.abs(seamApex.r - 0.5) < 1e-6 &&
      seamApex.oldFacing === 1 && seamApex.newFacing === -1 &&
      midEnd.turn === false && midEnd.facing === 1 &&
      seamCompleted.turn === false && seamCompleted.facing === -1 &&
      seamProfileContinuity &&
      facingQuarterLeft && facingThreeQuarterRight &&
      clampVx;
    if (!turnOk) anyBad = true;

    let renderOk = true;
    try { renderFrame(clock); } catch (err) { renderOk = false; }

    return {
      ok: anyBad === false && renderOk,
      renderOk: renderOk,
      lapSeconds: LAP_SECONDS,
      perimeterPx: Number(PERIMETER.toFixed(3)),
      kinematics: {
        mode: "constant arc-length speed",
        maxPositionStepPx: Number(maxPosStep.toFixed(4)),
        maxHeadingStepDeg: Number((maxHeadingStep * 180 / Math.PI).toFixed(4)),
        maxHeadingStepSwingDeg: Number((maxHeadingSwing * 180 / Math.PI).toFixed(4)),
      },
      midpoint: {
        phase: 0.5,
        thetaRad: Number(mid.theta.toFixed(6)),
        x: Number(mid.x.toFixed(2)),
        y: Number(mid.y.toFixed(2)),
        headingDeg: Number(((((mid.heading * 180) / Math.PI) % 360 + 360) % 360).toFixed(2)),
        headingStepBeforeDeg: Number((midHeadingStepBefore * 180 / Math.PI).toFixed(4)),
        headingStepAfterDeg: Number((midHeadingStep * 180 / Math.PI).toFixed(4)),
        headingStepMismatchDeg: Number(midHeadingMismatchDeg.toFixed(4)),
        arcSpeedPxPerLapUnit: Number(midSpeed.toFixed(3)),
        expectedSpeedPxPerLapUnit: Number(expectedSpeed.toFixed(3)),
        arcSpeedError: Number(midArcSpeedError.toFixed(4)),
        curvature: Number(curvatureAt(mid.theta).toFixed(6)),
      },
      riderView: {
        mode: "side-elevation profile, upright (no tangent rotation)",
        facingBeforeHalf: "left",
        facingAfterHalf: "right",
        depthScale: "RIG_BASE * (1 + 0.25 * depth)",
        profilePctOfLap: Number(((1 - 2 * T) * 100).toFixed(2)),
      },
      turns: {
        midpointPivot: {
          window: [Number((0.5 - T).toFixed(4)), 0.5],
          apexPhase: Number(apexMidPhase.toFixed(4)),
          apexR: Number(midApex.r.toFixed(6)),
          oldFacing: midApex.oldFacing,
          newFacing: midApex.newFacing,
          completesAt: 0.5,
          headingAtBendDeg: Number(((mid.heading * 180) / Math.PI).toFixed(2)),
          screenVxAtBend: Number(laneState(0.5).vx.toFixed(8)),
        },
        seamPivot: {
          window: [Number((1 - T).toFixed(4)), 1.0],
          apexPhase: Number(apexSeamPhase.toFixed(4)),
          apexR: Number(seamApex.r.toFixed(6)),
          oldFacing: seamApex.oldFacing,
          newFacing: seamApex.newFacing,
          completesAt: 1.0,
          wrapsTo: 0.0,
          headingAtBendDeg: Number(((laneState(0).heading * 180) / Math.PI).toFixed(2)),
          screenVxAtBend: Number(laneState(0).vx.toFixed(8)),
        },
        checks: {
          screenXVelocityZeroAtBothBends: cornerVx < 1e-4,
          apexAtMid: Math.abs(midApex.r - 0.5) < 1e-6,
          apexAtSeam: Math.abs(seamApex.r - 0.5) < 1e-6,
          facingLeftInFrontHalf: laneState(0.25).vx < 0,
          facingRightInFarHalf: laneState(0.75).vx > 0,
          seamProfileContinuity: seamProfileContinuity,
          turnOk: turnOk,
        },
      },
      seam: {
        positionGapPxFor1eMinus4: Number(seamPosGap.toFixed(4)),
        headingGapDegFor1eMinus4: Number(seamHeadingGapDeg.toFixed(4)),
      },
      quickCheck: {
        thetaAtQuarter: Number(dueQuarter.theta.toFixed(6)),
        thetaAtMid: Number(mid.theta.toFixed(6)),
      },
    };
  }

  if (params.get("audit") === "1") {
    const result = runAudit();
    const pre = document.createElement("pre");
    pre.id = "audit-result";
    pre.hidden = true;
    pre.textContent = JSON.stringify(result, null, 2);
    document.body.appendChild(pre);
  }
})();
