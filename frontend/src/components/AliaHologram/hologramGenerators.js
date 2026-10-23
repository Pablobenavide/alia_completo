/**
 * Generadores matemáticos, sprites y muestreo de texturas volumétricas
 * para la animación holográfica de ALIA.
 */

export const clamp = (v, min, max) => (v < min ? min : v > max ? max : v);

export const smoothstep = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};

export const easeInOutCubic = (t) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

export function createGlowSprites() {
  const makeSprite = (size, stops) => {
    const c = document.createElement('canvas');
    c.width = size;
    c.height = size;
    const ctx = c.getContext('2d');
    const half = size / 2;
    const g = ctx.createRadialGradient(half, half, 0, half, half, half);
    stops.forEach(([pos, color]) => g.addColorStop(pos, color));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, size, size);
    return c;
  };

  return {
    blue: makeSprite(28, [
      [0.0, 'rgba(200, 245, 255, 1)'],
      [0.25, 'rgba(30, 160, 255, 0.92)'],
      [0.6, 'rgba(0, 85, 240, 0.35)'],
      [1.0, 'rgba(0, 20, 80, 0)'],
    ]),
    cyan: makeSprite(32, [
      [0.0, 'rgba(255, 255, 255, 1)'],
      [0.3, 'rgba(80, 240, 255, 0.95)'],
      [0.65, 'rgba(0, 135, 255, 0.38)'],
      [1.0, 'rgba(0, 30, 100, 0)'],
    ]),
    flare: makeSprite(64, [
      [0.0, 'rgba(255, 255, 255, 1)'],
      [0.15, 'rgba(230, 252, 255, 0.98)'],
      [0.35, 'rgba(0, 210, 255, 0.6)'],
      [0.7, 'rgba(0, 100, 255, 0.18)'],
      [1.0, 'rgba(0, 0, 0, 0)'],
    ]),
  };
}

export function buildAliaTextTargets({
  N,
  startX,
  startY,
  startZ,
  textX,
  textY,
  textZ,
  textBright,
  textMeshNodes,
  textMeshEdges,
  textHotspots,
}) {
  const off = document.createElement('canvas');
  const ow = 680;
  const oh = 240;
  off.width = ow;
  off.height = oh;
  const octx = off.getContext('2d');

  octx.fillStyle = '#000';
  octx.fillRect(0, 0, ow, oh);
  octx.font = '900 168px "Inter", "Montserrat", "Segoe UI", sans-serif';
  octx.textAlign = 'center';
  octx.textBaseline = 'middle';
  octx.fillStyle = '#fff';
  octx.fillText('ALIA', ow / 2, oh / 2);

  const data = octx.getImageData(0, 0, ow, oh).data;
  const edgePts = [];
  const innerPts = [];

  for (let y = 2; y < oh - 2; y += 2) {
    for (let x = 2; x < ow - 2; x += 2) {
      const idx = (y * ow + x) * 4;
      if (data[idx] > 128) {
        const isEdge =
          data[((y - 2) * ow + x) * 4] < 128 ||
          data[((y + 2) * ow + x) * 4] < 128 ||
          data[(y * ow + (x - 2)) * 4] < 128 ||
          data[(y * ow + (x + 2)) * 4] < 128;

        const nx = (x - ow / 2) / (ow * 0.42);
        const ny = (y - oh / 2) / (ow * 0.42);

        if (isEdge) edgePts.push({ nx, ny });
        else innerPts.push({ nx, ny });
      }
    }
  }

  textMeshNodes.length = 0;
  textMeshEdges.length = 0;
  textHotspots.length = 0;

  for (let i = 0; i < 180 && edgePts.length > 0; i++) {
    const isBorder = i < 115;
    const pool = isBorder ? edgePts : innerPts;
    const pt = pool[Math.floor((i / 180) * pool.length + Math.random() * 12) % pool.length];
    const node = {
      x: pt.nx,
      y: pt.ny,
      z: isBorder ? (i % 2 === 0 ? 0.065 : -0.065) : (Math.random() - 0.5) * 0.12,
    };
    textMeshNodes.push(node);
    if (isBorder && i % 4 === 0) textHotspots.push(node);
  }

  for (let a = 0; a < textMeshNodes.length; a++) {
    let connections = 0;
    for (let b = a + 1; b < textMeshNodes.length; b++) {
      const dx = textMeshNodes[a].x - textMeshNodes[b].x;
      const dy = textMeshNodes[a].y - textMeshNodes[b].y;
      const d2 = dx * dx + dy * dy;
      if (d2 > 0.0008 && d2 < 0.015 && connections < 4) {
        textMeshEdges.push([a, b]);
        connections++;
      }
    }
  }

  for (let i = 0; i < N; i++) {
    startX[i] = (Math.random() - 0.5) * 2.8;
    startY[i] = (Math.random() - 0.5) * 2.5;
    startZ[i] = 1.6 + Math.random() * 1.8;

    const useEdge = i < N * 0.62 && edgePts.length > 0;
    const pool = useEdge ? edgePts : innerPts;
    const pt = pool[i % pool.length] || { nx: 0, ny: 0 };

    const jitter = useEdge ? 0.0035 : 0.012;
    textX[i] = pt.nx + (Math.random() - 0.5) * jitter;
    textY[i] = pt.ny + (Math.random() - 0.5) * jitter;
    textZ[i] = useEdge
      ? (i % 2 === 0 ? 0.07 : -0.07) + (Math.random() - 0.5) * 0.018
      : (Math.random() - 0.5) * 0.14;
    textBright[i] = useEdge ? 0.98 : 0.38 + Math.random() * 0.35;
  }
}

export function buildGalaxyTargets({ N, galRadius, galAngle, galHeight, galBright }) {
  for (let i = 0; i < N; i++) {
    // 1. Núcleo supermasivo ultra-denso (35% de partículas concentradas en r < 0.38)
    if (i < N * 0.35) {
      const u = Math.random();
      const r = Math.pow(u, 2.2) * 0.38;
      const angle = Math.random() * Math.PI * 2;
      galRadius[i] = r;
      galAngle[i] = angle;
      galHeight[i] = (Math.random() - 0.5) * (0.24 * Math.exp(-r * 6.0) + 0.035);
      galBright[i] = clamp(1.35 - r * 1.6 + (Math.random() - 0.5) * 0.2, 0.45, 1.4);
    }
    // 2. 6 brazos espirales de alta torsión densamente poblados (52% de partículas)
    else if (i < N * 0.87) {
      const arm = i % 6;
      const u = Math.random();
      const r = 0.12 + Math.pow(u, 1.35) * 0.84;
      const baseAngle = (arm * Math.PI * 2) / 6;
      const spiralTwist = r * 8.6;
      const armScatter = (0.14 + r * 0.24) * (Math.pow(Math.random(), 1.6) - 0.5) * 0.8;
      galRadius[i] = r;
      galAngle[i] = baseAngle + spiralTwist + armScatter;
      galHeight[i] = (Math.random() - 0.5) * (0.12 * Math.exp(-r * 2.4) + 0.022);
      galBright[i] = clamp(1.15 - r * 0.65 + (Math.random() - 0.5) * 0.25, 0.35, 1.15);
    }
    // 3. Disco nebular difuso exterior y polvo estelar (13% de partículas)
    else {
      const r = 0.05 + Math.sqrt(Math.random()) * 0.92;
      galRadius[i] = r;
      galAngle[i] = Math.random() * Math.PI * 2;
      galHeight[i] = (Math.random() - 0.5) * 0.075;
      galBright[i] = clamp(0.7 - r * 0.45 + (Math.random() - 0.5) * 0.2, 0.2, 0.8);
    }
  }
}

export function createVolumetricHologramLayers(sourceCanvas) {
  const w = sourceCanvas.width;
  const h = sourceCanvas.height;
  const sctx = sourceCanvas.getContext('2d');
  const srcData = sctx.getImageData(0, 0, w, h);
  const d = srcData.data;

  const sharpCanvas = document.createElement('canvas');
  sharpCanvas.width = w;
  sharpCanvas.height = h;
  const sLctx = sharpCanvas.getContext('2d');
  const sharpImg = sLctx.createImageData(w, h);
  const sOut = sharpImg.data;

  const glowCanvas = document.createElement('canvas');
  glowCanvas.width = w;
  glowCanvas.height = h;
  const gLctx = glowCanvas.getContext('2d');
  const glowImg = gLctx.createImageData(w, h);
  const gOut = glowImg.data;

  const edgeCanvas = document.createElement('canvas');
  edgeCanvas.width = w;
  edgeCanvas.height = h;
  const eLctx = edgeCanvas.getContext('2d');
  const edgeImg = eLctx.createImageData(w, h);
  const eOut = edgeImg.data;

  for (let y = 0; y < h; y++) {
    const fadeY = smoothstep(0, h * 0.03, y) * smoothstep(h, h * 0.94, y);
    for (let x = 0; x < w; x++) {
      const fadeX = smoothstep(0, w * 0.03, x) * smoothstep(w, w * 0.97, x);
      const fade = fadeX * fadeY;

      const idx = (y * w + x) * 4;
      const r = d[idx];
      const g = d[idx + 1];
      const b = d[idx + 2];

      const lum = (r * 0.22 + g * 0.48 + b * 0.30) / 255;
      const cleanSignal = clamp((lum - 0.075) / 0.85, 0, 1);

      if (cleanSignal > 0.02) {
        const alpha = Math.pow(cleanSignal, 0.88) * fade;
        sOut[idx] = Math.min(255, Math.floor(r * 1.06));
        sOut[idx + 1] = Math.min(255, Math.floor(g * 1.14));
        sOut[idx + 2] = Math.min(255, Math.floor(b * 1.10));
        sOut[idx + 3] = Math.floor(clamp(alpha * 255, 0, 255));

        const glowWeight = smoothstep(0.04, 0.55, cleanSignal) * 0.45 * fade;
        gOut[idx] = 15;
        gOut[idx + 1] = 135;
        gOut[idx + 2] = 255;
        gOut[idx + 3] = Math.floor(clamp(glowWeight * 255, 0, 255));

        if (cleanSignal > 0.42) {
          const edgeWeight = smoothstep(0.42, 0.94, cleanSignal) * fade;
          eOut[idx] = 235;
          eOut[idx + 1] = 252;
          eOut[idx + 2] = 255;
          eOut[idx + 3] = Math.floor(clamp(edgeWeight * 255, 0, 255));
        }
      }
    }
  }

  sLctx.putImageData(sharpImg, 0, 0);
  gLctx.putImageData(glowImg, 0, 0);
  eLctx.putImageData(edgeImg, 0, 0);

  return {
    sharp: sharpCanvas,
    glow: glowCanvas,
    edge: edgeCanvas,
    aspect: w / h,
  };
}

export function samplePortraitPoints({
  imageCanvas,
  N,
  femX,
  femY,
  femZ,
  femBright,
  femOrder,
  pPhase,
  pType,
  pSize,
  femMeshNodes,
  femMeshEdges,
}) {
  const sw = imageCanvas.width;
  const sh = imageCanvas.height;
  const sctx = imageCanvas.getContext('2d');
  const imgData = sctx.getImageData(0, 0, sw, sh).data;

  const candidates = [];
  const edgeNodes = [];

  for (let y = 2; y < sh - 2; y++) {
    const fadeY = smoothstep(0, sh * 0.04, y) * smoothstep(sh, sh * 0.96, y);
    for (let x = 2; x < sw - 2; x++) {
      const fadeX = smoothstep(0, sw * 0.04, x) * smoothstep(sw, sw * 0.96, x);
      const borderMask = fadeX * fadeY;
      if (borderMask < 0.05) continue;

      const i = (y * sw + x) * 4;
      const r = imgData[i];
      const g = imgData[i + 1];
      const b = imgData[i + 2];

      const rawLum = (r * 0.25 + g * 0.46 + b * 0.29) / 255;
      const lum = clamp((rawLum - 0.10) * 1.35, 0, 1) * borderMask;

      if (lum < 0.03) continue;

      const idxL = (y * sw + (x - 1)) * 4;
      const idxR = (y * sw + (x + 1)) * 4;
      const idxU = ((y - 1) * sw + x) * 4;
      const idxD = ((y + 1) * sw + x) * 4;

      const gx = (imgData[idxR + 1] - imgData[idxL + 1]) / 255;
      const gy = (imgData[idxD + 1] - imgData[idxU + 1]) / 255;
      const edgeMag = clamp(Math.hypot(gx, gy) * 2.3, 0, 1) * borderMask;

      const nx = (x / sw - 0.5) * 1.56;
      const ny = (y / sh - 0.5) * 1.66;

      const distFromCenter = Math.hypot(nx - 0.03, (ny + 0.08) * 0.85);
      const domeZ = Math.max(-0.2, Math.cos(clamp(distFromCenter * 1.75, 0, 1.5)) * 0.25);
      const nz = domeZ + lum * 0.14 + edgeMag * 0.04;

      const importance = lum * 0.8 + edgeMag * 0.4;

      candidates.push({
        nx,
        ny,
        nz,
        lum: clamp(lum * 1.2 + edgeMag * 0.22, 0.18, 1.0),
        edgeMag,
        importance,
      });

      if (edgeMag > 0.3 && Math.random() < 0.07) {
        edgeNodes.push({ x: nx, y: ny, z: nz });
      }
    }
  }

  if (candidates.length < 300) return false;

  candidates.sort((a, b) => b.importance - a.importance);

  femMeshNodes.length = 0;
  femMeshEdges.length = 0;
  const stepNode = Math.max(1, Math.floor(edgeNodes.length / 170));
  for (let i = 0; i < edgeNodes.length && femMeshNodes.length < 170; i += stepNode) {
    femMeshNodes.push(edgeNodes[i]);
  }
  for (let a = 0; a < femMeshNodes.length; a++) {
    for (let b = a + 1; b < femMeshNodes.length; b++) {
      const dx = femMeshNodes[a].x - femMeshNodes[b].x;
      const dy = femMeshNodes[a].y - femMeshNodes[b].y;
      const dz = femMeshNodes[a].z - femMeshNodes[b].z;
      const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 > 0.0012 && d2 < 0.011 && Math.random() < 0.35) {
        femMeshEdges.push([a, b]);
      }
    }
  }

  const poolSize = candidates.length;
  for (let i = 0; i < N; i++) {
    const pickIdx = Math.floor(Math.pow(Math.random(), 1.08) * poolSize);
    const c = candidates[pickIdx];

    const jitter = c.edgeMag > 0.28 ? 0.002 : 0.005;
    femX[i] = c.nx + (Math.random() - 0.5) * jitter;
    femY[i] = c.ny + (Math.random() - 0.5) * jitter;
    femZ[i] = c.nz + (Math.random() - 0.5) * 0.012;
    femBright[i] = c.lum;

    femOrder[i] = clamp(1.0 - c.edgeMag * 0.58 - c.lum * 0.28, 0.04, 0.94);

    pPhase[i] = Math.random() * Math.PI * 2;
    if (c.lum > 0.88 && Math.random() < 0.25) {
      pType[i] = 2;
      pSize[i] = 4.8 + Math.random() * 4.2;
    } else if (c.lum > 0.52) {
      pType[i] = 1;
      pSize[i] = 2.5 + Math.random() * 2.2;
    } else {
      pType[i] = 0;
      pSize[i] = 1.9 + Math.random() * 1.9;
    }
  }

  return true;
}

export function buildHighResProceduralPortrait() {
  const off = document.createElement('canvas');
  const w = 480;
  const h = 425;
  off.width = w;
  off.height = h;
  const octx = off.getContext('2d');

  octx.fillStyle = '#020b20';
  octx.fillRect(0, 0, w, h);

  const paintSoftVolume = (cx, cy, rx, ry, rot, innerCol, midCol) => {
    octx.save();
    octx.translate(cx, cy);
    octx.rotate(rot);
    octx.scale(rx, ry);
    const g = octx.createRadialGradient(0.15, -0.1, 0, 0, 0, 1);
    g.addColorStop(0, innerCol);
    g.addColorStop(0.55, midCol);
    g.addColorStop(1, 'rgba(0, 15, 45, 0)');
    octx.fillStyle = g;
    octx.beginPath();
    octx.arc(0, 0, 1, 0, Math.PI * 2);
    octx.fill();
    octx.restore();
  };

  paintSoftVolume(240, 360, 170, 75, 0.04, 'rgba(40, 185, 255, 0.65)', 'rgba(10, 95, 220, 0.35)');
  paintSoftVolume(235, 260, 48, 68, -0.08, 'rgba(55, 195, 255, 0.6)', 'rgba(12, 100, 230, 0.32)');
  paintSoftVolume(255, 150, 78, 92, -0.12, 'rgba(95, 220, 255, 0.78)', 'rgba(20, 115, 240, 0.42)');
  paintSoftVolume(280, 168, 42, 52, 0.1, 'rgba(170, 240, 255, 0.75)', 'rgba(30, 145, 255, 0.35)');
  paintSoftVolume(210, 125, 82, 85, -0.2, 'rgba(35, 155, 255, 0.58)', 'rgba(10, 75, 195, 0.3)');
  paintSoftVolume(140, 140, 48, 50, 0.15, 'rgba(65, 190, 255, 0.68)', 'rgba(15, 90, 215, 0.32)');

  const strokeCurve = (pts, widthLine, color, blur = 2) => {
    octx.save();
    octx.shadowColor = color;
    octx.shadowBlur = blur;
    octx.beginPath();
    octx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) {
      const xc = (pts[i - 1][0] + pts[i][0]) / 2;
      const yc = (pts[i - 1][1] + pts[i][1]) / 2;
      octx.quadraticCurveTo(pts[i - 1][0], pts[i - 1][1], xc, yc);
    }
    octx.lineTo(pts[pts.length - 1][0], pts[pts.length - 1][1]);
    octx.strokeStyle = color;
    octx.lineWidth = widthLine;
    octx.lineCap = 'round';
    octx.stroke();
    octx.restore();
  };

  strokeCurve([[245, 80], [305, 115], [302, 145], [328, 175], [310, 185], [318, 195], [306, 204], [315, 212], [304, 235], [262, 240], [215, 215]], 3.5, 'rgba(235, 252, 255, 0.98)', 6);
  strokeCurve([[256, 138], [282, 132], [300, 140]], 2.8, 'rgba(210, 248, 255, 0.94)', 4);
  strokeCurve([[260, 150], [280, 146], [295, 152], [278, 156], [260, 150]], 3.0, 'rgba(255, 255, 255, 1.0)', 5);
  strokeCurve([[240, 175], [275, 186], [300, 180]], 2.4, 'rgba(130, 225, 255, 0.75)', 6);
  strokeCurve([[288, 202], [306, 204], [314, 200]], 2.4, 'rgba(220, 250, 255, 0.92)', 3);
  strokeCurve([[285, 78], [240, 58], [180, 68], [145, 105], [105, 120], [98, 160], [145, 185]], 4.2, 'rgba(185, 240, 255, 0.94)', 6);
  strokeCurve([[275, 238], [270, 295], [295, 332], [395, 365], [425, 430]], 4.0, 'rgba(215, 248, 255, 0.96)', 6);
  strokeCurve([[185, 205], [188, 278], [155, 324], [82, 360], [64, 430]], 3.8, 'rgba(165, 235, 255, 0.92)', 6);
  strokeCurve([[150, 332], [250, 345], [360, 352]], 3.6, 'rgba(210, 248, 255, 0.94)', 6);

  return off;
}
