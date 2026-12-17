import * as THREE from 'three';

/* --------------------------------------------------------------------------
   紫禁城 · 程序化营造
   All geometry is generated in code: walls, marble terraces, balustrades,
   hip roofs, glazed tile textures, lattice doors, plaques, bridges and lanterns.
   World axes: +x east, +z north. The palace faces south (the camera side, -z).
   -------------------------------------------------------------------------- */

const HALF_PI = Math.PI / 2;
const IdQ = new THREE.Quaternion();
const instQ = new THREE.Quaternion();

/* ----------------------------- small utilities ---------------------------- */

function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function clamp01(v) {
  return Math.min(1, Math.max(0, v));
}

function makeTexture(width, height, draw, { repeat = true, crisp = false } = {}) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  draw(ctx, width, height);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.wrapS = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  tex.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  if (crisp) {
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = false;
  }
  return tex;
}

/* ------------------------------- textures -------------------------------- */

/* Glazed roof tiles: rows of golden cylinders with dark interstices. */
function makeTileTexture() {
  return makeTexture(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#a9702d';
    ctx.fillRect(0, 0, w, h);
    const rand = seeded(817);
    const cols = 8;
    const rows = 8;
    const cw = w / cols;
    const rh = h / rows;

    // Each texture cell is one tile column segment. Vertical gradients give
    // the rounded glaze its edge / highlight / edge rhythm.
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const x = c * cw;
        const y = r * rh;
        const jitter = (rand() - 0.5) * 0.12;
        const g = ctx.createLinearGradient(x, 0, x + cw, 0);
        g.addColorStop(0, '#5c3e1c');
        g.addColorStop(0.12, '#7e5529');
        g.addColorStop(0.36, '#c79a48');
        g.addColorStop(0.52, '#d6ab5a');
        g.addColorStop(0.7, '#bd8f42');
        g.addColorStop(0.9, '#7a5227');
        g.addColorStop(1, '#57401d');
        ctx.fillStyle = g;
        ctx.fillRect(x, y, cw, rh);

        // Row-by-row variation, subtle so the roof still reads as one glaze.
        ctx.fillStyle = rand() > 0.5 ? 'rgba(255,215,150,0.05)' : 'rgba(40,24,12,0.10)';
        ctx.fillRect(x, y, cw, rh);

        // Scalloped overlap line at each tile course.
        ctx.beginPath();
        ctx.ellipse(x + cw / 2, y + rh - 2, cw / 2, 6, 0, 0, Math.PI);
        ctx.strokeStyle = `rgba(53,34,15,${0.35 + jitter})`;
        ctx.lineWidth = 3;
        ctx.stroke();

        // Little specular glint.
        ctx.beginPath();
        ctx.ellipse(x + cw * 0.52, y + rh * 0.26, cw * 0.12, rh * 0.16, 0, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(255,224,168,0.16)';
        ctx.fill();
      }
    }

    // Broad, very faint ridges that echo real tile rows.
    for (let c = 0; c < cols; c += 2) {
      ctx.fillStyle = 'rgba(45,28,12,0.20)';
      ctx.fillRect(c * cw - 1, 0, 2, h);
    }
    // Film grain.
    for (let i = 0; i < 260; i++) {
      const x = rand() * w;
      const y = rand() * h;
      ctx.fillStyle = rand() > 0.5 ? 'rgba(255,220,160,0.05)' : 'rgba(30,20,10,0.08)';
      ctx.fillRect(x, y, 1.8, 1.8);
    }
  });
}

/* Warm marble with faint veins and block joints. */
function makeMarbleTexture() {
  return makeTexture(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#e8dfcb';
    ctx.fillRect(0, 0, w, h);
    const rand = seeded(1420);
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, 'rgba(252,246,232,0.45)');
    g.addColorStop(0.55, 'rgba(226,213,190,0.20)');
    g.addColorStop(1, 'rgba(244,235,216,0.40)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Soft veining.
    for (let i = 0; i < 16; i++) {
      const x = rand() * w;
      const y = rand() * h;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.bezierCurveTo(
        x + (rand() - 0.3) * 160,
        y + (rand() - 0.5) * 60,
        x + (rand() - 0.4) * 250,
        y + (rand() - 0.4) * 120,
        x + (rand() - 0.5) * 320,
        y + (rand() - 0.5) * 160
      );
      ctx.strokeStyle = `rgba(136,119,92,${0.10 + rand() * 0.12})`;
      ctx.lineWidth = 1 + rand() * 2;
      ctx.stroke();
    }

    // Stone slab joints, staggered a little so it does not feel mechanical.
    ctx.strokeStyle = 'rgba(139,124,100,0.22)';
    ctx.lineWidth = 2;
    for (let r = 0; r < 4; r++) {
      for (let c = 0; c < 4; c++) {
        const x = c * (w / 4) + (r % 2) * (w / 8);
        const y = r * (h / 4);
        ctx.strokeRect((x % w) + 2, y + 2, w / 4 - 4, h / 4 - 4);
      }
    }

    // Speckles.
    for (let i = 0; i < 360; i++) {
      const x = rand() * w;
      const y = rand() * h;
      ctx.fillStyle = rand() > 0.5 ? 'rgba(168,150,120,0.12)' : 'rgba(255,248,232,0.22)';
      ctx.fillRect(x, y, 2, 2);
    }
  });
}

/* Courtyard paving: grey bricks in staggered courses. */
function makeGroundTexture() {
  return makeTexture(512, 512, (ctx, w, h) => {
    ctx.fillStyle = '#867c6c';
    ctx.fillRect(0, 0, w, h);
    const rand = seeded(1620);
    const bw = 64;
    const bh = 32;
    for (let row = 0; row <= h / bh; row++) {
      const offset = (row % 2) * (bw / 2);
      for (let col = -1; col <= w / bw; col++) {
        const x = col * bw + offset;
        const y = row * bh;
        const light = 0.9 + rand() * 0.2;
        const tone = Math.round(118 * light);
        ctx.fillStyle = `rgb(${tone + 8},${tone + 2},${tone - 8})`;
        ctx.fillRect(x + 2, y + 2, bw - 4, bh - 4);
        ctx.fillStyle = 'rgba(40,34,28,0.24)';
        ctx.fillRect(x, y, bw, bh);
        // Slight worn corner highlights on some bricks.
        if (rand() > 0.72) {
          ctx.fillStyle = 'rgba(188,174,148,0.15)';
          ctx.fillRect(x + 5, y + 5, bw - 16, 7);
        }
      }
    }
    for (let i = 0; i < 420; i++) {
      ctx.fillStyle = rand() > 0.5 ? 'rgba(190,176,148,0.10)' : 'rgba(35,30,24,0.14)';
      ctx.fillRect(rand() * w, rand() * h, 2, 2);
    }
  });
}

/* Gold lattice door leaves on a deep lacquer field. */
function makeLatticeTexture() {
  return makeTexture(512, 1024, (ctx, w, h) => {
    // Lacquer field.
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#30110f');
    g.addColorStop(0.6, '#3a1412');
    g.addColorStop(1, '#2b0e0c');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Outer gilded frame.
    ctx.strokeStyle = '#cda45b';
    ctx.lineWidth = 16;
    ctx.strokeRect(12, 12, w - 24, h - 24);
    ctx.strokeStyle = 'rgba(255,220,150,0.55)';
    ctx.lineWidth = 3;
    ctx.strokeRect(25, 25, w - 50, h - 50);

    // Upper lattice panel.
    const panel = { x: 40, y: 44, w: 432, h: 584 };
    ctx.fillStyle = '#0d2427';
    ctx.fillRect(panel.x, panel.y, panel.w, panel.h);
    ctx.save();
    ctx.beginPath();
    ctx.rect(panel.x, panel.y, panel.w, panel.h);
    ctx.clip();
    // Diamond lattice, drawn as two crossing families of diagonals.
    ctx.strokeStyle = 'rgba(215,175,100,0.72)';
    ctx.lineWidth = 3;
    for (let t = -640; t <= 640; t += 46) {
      ctx.beginPath();
      ctx.moveTo(panel.x + t, panel.y);
      ctx.lineTo(panel.x + t + panel.h, panel.y + panel.h);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(panel.x + t, panel.y + panel.h);
      ctx.lineTo(panel.x + t + panel.h, panel.y);
      ctx.stroke();
    }
    // Brighter heart-line and copper joints.
    ctx.strokeStyle = 'rgba(255,213,139,0.46)';
    ctx.lineWidth = 1.5;
    for (let t = -640 + 23; t <= 640; t += 46) {
      ctx.beginPath();
      ctx.moveTo(panel.x + t, panel.y);
      ctx.lineTo(panel.x + t + panel.h, panel.y + panel.h);
      ctx.stroke();
    }
    // Gold nodes at selected crossings.
    ctx.fillStyle = 'rgba(235,191,112,0.85)';
    for (let gy = 86; gy <= 600; gy += 46) {
      for (let gx = 64; gx <= 448; gx += 46) {
        ctx.beginPath();
        ctx.arc(gx, gy, 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.restore();

    // Central seam: double leaf doors meeting.
    ctx.fillStyle = '#1a0907';
    ctx.fillRect(w / 2 - 6, 50, 12, h - 110);
    ctx.strokeStyle = 'rgba(205,164,91,0.75)';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(panel.x, panel.y, panel.w, panel.h);

    // Lower carved lacquer panel with gilded studs.
    const low = { x: 40, y: 694, w: 432, h: 292 };
    ctx.fillStyle = '#4d1814';
    ctx.fillRect(low.x, low.y, low.w, low.h);
    ctx.strokeStyle = 'rgba(205,164,91,0.8)';
    ctx.lineWidth = 4;
    ctx.strokeRect(low.x, low.y, low.w, low.h);
    ctx.fillStyle = 'rgba(260,200,130,0.5)';
    for (let row = 0; row < 5; row++) {
      for (let col = 0; col < 5; col++) {
        const cx = low.x + 70 + col * 73;
        const cy = low.y + 54 + row * 56;
        const rg = ctx.createRadialGradient(cx - 4, cy - 5, 1, cx, cy, 12);
        rg.addColorStop(0, '#ffe4ad');
        rg.addColorStop(0.45, '#d6ae64');
        rg.addColorStop(1, '#835d2b');
        ctx.fillStyle = rg;
        ctx.beginPath();
        ctx.arc(cx, cy, 11, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Bottom threshold shade.
    ctx.fillStyle = 'rgba(0,0,0,0.35)';
    ctx.fillRect(0, h - 26, w, 26);
  });
}

/* A tall arched gate opening on a transparent field, used on 午门. */
function makeArchTexture() {
  return makeTexture(512, 820, (ctx, w, h) => {
    ctx.clearRect(0, 0, w, h);
    const left = 34;
    const right = w - 34;
    const spring = 464;
    const radius = (right - left) / 2;
    const bottom = h - 14;

    // Arch silhouette.
    const path = new Path2D();
    path.moveTo(left, bottom);
    path.lineTo(left, spring);
    path.arc(w / 2, spring, radius, Math.PI, Math.PI * 2, false);
    path.lineTo(right, bottom);
    path.closePath();

    // Deep lacquer interior.
    const g = ctx.createLinearGradient(0, 120, 0, bottom);
    g.addColorStop(0, '#29120e');
    g.addColorStop(0.55, '#3d1611');
    g.addColorStop(1, '#23100d');
    ctx.fillStyle = g;
    ctx.fill(path);

    ctx.save();
    ctx.clip(path);
    // Diamond lattice in the tympanum.
    const latticeTop = 250;
    const latticeBottom = 520;
    ctx.strokeStyle = 'rgba(214,172,96,0.58)';
    ctx.lineWidth = 2.5;
    for (let t = -280; t <= 280; t += 42) {
      ctx.beginPath();
      ctx.moveTo(w / 2 + t, latticeTop);
      ctx.lineTo(w / 2 + t + 270, latticeBottom);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(w / 2 + t, latticeBottom);
      ctx.lineTo(w / 2 + t + 270, latticeTop);
      ctx.stroke();
    }
    ctx.strokeStyle = 'rgba(255,211,136,0.38)';
    ctx.lineWidth = 1.5;
    for (let t = -280 + 21; t <= 280; t += 42) {
      ctx.beginPath();
      ctx.moveTo(w / 2 + t, latticeTop);
      ctx.lineTo(w / 2 + t + 270, latticeBottom);
      ctx.stroke();
    }

    // The two heavy door leaves, gold-studded.
    ctx.fillStyle = 'rgba(28,10,8,0.35)';
    ctx.fillRect(w / 2 - 4, 530, 8, bottom - 530);
    for (let row = 0; row < 6; row++) {
      for (let col = 0; col < 6; col++) {
        const cx = 60 + col * 78 + (col >= 3 ? 8 : 0);
        const cy = 566 + row * 44;
        const rg = ctx.createRadialGradient(cx - 4, cy - 4, 1, cx, cy, 10);
        rg.addColorStop(0, '#fbe2ae');
        rg.addColorStop(0.5, '#d8ae63');
        rg.addColorStop(1, '#80592b');
        ctx.fillStyle = rg;
        ctx.beginPath();
        ctx.arc(cx, cy, 9, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Stone threshold strip at the foot of the opening.
    ctx.fillStyle = 'rgba(224,212,191,0.45)';
    ctx.fillRect(0, bottom - 10, w, 10);

    // Warm doorway glow toward the centre.
    const glow = ctx.createRadialGradient(w / 2, spring, 20, w / 2, spring, radius * 1.05);
    glow.addColorStop(0, 'rgba(255,190,115,0.13)');
    glow.addColorStop(1, 'rgba(255,190,115,0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
    ctx.restore();

    // Gilded border around the arch.
    ctx.strokeStyle = '#b88849';
    ctx.lineWidth = 15;
    ctx.stroke(path);
    ctx.strokeStyle = 'rgba(255,224,160,0.72)';
    ctx.lineWidth = 4;
    ctx.stroke(path);
    ctx.strokeStyle = 'rgba(255,187,104,0.22)';
    ctx.lineWidth = 24;
    ctx.stroke(path);
  }, { repeat: false, crisp: true });
}

/* Vertical royal plaque with the hall's name written in gilded Kai script. */
function makePlaqueTexture(name) {
  return makeTexture(512, 1024, (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, '#0d2932');
    g.addColorStop(0.52, '#0a2028');
    g.addColorStop(1, '#07141b');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Double gilt border and corner bosses.
    ctx.strokeStyle = '#d3a963';
    ctx.lineWidth = 10;
    ctx.strokeRect(20, 20, w - 40, h - 40);
    ctx.strokeStyle = 'rgba(241,203,133,0.65)';
    ctx.lineWidth = 2;
    ctx.strokeRect(38, 38, w - 76, h - 76);

    ctx.fillStyle = '#d6aa63';
    for (const [x, y] of [[38, 38], [w - 38, 38], [38, h - 38], [w - 38, h - 38]]) {
      ctx.beginPath();
      ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(240,201,132,0.7)';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(x, y, 13, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Cloud-scroll motifs at the top and bottom.
    ctx.strokeStyle = 'rgba(219,178,104,0.55)';
    ctx.lineWidth = 3;
    for (const yBase of [82, h - 92]) {
      for (const dir of [-1, 1]) {
        ctx.beginPath();
        ctx.arc(w / 2 + dir * 80, yBase, 26, 0, Math.PI * 1.35);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(w / 2 + dir * 124, yBase + dir * 16, 12, 0, Math.PI * 1.2);
        ctx.stroke();
      }
    }

    const chars = [...name];
    const n = chars.length;
    const regionTop = 124;
    const regionBottom = h - 132;
    const slot = (regionBottom - regionTop) / n;
    const fontSize = Math.min(190, Math.max(120, slot * 0.76));
    ctx.font = `bold ${fontSize}px "Kaiti SC", "STKaiti", "Songti SC", "STSong", "SimSun", serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    for (let i = 0; i < n; i++) {
      const cy = regionTop + (i + 0.5) * slot;
      ctx.save();
      ctx.shadowColor = 'rgba(255,205,120,0.40)';
      ctx.shadowBlur = 14;
      const tg = ctx.createLinearGradient(0, cy - fontSize / 2, 0, cy + fontSize / 2);
      tg.addColorStop(0, '#f6d28e');
      tg.addColorStop(0.45, '#e6b867');
      tg.addColorStop(1, '#b88743');
      ctx.fillStyle = tg;
      ctx.fillText(chars[i], w / 2, cy + 40);
      ctx.restore();
      // A hairline echo beneath each glyph.
      ctx.strokeStyle = 'rgba(246,214,146,0.18)';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(w / 2, cy + 40, fontSize * 0.48, Math.PI * 0.7, Math.PI * 1.3);
      ctx.stroke();
    }
  }, { repeat: false });
}

/* Soft radial orb used by lantern halos and drifting dust. */
function makeGlowTexture() {
  return makeTexture(128, 128, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    g.addColorStop(0, 'rgba(255,244,220,1)');
    g.addColorStop(0.25, 'rgba(255,222,176,0.78)');
    g.addColorStop(0.6, 'rgba(255,194,140,0.28)');
    g.addColorStop(1, 'rgba(255,180,120,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  }, { repeat: false, crisp: true });
}

/* ----------------------- material / geometry helpers ---------------------- */

function roofHeight(W, D, r, ridgeY, eaveY, lift, x, z) {
  const ax = Math.abs(x);
  const az = Math.abs(z);
  const tZ = az / (D / 2);
  const hipRange = Math.max(1e-4, (W - r) / 2);
  const tX = Math.max(0, (ax - r / 2) / hipRange);
  const t = clamp01(Math.max(tZ, tX));
  const ex = clamp01(ax / (W / 2));
  const ez = clamp01(az / (D / 2));
  const corner = ex * ex * ez * ez;
  return ridgeY - (ridgeY - eaveY) * Math.pow(t, 0.86) + lift * corner;
}

function skirtHeight(Wl, Dl, Wt, Dt, innerY, outerY, lift, x, z) {
  const ax = Math.abs(x);
  const az = Math.abs(z);
  const tx = Wl > Wt ? clamp01((ax - Wt / 2) / ((Wl - Wt) / 2)) : 0;
  const tz = Dl > Dt ? clamp01((az - Dt / 2) / ((Dl - Dt) / 2)) : 0;
  const t = Math.max(tx, tz);
  const ex = clamp01(ax / (Wl / 2));
  const ez = clamp01(az / (Dl / 2));
  const corner = ex * ex * ez * ez;
  return innerY - (innerY - outerY) * Math.pow(t, 0.9) + lift * corner * Math.pow(t, 1.25);
}

/* Add triangle indices for an (ix, iz) grid whose normals face upward. */
function addGridTriangles(indices, nx, nz) {
  const row = nx + 1;
  for (let iz = 0; iz < nz; iz++) {
    for (let ix = 0; ix < nx; ix++) {
      const a = iz * row + ix;
      const b = a + 1;
      const c = (iz + 1) * row + ix;
      const d = c + 1;
      indices.push(a, c, b, b, c, d);
    }
  }
}

function topRoofGeometry({ W, D, r, ridgeY, eaveY, lift, nx = 24, nz = 20 }) {
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let iz = 0; iz <= nz; iz++) {
    const z = -D / 2 + (D * iz) / nz;
    const az = Math.abs(z);
    const tZ = az / (D / 2);
    for (let ix = 0; ix <= nx; ix++) {
      const x = -W / 2 + (W * ix) / nx;
      const t = clamp01(Math.max(tZ, Math.max(0, (Math.abs(x) - r / 2) / Math.max(1e-4, (W - r) / 2))));
      const y = roofHeight(W, D, r, ridgeY, eaveY, lift, x, z);
      positions.push(x, y, z);
      uvs.push(x / 1.05, t * 2.25);
    }
  }
  addGridTriangles(indices, nx, nz);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function skirtRoofGeometry({ Wl, Dl, Wt, Dt, innerY, outerY, lift, nx = 24, nz = 20 }) {
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let iz = 0; iz <= nz; iz++) {
    const z = -Dl / 2 + (Dl * iz) / nz;
    for (let ix = 0; ix <= nx; ix++) {
      const x = -Wl / 2 + (Wl * ix) / nx;
      const tx = clamp01((Math.abs(x) - Wt / 2) / Math.max(1e-4, (Wl - Wt) / 2));
      const tz = clamp01((Math.abs(z) - Dt / 2) / Math.max(1e-4, (Dl - Dt) / 2));
      const t = Math.max(tx, tz);
      const y = skirtHeight(Wl, Dl, Wt, Dt, innerY, outerY, lift, x, z);
      positions.push(x, y, z);
      uvs.push(x / 1.05, t * 2.25);
    }
  }
  addGridTriangles(indices, nx, nz);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

/* A plane whose front face looks south (-z), with upright, unmirrored UVs. */
function frontPlaneGeometry(w, h) {
  const geo = new THREE.BufferGeometry();
  const x = w / 2;
  const y = h / 2;
  geo.setAttribute('position', new THREE.Float32BufferAttribute([-x, -y, 0, x, -y, 0, x, y, 0, -x, y, 0], 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 1, 1, 0, 1], 2));
  geo.setIndex([0, 2, 1, 0, 3, 2]);
  geo.computeVertexNormals();
  return geo;
}

/* Transform a local roof-group point to root/world coordinates. */
function roofWorld(cf, x, y, z) {
  const c = Math.cos(cf.theta);
  const s = Math.sin(cf.theta);
  return new THREE.Vector3(cf.cx + x * c + z * s, cf.cy + y, cf.cz - x * s + z * c);
}

/* --------------------------- roof ridge system --------------------------- */

function buildRidgeSystem({
  roofGroup,
  cf,
  W,
  D,
  r,
  ridgeY,
  eaveY,
  lift,
  beastCount = 4,
  mat,
  collectors,
}) {
  // Central ridge bar: a low plinth bar plus a rounded ridge roll.
  const barLen = r + 0.32;
  const bar = new THREE.Mesh(new THREE.BoxGeometry(barLen, 0.22, 0.42), mat);
  bar.position.set(0, ridgeY + 0.12, 0);
  bar.castShadow = false;
  bar.receiveShadow = false;
  roofGroup.add(bar);

  const roll = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, barLen, 14), mat);
  roll.rotation.z = HALF_PI;
  roll.position.set(0, ridgeY + 0.31, 0);
  roll.castShadow = false;
  roofGroup.add(roll);

  // Hip ridges from ridge ends to the four upturned corners.
  const hipCurve = (sx, sz) => {
    const pts = [];
    for (let i = 0; i <= 8; i++) {
      const s = i / 8;
      const x = sx * (r / 2 + ((W - r) / 2) * s);
      const z = sz * (D / 2) * s;
      const y = roofHeight(W, D, r, ridgeY, eaveY, lift, x, z) + 0.12;
      pts.push(new THREE.Vector3(x, y, z));
    }
    return new THREE.CatmullRomCurve3(pts);
  };

  for (const sx of [-1, 1]) {
    for (const sz of [-1, 1]) {
      const tube = new THREE.Mesh(new THREE.TubeGeometry(hipCurve(sx, sz), 16, 0.12, 6, false), mat);
      tube.castShadow = false;
      roofGroup.add(tube);
    }
  }

  // Perimeter eave ridges, following the curved and upturned eaves.
  const edgeCurve = (fixedAxis, sign) => {
    const pts = [];
    for (let i = 0; i <= 10; i++) {
      const s = -1 + (2 * i) / 10;
      let x;
      let z;
      if (fixedAxis === 'z') {
        x = s * (W / 2);
        z = sign * (D / 2);
      } else {
        x = sign * (W / 2);
        z = s * (D / 2);
      }
      const y = roofHeight(W, D, r, ridgeY, eaveY, lift, x, z) + 0.11;
      pts.push(new THREE.Vector3(x, y, z));
    }
    return new THREE.CatmullRomCurve3(pts);
  };

  for (const sign of [-1, 1]) {
    const e1 = new THREE.Mesh(new THREE.TubeGeometry(edgeCurve('z', sign), 20, 0.10, 5, false), mat);
    const e2 = new THREE.Mesh(new THREE.TubeGeometry(edgeCurve('x', sign), 20, 0.10, 5, false), mat);
    e1.castShadow = false;
    e2.castShadow = false;
    roofGroup.add(e1);
    roofGroup.add(e2);
  }

  // Ridge finials: curled gold cones + ball bases at both ridge ends.
  const localQ = new THREE.Quaternion();
  for (const sx of [-1, 1]) {
    const ballLocal = new THREE.Vector3(sx * (r / 2 + 0.08), ridgeY + 0.35, 0);
    collectors.finialBalls.push({
      pos: roofWorld(cf, ballLocal.x, ballLocal.y, ballLocal.z),
      quat: instQ.clone(),
      scale: new THREE.Vector3(0.3, 0.3, 0.3),
    });

    localQ.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -sx * 0.42);
    const coneLocal = new THREE.Vector3(sx * (r / 2 + 0.22), ridgeY + 0.8, 0);
    const hallQ = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), cf.theta);
    collectors.finialCones.push({
      pos: roofWorld(cf, coneLocal.x, coneLocal.y, coneLocal.z),
      quat: hallQ.multiply(localQ),
      scale: new THREE.Vector3(0.32, 0.98, 0.32),
    });
  }

  // Roof ridge beasts: small upright gold figures along each hip ridge.
  const localUp = new THREE.Quaternion();
  const hallQ = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), cf.theta);
  for (let k = 0; k < beastCount; k++) {
    const s = 0.58 + (k / Math.max(1, beastCount - 1)) * 0.33;
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const x = sx * (r / 2 + ((W - r) / 2) * s);
        const z = sz * (D / 2) * s;
        const y = roofHeight(W, D, r, ridgeY, eaveY, lift, x, z) + 0.24;
        localQ.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -sx * 0.22);
        collectors.beasts.push({
          pos: roofWorld(cf, x, y, z),
          quat: hallQ.clone().multiply(localQ),
          scale: new THREE.Vector3(0.14, 0.42, 0.14),
        });
      }
    }
  }
}

/* ----------------------------- hall builder ------------------------------ */

function buildHall(root, cfg, mats, tex, collectors) {
  const {
    cx,
    cz,
    baseY = 0,
    theta = 0,
    bodyW,
    bodyD,
    wallH,
    doubleEave = false,
    name = null,
    columns = 10,
    colRadius = 0.27,
    lanterns = true,
    beasts = true,
    doors = true,
  } = cfg;

  const plinthH = 0.45;
  const wallTop = plinthH + wallH;

  const group = new THREE.Group();
  group.position.set(cx, baseY, cz);
  group.rotation.y = theta;
  root.add(group);

  // Marble plinth.
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(bodyW * 1.08, plinthH, bodyD * 1.15), mats.marble);
  plinth.position.set(0, plinthH / 2, 0);
  plinth.castShadow = true;
  plinth.receiveShadow = true;
  group.add(plinth);

  // Red lacquer body.
  const body = new THREE.Mesh(
    new THREE.BoxGeometry(bodyW, wallH, bodyD),
    mats.wall
  );
  body.position.set(0, plinthH + wallH / 2, 0);
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  // Painted frieze / architrave under the roof, plus a gilt line.
  const frieze = new THREE.Mesh(
    new THREE.BoxGeometry(bodyW + 0.55, 0.5, bodyD + 0.55),
    mats.teal
  );
  frieze.position.set(0, wallTop - 0.22, 0);
  frieze.castShadow = false;
  frieze.receiveShadow = true;
  group.add(frieze);

  const giltLine = new THREE.Mesh(
    new THREE.BoxGeometry(bodyW + 0.6, 0.08, bodyD + 0.6),
    mats.ridge
  );
  giltLine.position.set(0, wallTop - 0.52, 0);
  giltLine.castShadow = false;
  group.add(giltLine);

  // Columns, bases and doors.
  const cf = { cx, cy: baseY, cz, theta };
  const frontZ = -bodyD / 2;
  const colBottom = plinthH;
  const colHeight = wallH + 0.12;
  const colY = colBottom + colHeight / 2;

  const step = bodyW / Math.max(1, columns - 1);
  for (let i = 0; i < columns; i++) {
    const x = -bodyW / 2 + i * step;
    // Front and back rows.
    for (const zSide of [-1, 1]) {
      const lp = roofWorld(cf, x, colY, zSide * (bodyD / 2 + 0.26));
      collectors.columns.push({
        pos: lp,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(colRadius, colHeight, colRadius),
      });
      const lb = roofWorld(cf, x, plinthH + 0.11, zSide * (bodyD / 2 + 0.26));
      collectors.colBases.push({
        pos: lb,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(colRadius * 1.45, 0.22, colRadius * 1.45),
      });
    }
  }
  const sideN = Math.max(2, Math.round(bodyD / 1.7) + 1);
  for (const xSide of [-1, 1]) {
    for (let i = 0; i < sideN; i++) {
      const z = -bodyD / 2 + (bodyD * i) / (sideN - 1);
      const lp = roofWorld(cf, xSide * (bodyW / 2 + 0.26), colY, z);
      collectors.columns.push({
        pos: lp,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(colRadius, colHeight, colRadius),
      });
      const lb = roofWorld(cf, xSide * (bodyW / 2 + 0.26), plinthH + 0.11, z);
      collectors.colBases.push({
        pos: lb,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(colRadius * 1.45, 0.22, colRadius * 1.45),
      });
    }
  }

  // Lattice doors, one pair per bay.
  const bayCount = Math.max(1, columns - 1);
  const doorH = wallH * 0.55;
  const doorY = plinthH + 0.08 * wallH + doorH / 2;
  for (let i = 0; i < bayCount; i++) {
    const x = -bodyW / 2 + (i + 0.5) * step;
    const doorW = Math.min(step * 0.78, doorH * 0.62);
    const lp = roofWorld(cf, x, doorY, frontZ - 0.06);
    const hallQ = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), theta);
    const m = new THREE.Matrix4().compose(
      lp,
      hallQ,
      new THREE.Vector3(doorW, doorH, 1)
    );
    collectors.doors.push(m);
  }

  // Name plaque hanging in front of the central bay.
  if (name) {
    const plaqueH = Math.min(1.9, wallH * 0.27);
    const plaqueW = plaqueH * 0.66;
    const pTex = makePlaqueTexture(name);
    const pMat = mats.newPlaqueMaterial(pTex);
    const plaque = new THREE.Mesh(frontPlaneGeometry(plaqueW, plaqueH), pMat);
    plaque.position.set(0, wallTop - 0.12 - plaqueH / 2, frontZ - 0.56);
    plaque.castShadow = false;
    group.add(plaque);
    collectors.plaqueMaterials.push(pMat);
  }

  // Roof footprints.
  const double = !!doubleEave;
  const Wu = bodyW * (double ? 1.13 : 1.15);
  const Du = bodyD * (double ? 1.24 : 1.25);
  const r = Wu * 0.58;
  const ridgeY = wallTop + (double ? 4.35 : 2.75);
  const eaveY = wallTop + (double ? 1.15 : 0.28);
  const lift = double ? 0.8 : 0.62;

  const roofGroup = new THREE.Group();
  group.add(roofGroup);

  // Upper roof.
  const upper = new THREE.Mesh(
    topRoofGeometry({ W: Wu, D: Du, r, ridgeY, eaveY, lift }),
    mats.roof
  );
  upper.castShadow = true;
  upper.receiveShadow = true;
  roofGroup.add(upper);

  if (double) {
    const Wl = Wu * 1.2;
    const Dl = Du * 1.2;
    const Wt = Wu * 0.84;
    const Dt = Du * 0.84;
    const innerY = wallTop + 0.68;
    const outerY = wallTop - 0.12;
    const lowerLift = 0.62;

    const skirt = new THREE.Mesh(
      skirtRoofGeometry({ Wl, Dl, Wt, Dt, innerY, outerY, lift: lowerLift }),
      mats.roof
    );
    skirt.castShadow = true;
    skirt.receiveShadow = true;
    roofGroup.add(skirt);

    // Outer eave ridges of the lower roof.
    const edge = (fixedAxis, sign) => {
      const pts = [];
      for (let i = 0; i <= 10; i++) {
        const s = -1 + (2 * i) / 10;
        let x;
        let z;
        if (fixedAxis === 'z') {
          x = s * (Wl / 2);
          z = sign * (Dl / 2);
        } else {
          x = sign * (Wl / 2);
          z = s * (Dl / 2);
        }
        const y = skirtHeight(Wl, Dl, Wt, Dt, innerY, outerY, lowerLift, x, z) + 0.11;
        pts.push(new THREE.Vector3(x, y, z));
      }
      return new THREE.CatmullRomCurve3(pts);
    };
    for (const sign of [-1, 1]) {
      const e1 = new THREE.Mesh(new THREE.TubeGeometry(edge('z', sign), 20, 0.10, 5, false), mats.ridge);
      const e2 = new THREE.Mesh(new THREE.TubeGeometry(edge('x', sign), 20, 0.10, 5, false), mats.ridge);
      e1.castShadow = false;
      e2.castShadow = false;
      roofGroup.add(e1);
      roofGroup.add(e2);
    }
  }

  buildRidgeSystem({
    roofGroup,
    cf,
    W: Wu,
    D: Du,
    r,
    ridgeY,
    eaveY,
    lift,
    beastCount: double ? 4 : 3,
    mat: mats.ridge,
    collectors,
  });

  // Roof metadata, used for hanging lanterns.
  const outerD = double ? Du * 1.2 : Du;
  const outerEaveY = double ? wallTop - 0.12 : wallTop + 0.28;

  if (lanterns) {
    const lx = Math.min(bodyW * 0.36, 5.2);
    const lz = -outerD / 2 + 0.35;
    const ly = double ? wallTop - 0.34 : wallTop - 0.12;
    for (const sx of [-1, 1]) {
      const pos = roofWorld(cf, sx * lx, ly, lz);
      collectors.lanternBalls.push({
        pos,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(0.25, 0.31, 0.25),
      });
      const rodTop = Math.max(outerEaveY, ly + 0.3);
      const rodLen = Math.max(0.25, rodTop - ly + 0.08);
      const rodPos = roofWorld(cf, sx * lx, ly + rodLen / 2, lz);
      collectors.lanternRods.push({
        pos: rodPos,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(0.035, rodLen, 0.035),
      });
      collectors.lanternPositions.push(pos);
    }
  }

  return { group, roof: { outerD, outerEaveY, ridgeY, eaveY, lift } };
}

/* --------------------------- terrace builder ----------------------------- */

function addTerrace(
  root,
  mats,
  collectors,
  {
    cx,
    cz,
    width,
    depth,
    tiers = 3,
    tierH = 1.1,
    shrink = 1.8,
    stairW = 8.4,
    stairs = true,
    steps = 8,
  }
) {
  const group = new THREE.Group();
  group.position.set(cx, 0, cz);
  root.add(group);

  const a = staircaseWidth(width, tiers, shrink, stairW);
  const gapHalf = stairs ? a / 2 + 0.55 : 0;

  let topY = 0;
  for (let tier = 0; tier < tiers; tier++) {
    const W = width - shrink * tier;
    const D = depth - shrink * tier;
    const box = new THREE.Mesh(new THREE.BoxGeometry(W, tierH, D), mats.marble);
    box.position.set(0, topY + tierH / 2, 0);
    box.castShadow = true;
    box.receiveShadow = true;
    group.add(box);
    topY += tierH;

    // Balustrade around the exposed terrace rim.
    const railInset = 0.18;
    const railY = topY + 0.72;
    const sideX = W / 2 - railInset;
    const frontZ = -D / 2 + railInset;
    const backZ = D / 2 - railInset;

    const railMat = mats.marble;
    const addRail = (boxW, boxD, x, z) => {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(boxW, 0.12, boxD), railMat);
      bar.position.set(x, railY, z);
      bar.castShadow = false;
      bar.receiveShadow = true;
      group.add(bar);
    };

    // Front rail split around the central stair.
    if (gapHalf > 0) {
      const leftLen = sideX - gapHalf;
      if (leftLen > 0.4) {
        addRail(leftLen, 0.16, -(gapHalf + leftLen / 2), frontZ);
        addRail(leftLen, 0.16, gapHalf + leftLen / 2, frontZ);
      }
    } else {
      addRail(W - 0.5, 0.16, 0, frontZ);
    }
    // Side rails.
    addRail(0.16, D - 0.4, -sideX, 0);
    addRail(0.16, D - 0.4, sideX, 0);
    // Back rail.
    addRail(W - 0.5, 0.16, 0, backZ);

    // Posts along the perimeter.
    const spacing = 1.35;
    const addPost = (x, z, yTop = topY) => {
      const pos = new THREE.Vector3(cx + x, yTop + 0.5, cz + z);
      collectors.posts.push({
        pos,
        quat: IdQ.clone(),
        scale: new THREE.Vector3(0.10, 1.0, 0.10),
      });
      collectors.caps.push({
        pos: new THREE.Vector3(cx + x, yTop + 1.0, cz + z),
        quat: IdQ.clone(),
        scale: new THREE.Vector3(0.13, 0.13, 0.13),
      });
    };

    const nFront = Math.max(2, Math.round((W - 0.4) / spacing));
    for (let i = 0; i <= nFront; i++) {
      const x = -sideX + 0.2 + ((W - 0.4) * i) / nFront;
      if (gapHalf > 0 && Math.abs(x) < gapHalf) continue;
      addPost(x, frontZ);
    }
    const nSide = Math.max(2, Math.round((D - 0.4) / spacing));
    for (let i = 0; i <= nSide; i++) {
      const z = -D / 2 + 0.2 + ((D - 0.4) * i) / nSide;
      addPost(-sideX, z);
      addPost(sideX, z);
    }
    for (let i = 0; i <= nFront; i++) {
      const x = -sideX + 0.2 + ((W - 0.4) * i) / nFront;
      addPost(x, backZ);
    }
  }

  // Central descending staircase, projecting slightly beyond the lowest tier.
  if (stairs) {
    const topD = depth - shrink * (tiers - 1);
    const topFront = -topD / 2;
    const stepDepth = 0.55;
    const startZ = topFront - 0.35;
    const stairMat = mats.marble;
    for (let i = 0; i < steps; i++) {
      const h = topY * (1 - (i + 1) / (steps + 1));
      const z = startZ - i * stepDepth + stepDepth / 2 - 0.2;
      const box = new THREE.Mesh(new THREE.BoxGeometry(a, h, stepDepth), stairMat);
      box.position.set(0, h / 2, z);
      box.castShadow = true;
      box.receiveShadow = true;
      group.add(box);

      // Short balustrade posts flanking each step.
      for (const sx of [-1, 1]) {
        const px = sx * (a / 2 + 0.24);
        const pz = z;
        collectors.posts.push({
          pos: new THREE.Vector3(cx + px, h + 0.32, cz + pz),
          quat: IdQ.clone(),
          scale: new THREE.Vector3(0.085, 0.64, 0.085),
        });
        collectors.caps.push({
          pos: new THREE.Vector3(cx + px, h + 0.64, cz + pz),
          quat: IdQ.clone(),
          scale: new THREE.Vector3(0.11, 0.11, 0.11),
        });
      }
    }
  }

  return { group, topY };
}

function staircaseWidth(width, tiers, shrink, requested) {
  const topW = width - shrink * (tiers - 1);
  return Math.max(4.8, Math.min(requested, topW * 0.32));
}

/* -------------------------- Meridian Gate (午门) --------------------------- */

function addMeridianGate(root, mats, tex, collectors) {
  const gateZ = -40;

  // Stone foot, crimson rampart, three great arched portals.
  const stone = new THREE.Mesh(new THREE.BoxGeometry(20.8, 1.0, 10.8), mats.marble);
  stone.position.set(0, 0.5, gateZ);
  stone.castShadow = true;
  stone.receiveShadow = true;
  root.add(stone);

  const base = new THREE.Mesh(new THREE.BoxGeometry(20, 5.2, 10), mats.wall);
  base.position.set(0, 3.6, gateZ);
  base.castShadow = true;
  base.receiveShadow = true;
  root.add(base);

  const topGilt = new THREE.Mesh(new THREE.BoxGeometry(20.2, 0.14, 10.2), mats.ridge);
  topGilt.position.set(0, 6.27, gateZ);
  root.add(topGilt);

  // Arch planes sit just in front (south) of the rampart face at z = gateZ - 5.
  const archZ = gateZ - 5.03;
  const arches = [
    { x: -5.5, w: 3.1, h: 4.0, y: 3.55 },
    { x: 0, w: 4.2, h: 4.8, y: 3.8 },
    { x: 5.5, w: 3.1, h: 4.0, y: 3.55 },
  ];
  for (const a of arches) {
    const plane = new THREE.Mesh(frontPlaneGeometry(a.w, a.h), mats.arch);
    plane.position.set(a.x, a.y, archZ);
    plane.castShadow = false;
    root.add(plane);
  }

  // The central two-tier gate tower.
  buildHall(
    root,
    {
      cx: 0,
      cz: gateZ,
      baseY: 6.2,
      bodyW: 18,
      bodyD: 6.5,
      wallH: 3.2,
      doubleEave: true,
      name: '午门',
      columns: 10,
      colRadius: 0.26,
      lanterns: true,
    },
    mats,
    tex,
    collectors
  );

  // U-shaped wings extending south, roofed along their length.
  const wingZ = -44;
  const wingLen = 16;
  const wingWidthX = 14;
  const wingWallTop = 5.2;
  const wingRoofEaveY = wingWallTop + 0.34;
  const wingRoofRidgeY = wingWallTop + 3.15;
  const wingRoofLift = 0.62;
  const wingW = wingLen * 1.16;
  const wingD = wingWidthX * 1.16;
  const wingR = wingW * 0.58;

  for (const sx of [-1, 1]) {
    const cx = sx * 17.5;

    // Wing base: stone foot and long crimson wall.
    const wStone = new THREE.Mesh(new THREE.BoxGeometry(14.6, 1.0, 16.6), mats.marble);
    wStone.position.set(cx, 0.5, wingZ);
    wStone.castShadow = true;
    wStone.receiveShadow = true;
    root.add(wStone);

    const wBody = new THREE.Mesh(new THREE.BoxGeometry(14, 4.2, 16), mats.wall);
    wBody.position.set(cx, 3.1, wingZ);
    wBody.castShadow = true;
    wBody.receiveShadow = true;
    root.add(wBody);

    // Frieze band and gilt line along the wing at roof level.
    const wFrieze = new THREE.Mesh(new THREE.BoxGeometry(14.5, 0.45, 16.5), mats.teal);
    wFrieze.position.set(cx, wingWallTop - 0.15, wingZ);
    root.add(wFrieze);
    const wGilt = new THREE.Mesh(new THREE.BoxGeometry(14.6, 0.08, 16.6), mats.ridge);
    wGilt.position.set(cx, wingWallTop - 0.43, wingZ);
    root.add(wGilt);

    // Wing roof: ridge runs north-south, i.e. rotate the standard roof 90°.
    const roofGroup = new THREE.Group();
    roofGroup.position.set(cx, 0, wingZ);
    roofGroup.rotation.y = HALF_PI;
    root.add(roofGroup);

    const roofMesh = new THREE.Mesh(
      topRoofGeometry({
        W: wingW,
        D: wingD,
        r: wingR,
        ridgeY: wingRoofRidgeY,
        eaveY: wingRoofEaveY,
        lift: wingRoofLift,
      }),
      mats.roof
    );
    roofMesh.castShadow = true;
    roofMesh.receiveShadow = true;
    roofGroup.add(roofMesh);

    const cf = { cx, cy: 0, cz: wingZ, theta: HALF_PI };
    buildRidgeSystem({
      roofGroup,
      cf,
      W: wingW,
      D: wingD,
      r: wingR,
      ridgeY: wingRoofRidgeY,
      eaveY: wingRoofEaveY,
      lift: wingRoofLift,
      beastCount: 3,
      mat: mats.ridge,
      collectors,
    });

    // South-end watch pavilion sitting on the wing.
    buildHall(
      root,
      {
        cx,
        cz: -49.0,
        baseY: wingWallTop,
        bodyW: 8,
        bodyD: 5.0,
        wallH: 3.0,
        doubleEave: true,
        name: sx < 0 ? '西阙' : '东阙',
        columns: 6,
        colRadius: 0.22,
        lanterns: true,
        beasts: true,
      },
      mats,
      tex,
      collectors
    );
  }
}

/* ------------------------ Corner watchtowers ----------------------------- */

function addCornerTower(root, mats, tex, collectors, cx, cz) {
  const stone = new THREE.Mesh(new THREE.BoxGeometry(8.8, 1.0, 8.8), mats.marble);
  stone.position.set(cx, 0.5, cz);
  stone.castShadow = true;
  stone.receiveShadow = true;
  root.add(stone);

  const base = new THREE.Mesh(new THREE.BoxGeometry(8.2, 4.0, 8.2), mats.wall);
  base.position.set(cx, 3.0, cz);
  base.castShadow = true;
  base.receiveShadow = true;
  root.add(base);

  const gilt = new THREE.Mesh(new THREE.BoxGeometry(8.4, 0.15, 8.4), mats.ridge);
  gilt.position.set(cx, 5.05, cz);
  root.add(gilt);

  buildHall(
    root,
    {
      cx,
      cz,
      baseY: 5.0,
      bodyW: 6.2,
      bodyD: 6.2,
      wallH: 3.0,
      doubleEave: true,
      columns: 6,
      colRadius: 0.22,
      lanterns: false,
      beasts: true,
    },
    mats,
    tex,
    collectors
  );
}

/* ------------------------------ bridges ----------------------------------- */

function bridgeDeckGeometry(w, zMin, zMax, thickness = 0.28) {
  // A gently arched stone deck ribbon; the railings supply the visual thickness.
  const n = 22;
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const z = zMin + (zMax - zMin) * t;
    const y = 0.3 + 0.72 * Math.sin(Math.PI * t);
    for (let j = 0; j <= 2; j++) {
      const x = -w / 2 + (w * j) / 2;
      positions.push(x, y, z);
      uvs.push((x + w / 2) / w * 2, t * 2);
    }
  }
  addGridTriangles(indices, 2, n);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function addBridges(root, mats, collectors) {
  const zMin = -66.2;
  const zMax = -53.2;
  const bridgeXs = [-16, -8, 0, 8, 16];
  const width = 3.25;
  const deckY = (z) => {
    const t = (z - zMin) / (zMax - zMin);
    return 0.3 + 0.72 * Math.sin(Math.PI * clamp01(t));
  };

  for (const cx of bridgeXs) {
    const deck = new THREE.Mesh(bridgeDeckGeometry(width, zMin, zMax), mats.bridgeDeck);
    deck.position.set(cx, 0, 0);
    deck.castShadow = false;
    deck.receiveShadow = true;
    root.add(deck);

    // Curved rails running along both edges.
    for (const sx of [-1, 1]) {
      const pts = [];
      for (let i = 0; i <= 12; i++) {
        const z = zMin + ((zMax - zMin) * i) / 12;
        pts.push(new THREE.Vector3(cx + sx * (width / 2 - 0.16), deckY(z) + 0.86, z));
      }
      const rail = new THREE.Mesh(
        new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 26, 0.10, 6, false),
        mats.marble
      );
      rail.castShadow = false;
      rail.receiveShadow = true;
      root.add(rail);
    }

    // Posts and finials on both sides.
    const count = 13;
    for (let i = 0; i <= count; i++) {
      const z = zMin + 0.4 + ((zMax - zMin - 0.8) * i) / count;
      const y = deckY(z);
      for (const sx of [-1, 1]) {
        const x = cx + sx * (width / 2 - 0.16);
        collectors.posts.push({
          pos: new THREE.Vector3(x, y + 0.48, z),
          quat: IdQ.clone(),
          scale: new THREE.Vector3(0.09, 0.9, 0.09),
        });
        collectors.caps.push({
          pos: new THREE.Vector3(x, y + 0.9, z),
          quat: IdQ.clone(),
          scale: new THREE.Vector3(0.12, 0.12, 0.12),
        });
      }
    }
  }
}

/* ------------------------- outer walls & galleries ------------------------ */

function addOuterWalls(root, mats) {
  // Side ramparts with gilded tile caps.
  for (const sx of [-1, 1]) {
    const cx = sx * 40;
    const stone = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.0, 103), mats.marble);
    stone.position.set(cx, 0.5, 19.5);
    stone.receiveShadow = true;
    root.add(stone);

    const wall = new THREE.Mesh(new THREE.BoxGeometry(1.25, 5.5, 102.5), mats.wall);
    wall.position.set(cx, 3.75, 19.5);
    wall.castShadow = true;
    wall.receiveShadow = true;
    root.add(wall);

    const cap = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.42, 102.7), mats.wallCap);
    cap.position.set(cx, 6.66, 19.5);
    cap.castShadow = false;
    root.add(cap);
  }

  // Rear rampart.
  const rearStone = new THREE.Mesh(new THREE.BoxGeometry(80.8, 1.0, 1.8), mats.marble);
  rearStone.position.set(0, 0.5, 70.5);
  rearStone.receiveShadow = true;
  root.add(rearStone);

  const rearWall = new THREE.Mesh(new THREE.BoxGeometry(80.6, 5.5, 1.25), mats.wall);
  rearWall.position.set(0, 3.75, 70.5);
  rearWall.castShadow = true;
  rearWall.receiveShadow = true;
  root.add(rearWall);

  const rearCap = new THREE.Mesh(new THREE.BoxGeometry(80.8, 0.42, 1.8), mats.wallCap);
  rearCap.position.set(0, 6.66, 70.5);
  root.add(rearCap);
}

/* ------------------------- landmark buildings ---------------------------- */

function addMainAxis(root, mats, tex, collectors) {
  const addHall = (cfg) => buildHall(root, cfg, mats, tex, collectors);

  // 太和殿 terrace: the great three-tier marble 须弥座.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: 2,
    width: 30,
    depth: 24,
    tiers: 3,
    tierH: 1.1,
    shrink: 1.8,
    stairW: 8.4,
    steps: 8,
  });
  addHall({
    cx: 0,
    cz: 2,
    baseY: 3.3,
    bodyW: 18,
    bodyD: 9,
    wallH: 7.2,
    doubleEave: true,
    name: '太和殿',
    columns: 12,
    colRadius: 0.3,
    lanterns: true,
  });

  // 中和殿.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: 21.5,
    width: 21,
    depth: 15,
    tiers: 2,
    tierH: 0.65,
    shrink: 1.2,
    stairW: 5.6,
    steps: 5,
  });
  addHall({
    cx: 0,
    cz: 21.5,
    baseY: 1.3,
    bodyW: 12,
    bodyD: 7,
    wallH: 5.2,
    doubleEave: true,
    name: '中和殿',
    columns: 8,
    colRadius: 0.26,
    lanterns: true,
  });

  // 保和殿.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: 37,
    width: 24,
    depth: 16,
    tiers: 2,
    tierH: 0.65,
    shrink: 1.5,
    stairW: 6.2,
    steps: 5,
  });
  addHall({
    cx: 0,
    cz: 37,
    baseY: 1.3,
    bodyW: 14,
    bodyD: 8,
    wallH: 5.6,
    doubleEave: true,
    name: '保和殿',
    columns: 10,
    colRadius: 0.27,
    lanterns: true,
  });

  // 乾清宫.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: 50.5,
    width: 16.5,
    depth: 10,
    tiers: 1,
    tierH: 0.6,
    stairW: 5.2,
    steps: 4,
  });
  addHall({
    cx: 0,
    cz: 50.5,
    baseY: 0.6,
    bodyW: 13,
    bodyD: 7,
    wallH: 4.2,
    doubleEave: false,
    name: '乾清宫',
    columns: 8,
    colRadius: 0.24,
    lanterns: true,
  });

  // 坤宁宫.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: 61.5,
    width: 16.5,
    depth: 10,
    tiers: 1,
    tierH: 0.6,
    stairW: 5.2,
    steps: 4,
  });
  addHall({
    cx: 0,
    cz: 61.5,
    baseY: 0.6,
    bodyW: 13,
    bodyD: 7,
    wallH: 4.2,
    doubleEave: false,
    name: '坤宁宫',
    columns: 8,
    colRadius: 0.24,
    lanterns: true,
  });

  // 太和门: the great gate before the Supreme Harmony courtyard.
  addTerrace(root, mats, collectors, {
    cx: 0,
    cz: -21.5,
    width: 27.5,
    depth: 12,
    tiers: 1,
    tierH: 0.5,
    stairW: 6.4,
    steps: 6,
  });
  addHall({
    cx: 0,
    cz: -21.5,
    baseY: 0.5,
    bodyW: 18,
    bodyD: 5.4,
    wallH: 4.1,
    doubleEave: true,
    name: '太和门',
    columns: 10,
    colRadius: 0.26,
    lanterns: true,
  });

  // Side halls flanking the great courtyard (体仁阁 / 弘义阁), and a
  // quieter pair deeper along the axis.
  const sideHalls = [
    { cx: 23.5, cz: 4.5, theta: HALF_PI, len: 15, thick: 7.2, wallH: 4.0, name: '体仁阁', terraceW: 10.8, terraceD: 19.2 },
    { cx: -23.5, cz: 4.5, theta: -HALF_PI, len: 15, thick: 7.2, wallH: 4.0, name: '弘义阁', terraceW: 10.8, terraceD: 19.2 },
    { cx: 23.5, cz: 23.5, theta: HALF_PI, len: 12, thick: 6.6, wallH: 3.8, name: null, terraceW: 9.6, terraceD: 16.2 },
    { cx: -23.5, cz: 23.5, theta: -HALF_PI, len: 12, thick: 6.6, wallH: 3.8, name: null, terraceW: 9.6, terraceD: 16.2 },
  ];

  for (const s of sideHalls) {
    addTerrace(root, mats, collectors, {
      cx: s.cx,
      cz: s.cz,
      width: s.terraceW,
      depth: s.terraceD,
      tiers: 1,
      tierH: 0.55,
      shrink: 0,
      stairs: false,
    });
    addHall({
      cx: s.cx,
      cz: s.cz,
      baseY: 0.55,
      theta: s.theta,
      bodyW: s.len,
      bodyD: s.thick,
      wallH: s.wallH,
      doubleEave: false,
      name: s.name,
      columns: 8,
      colRadius: 0.22,
      lanterns: true,
    });
  }

  // Long roofed galleries lining the east and west sides of the courtyards.
  for (const sx of [-1, 1]) {
    addHall({
      cx: sx * 34.5,
      cz: 5,
      baseY: 0.0,
      theta: sx > 0 ? HALF_PI : -HALF_PI,
      bodyW: 58,
      bodyD: 6.2,
      wallH: 3.2,
      doubleEave: false,
      columns: 16,
      colRadius: 0.22,
      lanterns: false,
      beasts: false,
      doors: true,
    });
  }
}

/* ----------------------------- root assembly ----------------------------- */

export function buildPalace() {
  const root = new THREE.Group();

  const roofTex = makeTileTexture();
  const marbleTex = makeMarbleTexture();
  const groundTex = makeGroundTexture();
  const latticeTex = makeLatticeTexture();
  const archTex = makeArchTexture();
  const glowTex = makeGlowTexture();
  const bridgeTex = marbleTex;

  groundTex.repeat.set(40, 44);

  const mats = {
    roof: new THREE.MeshStandardMaterial({
      map: roofTex,
      color: 0xffffff,
      roughness: 0.5,
      metalness: 0.26,
      side: THREE.DoubleSide,
    }),
    ridge: new THREE.MeshStandardMaterial({
      color: 0xd7ac61,
      roughness: 0.34,
      metalness: 0.48,
    }),
    wall: new THREE.MeshStandardMaterial({
      color: 0x9a3428,
      roughness: 0.72,
      metalness: 0.02,
    }),
    wallCap: new THREE.MeshStandardMaterial({
      color: 0xc99a46,
      roughness: 0.5,
      metalness: 0.28,
    }),
    teal: new THREE.MeshStandardMaterial({
      color: 0x183f40,
      roughness: 0.62,
      metalness: 0.04,
    }),
    marble: new THREE.MeshStandardMaterial({
      map: marbleTex,
      color: 0xffffff,
      roughness: 0.72,
      metalness: 0.02,
    }),
    bridgeDeck: new THREE.MeshStandardMaterial({
      map: bridgeTex,
      color: 0xf6efe2,
      roughness: 0.7,
      metalness: 0.02,
      side: THREE.DoubleSide,
    }),
    column: new THREE.MeshStandardMaterial({
      color: 0xa23b2c,
      roughness: 0.6,
      metalness: 0.03,
    }),
    post: new THREE.MeshStandardMaterial({
      map: marbleTex,
      color: 0xf8f1e5,
      roughness: 0.7,
    }),
    door: new THREE.MeshStandardMaterial({
      map: latticeTex,
      roughness: 0.55,
      metalness: 0.15,
      emissive: new THREE.Color('#ffc27a'),
      emissiveMap: latticeTex,
      emissiveIntensity: 0.3,
      side: THREE.FrontSide,
    }),
    arch: new THREE.MeshStandardMaterial({
      map: archTex,
      transparent: false,
      alphaTest: 0.08,
      roughness: 0.6,
      metalness: 0.1,
      emissive: new THREE.Color('#ffba72'),
      emissiveMap: archTex,
      emissiveIntensity: 0.3,
      side: THREE.FrontSide,
    }),
    lantern: new THREE.MeshStandardMaterial({
      color: 0xa9241d,
      roughness: 0.55,
      metalness: 0.05,
      emissive: new THREE.Color('#ff7c3d'),
      emissiveIntensity: 0.7,
    }),
    lanternRod: new THREE.MeshStandardMaterial({
      color: 0xd8ae64,
      roughness: 0.35,
      metalness: 0.5,
    }),
    ground: new THREE.MeshStandardMaterial({
      map: groundTex,
      color: 0xffffff,
      roughness: 0.95,
      metalness: 0.0,
    }),
  };

  mats.newPlaqueMaterial = (texture) => new THREE.MeshStandardMaterial({
    map: texture,
    roughness: 0.5,
    metalness: 0.2,
    emissive: new THREE.Color('#ffd089'),
    emissiveMap: texture,
    emissiveIntensity: 0.25,
    side: THREE.FrontSide,
  });

  const collectors = {
    columns: [],
    colBases: [],
    posts: [],
    caps: [],
    doors: [],
    beasts: [],
    finialBalls: [],
    finialCones: [],
    lanternBalls: [],
    lanternRods: [],
    lanternPositions: [],
    plaqueMaterials: [],
  };

  // Courtyard paving plane.
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(260, 320), mats.ground);
  ground.rotation.x = -HALF_PI;
  ground.position.set(0, 0, 25);
  ground.receiveShadow = true;
  ground.castShadow = false;
  root.add(ground);

  // Paved axial approach strips between the main courtyards.
  const pathMat = new THREE.MeshStandardMaterial({
    map: marbleTex,
    color: 0xfff7ea,
    roughness: 0.68,
  });
  for (const [z0, z1] of [[-35, -27], [-16, -10], [-7, -3]]) {
    const strip = new THREE.Mesh(new THREE.PlaneGeometry(5.2, z1 - z0), pathMat);
    strip.rotation.x = -HALF_PI;
    strip.position.set(0, 0.015, (z0 + z1) / 2);
    strip.receiveShadow = true;
    root.add(strip);
  }

  // River banks: pale stone embankments on either side of the 金水河.
  for (const zBank of [-64.15, -52.85]) {
    const bank = new THREE.Mesh(new THREE.BoxGeometry(93, 0.28, 0.8), mats.marble);
    bank.position.set(0, 0.14, zBank);
    bank.castShadow = false;
    bank.receiveShadow = true;
    root.add(bank);
  }

  // Palace components.
  addMeridianGate(root, mats, { roofTex, marbleTex }, collectors);
  addBridges(root, mats, collectors);
  addMainAxis(root, mats, { roofTex, marbleTex }, collectors);
  addOuterWalls(root, mats);
  addCornerTower(root, mats, { roofTex, marbleTex }, collectors, -36.5, -30.6);
  addCornerTower(root, mats, { roofTex, marbleTex }, collectors, 36.5, -30.6);
  addCornerTower(root, mats, { roofTex, marbleTex }, collectors, -36.5, 67.0);
  addCornerTower(root, mats, { roofTex, marbleTex }, collectors, 36.5, 67.0);

  // ------- instanced detail meshes ------- //
  const unitCylinder = new THREE.CylinderGeometry(1, 1, 1, 12, 1);
  const unitCone = new THREE.ConeGeometry(1, 1, 10, 1);
  const unitSphere = new THREE.SphereGeometry(1, 14, 10);
  const unitDoor = frontPlaneGeometry(1, 1);

  const makeInstances = (geometry, material, list, { cast = false, receive = false } = {}) => {
    if (!list.length) return null;
    const mesh = new THREE.InstancedMesh(geometry, material, list.length);
    const m = new THREE.Matrix4();
    for (let i = 0; i < list.length; i++) {
      const inst = list[i];
      if (inst instanceof THREE.Matrix4) {
        mesh.setMatrixAt(i, inst);
      } else {
        m.compose(inst.pos, inst.quat || IdQ, inst.scale);
        mesh.setMatrixAt(i, m);
      }
    }
    mesh.instanceMatrix.needsUpdate = true;
    mesh.castShadow = cast;
    mesh.receiveShadow = receive;
    mesh.frustumCulled = false;
    return mesh;
  };

  const columns = makeInstances(unitCylinder, mats.column, collectors.columns);
  const colBases = makeInstances(unitCylinder, mats.post, collectors.colBases);
  const posts = makeInstances(unitCylinder, mats.post, collectors.posts);
  const caps = makeInstances(unitSphere, mats.post, collectors.caps);
  const doors = makeInstances(unitDoor, mats.door, collectors.doors);
  const beasts = makeInstances(unitCone, mats.ridge, collectors.beasts);
  const finialBalls = makeInstances(unitSphere, mats.ridge, collectors.finialBalls);
  const finialCones = makeInstances(unitCone, mats.ridge, collectors.finialCones);
  const lanternBalls = makeInstances(unitSphere, mats.lantern, collectors.lanternBalls);
  const lanternRods = makeInstances(unitCylinder, mats.lanternRod, collectors.lanternRods);

  for (const m of [columns, colBases, posts, caps, doors, beasts, finialBalls, finialCones, lanternBalls, lanternRods]) {
    if (m) root.add(m);
  }

  return {
    root,
    mats,
    textures: { roofTex, marbleTex, groundTex, latticeTex, archTex, glowTex },
    lanternPositions: collectors.lanternPositions,
    plaqueMaterials: collectors.plaqueMaterials,
  };
}
