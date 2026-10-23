import { useEffect } from 'react';
import './AliaHologram.css';
import {
  clamp,
  smoothstep,
  easeInOutCubic,
  createGlowSprites,
  buildAliaTextTargets,
  buildGalaxyTargets,
  createVolumetricHologramLayers,
  samplePortraitPoints,
  buildHighResProceduralPortrait,
} from './hologramGenerators';

export function useAliaHologramCanvas({
  containerRef,
  canvasRef,
  mockupSrc = '/alia-woman_2.jpg',
  cropX = 0.34,
  cropY = 0.53,
  cropW = 0.155,
  cropH = 0.355,
}) {
  useEffect(() => {
    const container = containerRef.current;
    const canvas = canvasRef.current;
    if (!container || !canvas) return;

    const ctx = canvas.getContext('2d', { alpha: true });
    if (!ctx) return;

    const prefersReducedMotion = window.matchMedia(
      '(prefers-reduced-motion: reduce)'
    ).matches;
    const cores = navigator.hardwareConcurrency || 4;

    let width = container.clientWidth || 680;
    let height = container.clientHeight || 860;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const N = width < 768 ? 6500 : cores <= 4 ? 10000 : 14500;
    const ORBIT_PARTICLES = width < 768 ? 130 : 210;

    const sprites = createGlowSprites();

    const startX = new Float32Array(N);
    const startY = new Float32Array(N);
    const startZ = new Float32Array(N);

    const textX = new Float32Array(N);
    const textY = new Float32Array(N);
    const textZ = new Float32Array(N);
    const textBright = new Float32Array(N);

    const galRadius = new Float32Array(N);
    const galAngle = new Float32Array(N);
    const galHeight = new Float32Array(N);
    const galBright = new Float32Array(N);

    const femX = new Float32Array(N);
    const femY = new Float32Array(N);
    const femZ = new Float32Array(N);
    const femBright = new Float32Array(N);
    const femOrder = new Float32Array(N);

    const pSize = new Float32Array(N);
    const pPhase = new Float32Array(N);
    const pType = new Uint8Array(N);

    const textMeshNodes = [];
    const textMeshEdges = [];
    const textHotspots = [];
    const femMeshNodes = [];
    const femMeshEdges = [];

    let hologramLayers = null;

    buildAliaTextTargets({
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
    });

    buildGalaxyTargets({ N, galRadius, galAngle, galHeight, galBright });

    const fallbackPortrait = buildHighResProceduralPortrait();
    hologramLayers = createVolumetricHologramLayers(fallbackPortrait);
    samplePortraitPoints({
      imageCanvas: fallbackPortrait,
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
    });

    // Priorizar la imagen limpia de alta resolución /alia-woman_2.jpg
    const candidateUrls = [
      mockupSrc,
      '/alia-woman_2.jpg',
      '/alia-woman.png',
      '/alia-portrait.png',
      '/alia-mockup.jpg',
      '/mockup.jpg',
    ].filter((v, idx, arr) => v && arr.indexOf(v) === idx);

    let urlIdx = 0;
    const tryLoadNextImage = () => {
      if (urlIdx >= candidateUrls.length) return;
      const img = new Image();
      img.crossOrigin = 'Anonymous';
      img.onload = () => {
        const off = document.createElement('canvas');
        const isFullMockupSheet = img.width / img.height > 1.35;
        let targetW, targetH;

        if (isFullMockupSheet) {
          targetW = 480;
          targetH = 425;
          off.width = targetW;
          off.height = targetH;
          const octx = off.getContext('2d');
          const sx = img.width * cropX;
          const sy = img.height * cropY;
          const sw = img.width * cropW;
          const sh = img.height * cropH;
          octx.drawImage(img, sx, sy, sw, sh, 0, 0, targetW, targetH);
        } else {
          const maxDim = 680;
          if (img.width > maxDim || img.height > maxDim) {
            const ratio = Math.min(maxDim / img.width, maxDim / img.height);
            targetW = Math.round(img.width * ratio);
            targetH = Math.round(img.height * ratio);
          } else {
            targetW = img.width;
            targetH = img.height;
          }
          off.width = targetW;
          off.height = targetH;
          const octx = off.getContext('2d');
          octx.drawImage(img, 0, 0, targetW, targetH);
        }
        hologramLayers = createVolumetricHologramLayers(off);
        samplePortraitPoints({
          imageCanvas: off,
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
        });
      };
      img.onerror = () => {
        urlIdx++;
        tryLoadNextImage();
      };
      img.src = candidateUrls[urlIdx];
    };
    tryLoadNextImage();

    const orbits = [
      { rx: 1.08, ry: 0.30, rotX: 0.42, rotY: -0.32, rotZ: -0.26, speed: 0.85 },
      { rx: 0.96, ry: 0.35, rotX: -0.46, rotY: 0.26, rotZ: 0.38, speed: -0.72 },
      { rx: 1.15, ry: 0.25, rotX: 0.20, rotY: 0.48, rotZ: 0.14, speed: 0.60 },
      { rx: 0.85, ry: 0.40, rotX: -0.28, rotY: -0.42, rotZ: -0.48, speed: 1.05 },
    ];

    const orbitParticles = Array.from({ length: ORBIT_PARTICLES }, (_, i) => ({
      orbitIdx: i % orbits.length,
      angle: Math.random() * Math.PI * 2,
      speedMult: 0.75 + Math.random() * 0.5,
      size: i < 24 ? 16 + Math.random() * 10 : 4.5 + Math.random() * 4.5,
      isNode: i < 24,
      offset: (Math.random() - 0.5) * 0.032,
    }));

    let isTabVisible = !document.hidden;
    const handleVisibilityChange = () => {
      isTabVisible = !document.hidden;
    };

    const updateSize = () => {
      width = container.clientWidth || 680;
      height = container.clientHeight || 860;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    updateSize();
    const resizeObserver = new ResizeObserver(updateSize);
    resizeObserver.observe(container);

    document.addEventListener('visibilitychange', handleVisibilityChange);

    let rafId = null;
    let startTime = null;

    const project3D = (x, y, z, rotX, rotY, zCamOffset, scale, cx, cy) => {
      const cosY = Math.cos(rotY);
      const sinY = Math.sin(rotY);
      const x1 = x * cosY + z * sinY;
      const z1 = -x * sinY + z * cosY;

      const cosX = Math.cos(rotX);
      const sinX = Math.sin(rotX);
      const y2 = y * cosX - z1 * sinX;
      const z2 = y * sinX + z1 * cosX;

      const fov = 2.65;
      const depth = fov - (z2 + zCamOffset);
      const persp = fov / Math.max(0.25, depth);

      return {
        sx: cx + x1 * scale * persp,
        sy: cy + y2 * scale * persp,
        z: z2,
        persp,
      };
    };

    const renderOrbitsLayer = (
      isFrontLayer,
      orbitAlpha,
      galContract,
      elapsed,
      rotX,
      rotY,
      zCamOffset,
      scale,
      cx,
      cy
    ) => {
      if (orbitAlpha <= 0.01) return;

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const radiusScale = 1 - galContract * 0.35;

      orbits.forEach((orb, oIdx) => {
        const segments = 72;
        const cZ = Math.cos(orb.rotZ + elapsed * 0.07 * (oIdx % 2 ? 1 : -1));
        const sZ = Math.sin(orb.rotZ + elapsed * 0.07 * (oIdx % 2 ? 1 : -1));
        const cX = Math.cos(orb.rotX + galContract * 0.45);
        const sX = Math.sin(orb.rotX + galContract * 0.45);

        ctx.beginPath();
        let penDown = false;

        for (let s = 0; s <= segments; s++) {
          const a = (s / segments) * Math.PI * 2;
          const lx = Math.cos(a) * orb.rx * radiusScale;
          const ly = Math.sin(a) * orb.ry * radiusScale;

          const rx1 = lx * cZ - ly * sZ;
          const ry1 = lx * sZ + ly * cZ;
          const ry2 = ry1 * cX;
          const rz2 = ry1 * sX;

          const proj = project3D(
            rx1,
            ry2,
            rz2,
            rotX,
            rotY,
            zCamOffset,
            scale,
            cx,
            cy
          );

          if ((isFrontLayer && proj.z >= 0) || (!isFrontLayer && proj.z < 0)) {
            if (!penDown) {
              ctx.moveTo(proj.sx, proj.sy);
              penDown = true;
            } else {
              ctx.lineTo(proj.sx, proj.sy);
            }
          } else {
            penDown = false;
          }
        }

        ctx.strokeStyle = `rgba(40, 195, 255, ${
          orbitAlpha * (isFrontLayer ? 0.32 : 0.14)
        })`;
        ctx.lineWidth = isFrontLayer ? 1.35 : 0.9;
        ctx.stroke();
      });

      for (let i = 0; i < ORBIT_PARTICLES; i++) {
        const op = orbitParticles[i];
        const orb = orbits[op.orbitIdx];
        const a = op.angle + elapsed * orb.speed * op.speedMult;

        const cZ = Math.cos(
          orb.rotZ + elapsed * 0.07 * (op.orbitIdx % 2 ? 1 : -1)
        );
        const sZ = Math.sin(
          orb.rotZ + elapsed * 0.07 * (op.orbitIdx % 2 ? 1 : -1)
        );
        const cX = Math.cos(orb.rotX + galContract * 0.45);
        const sX = Math.sin(orb.rotX + galContract * 0.45);

        const lx = Math.cos(a) * (orb.rx + op.offset) * radiusScale;
        const ly = Math.sin(a) * (orb.ry + op.offset) * radiusScale;

        const rx1 = lx * cZ - ly * sZ;
        const ry1 = lx * sZ + ly * cZ;
        const ry2 = ry1 * cX;
        const rz2 = ry1 * sX;

        const proj = project3D(
          rx1,
          ry2,
          rz2,
          rotX,
          rotY,
          zCamOffset,
          scale,
          cx,
          cy
        );

        if ((isFrontLayer && proj.z < 0) || (!isFrontLayer && proj.z >= 0)) {
          continue;
        }

        let partAlpha = orbitAlpha * (isFrontLayer ? 0.95 : 0.48);
        if (width >= 1024 && proj.sx > width * 0.50) {
          const dissolve = clamp(1.0 - (proj.sx - width * 0.50) / (width * 0.30), 0, 1);
          partAlpha *= dissolve;
        }
        if (partAlpha <= 0.01) continue;

        const drawSize = op.size * proj.persp;
        ctx.globalAlpha = partAlpha;
        const sprite = op.isNode ? sprites.flare : sprites.cyan;
        ctx.drawImage(
          sprite,
          proj.sx - drawSize * 0.5,
          proj.sy - drawSize * 0.5,
          drawSize,
          drawSize
        );
      }

      ctx.restore();
    };

    const renderFrame = (timestamp) => {
      rafId = requestAnimationFrame(renderFrame);
      if (!isTabVisible) return;

      if (startTime === null) startTime = timestamp;
      const rawElapsed = (timestamp - startTime) * 0.001;
      const elapsed = prefersReducedMotion ? 16.5 : rawElapsed;

      // Fase 1: ALIA viaja de adelante hacia atrás
      const p1Progress = easeInOutCubic(clamp(elapsed / 3.2, 0, 1));
      const orbitIntro = smoothstep(2.2, 4.0, elapsed);
      const toGalaxy = easeInOutCubic(smoothstep(6.0, 8.8, elapsed));
      const toWoman = smoothstep(9.2, 13.4, elapsed);
      const definition = smoothstep(12.0, 15.2, elapsed);

      // Dinámica de partículas:
      // 1. Aumento masivo de nivel, luminosidad y energía durante la desintegración de la galaxia hacia la chica
      const particleSurge = Math.sin(smoothstep(8.8, 13.6, elapsed) * Math.PI);
      // 2. Descenso gradual de partículas para revelar la imagen con nitidez prístina
      const settleToSharp = smoothstep(13.4, 16.0, elapsed);

      ctx.clearRect(0, 0, width, height);

      const isDesktop = width >= 1024;
      const cx = isDesktop ? width * 0.25 : width * 0.5;
      const cy = height * 0.52;
      const scale = Math.min(isDesktop ? width * 0.5 : width, height) * 0.45;

      const zCamOffset = (1.0 - p1Progress) * 1.4;

      // Respiración sutil y armónica sin seguir el cursor
      const ambientRotY = Math.sin(rawElapsed * 0.35) * 0.035 * (1 - toGalaxy * 0.5);
      const ambientRotX = Math.cos(rawElapsed * 0.28) * 0.022;
      const rotY = ambientRotY;
      const rotX = ambientRotX;

      const centerX = cx;
      const centerY = cy;

      const galaxyActive = toGalaxy * (1 - toWoman);
      const textVisibility = p1Progress * (1 - toGalaxy);

      // 1. Resplandor y 4 focos de reflejo bajo ALIA
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const bgGlow = ctx.createRadialGradient(
        centerX,
        centerY,
        0,
        centerX,
        centerY,
        scale * 0.95
      );
      bgGlow.addColorStop(0, `rgba(225, 250, 255, ${0.06 + galaxyActive * 0.82})`);
      bgGlow.addColorStop(0.14, `rgba(40, 215, 255, ${0.12 + galaxyActive * 0.60})`);
      bgGlow.addColorStop(0.42, `rgba(0, 110, 255, ${0.10 + galaxyActive * 0.32})`);
      bgGlow.addColorStop(1, 'rgba(0, 10, 40, 0)');
      ctx.fillStyle = bgGlow;
      ctx.fillRect(0, 0, width, height);

      // Núcleo galáctico denso adicional (plasma central radiante)
      if (galaxyActive > 0.02) {
        const coreGlow = ctx.createRadialGradient(
          centerX,
          centerY,
          0,
          centerX,
          centerY,
          scale * 0.42
        );
        coreGlow.addColorStop(0, `rgba(234, 251, 255, ${galaxyActive * 0.75})`);
        coreGlow.addColorStop(0.25, `rgba(117, 229, 255, ${galaxyActive * 0.55})`);
        coreGlow.addColorStop(0.65, `rgba(0, 184, 255, ${galaxyActive * 0.28})`);
        coreGlow.addColorStop(1, 'rgba(8, 124, 255, 0)');
        ctx.fillStyle = coreGlow;
        ctx.beginPath();
        ctx.arc(centerX, centerY, scale * 0.42, 0, Math.PI * 2);
        ctx.fill();
      }

      if (textVisibility > 0.02) {
        const floorY = centerY + scale * 0.32;
        const letterOffsets = [-0.66, -0.22, 0.20, 0.64];
        letterOffsets.forEach((lxOffset) => {
          const spotX = centerX + lxOffset * scale;
          ctx.save();
          ctx.translate(spotX, floorY);
          ctx.scale(1.4, 0.22);
          const spotGrad = ctx.createRadialGradient(0, 0, 0, 0, 0, scale * 0.34);
          spotGrad.addColorStop(0, `rgba(170, 240, 255, ${0.42 * textVisibility})`);
          spotGrad.addColorStop(0.35, `rgba(0, 155, 255, ${0.24 * textVisibility})`);
          spotGrad.addColorStop(1, 'rgba(0, 20, 70, 0)');
          ctx.fillStyle = spotGrad;
          ctx.beginPath();
          ctx.arc(0, 0, scale * 0.34, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        });
      }
      ctx.restore();

      // 2. Órbitas traseras (Z < 0)
      renderOrbitsLayer(
        false,
        orbitIntro,
        galaxyActive,
        rawElapsed,
        rotX,
        rotY,
        zCamOffset,
        scale,
        centerX,
        centerY
      );

      // 3. Rostro volumétrico en ultra-alta definición 100% nítido (estable, sin seguimiento de cursor)
      // Se sincroniza para aparecer mientras las partículas están densamente agrupadas en su silueta,
      // ocultando por completo la aparición de la imagen fotográfica.
      const volumeAlpha = smoothstep(10.8, 13.6, elapsed);
      if (volumeAlpha > 0.01 && hologramLayers) {
        ctx.save();

        const drawH = scale * 1.62;
        const drawW = drawH * (hologramLayers.aspect || 1.129);
        const pX = centerX;
        const pY = centerY + scale * 0.02;

        // A. Resplandor etéreo azul de fondo
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.35 * volumeAlpha;
        ctx.drawImage(
          hologramLayers.glow,
          pX - drawW * 0.5,
          pY - drawH * 0.5,
          drawW,
          drawH
        );

        // B. Retrato nítido fotorrealista con máxima definición y colores ricos
        ctx.globalCompositeOperation = 'source-over';
        ctx.globalAlpha = volumeAlpha;
        ctx.drawImage(
          hologramLayers.sharp,
          pX - drawW * 0.5,
          pY - drawH * 0.5,
          drawW,
          drawH
        );

        // C. Destellos estelares y bordes cian-blancos brillantes
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = 0.55 * definition;
        ctx.drawImage(
          hologramLayers.edge,
          pX - drawW * 0.5,
          pY - drawH * 0.5,
          drawW,
          drawH
        );

        ctx.restore();
      }

      // 4. Red cristalina de ALIA (Fases 1-2)
      if (textVisibility > 0.04 && textMeshEdges.length > 0) {
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = `rgba(110, 225, 255, ${textVisibility * 0.34})`;
        ctx.lineWidth = 0.95;
        const projTextNodes = textMeshNodes.map((n) =>
          project3D(n.x, n.y, n.z, rotX, rotY, zCamOffset, scale, centerX, centerY)
        );
        ctx.beginPath();
        for (let e = 0; e < textMeshEdges.length; e++) {
          const [a, b] = textMeshEdges[e];
          ctx.moveTo(projTextNodes[a].sx, projTextNodes[a].sy);
          ctx.lineTo(projTextNodes[b].sx, projTextNodes[b].sy);
        }
        ctx.stroke();

        textHotspots.forEach((hNode, idx) => {
          const p = project3D(
            hNode.x,
            hNode.y,
            hNode.z,
            rotX,
            rotY,
            zCamOffset,
            scale,
            centerX,
            centerY
          );
          const pulse = 0.65 + 0.35 * Math.sin(rawElapsed * 4.0 + idx);
          const sz = 22 * p.persp * pulse;
          ctx.globalAlpha = textVisibility * 0.85 * pulse;
          ctx.drawImage(sprites.flare, p.sx - sz * 0.5, p.sy - sz * 0.5, sz, sz);
        });
        ctx.restore();
      }

      const femMeshAlpha = smoothstep(10.5, 13.4, elapsed) * (1.0 - settleToSharp * 0.70);
      if (femMeshAlpha > 0.02 && femMeshEdges.length > 0) {
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.strokeStyle = `rgba(40, 205, 255, ${femMeshAlpha * 0.20})`;
        ctx.lineWidth = 0.75;
        const projFemNodes = femMeshNodes.map((n) =>
          project3D(n.x, n.y, n.z, rotX, rotY, zCamOffset, scale, centerX, centerY)
        );
        ctx.beginPath();
        for (let e = 0; e < femMeshEdges.length; e++) {
          const [a, b] = femMeshEdges[e];
          ctx.moveTo(projFemNodes[a].sx, projFemNodes[a].sy);
          ctx.lineTo(projFemNodes[b].sx, projFemNodes[b].sy);
        }
        ctx.stroke();
        ctx.restore();
      }

      // 5. Partículas luminosas
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';

      const galSpinAngle = (elapsed - 5.6) * 1.85;
      const cosGalTilt = Math.cos(0.42);
      const sinGalTilt = Math.sin(0.42);

      const transitionTurbulence =
        (Math.sin(toGalaxy * Math.PI) * 0.035 +
          Math.sin(toWoman * Math.PI) * 0.03) *
        (1 - definition * 0.9);

      for (let i = 0; i < N; i++) {
        let x = startX[i] + (textX[i] - startX[i]) * p1Progress;
        let y = startY[i] + (textY[i] - startY[i]) * p1Progress;
        let z = startZ[i] + (textZ[i] - startZ[i]) * p1Progress;

        if (toGalaxy > 0.001) {
          const r = galRadius[i];
          const a = galAngle[i] + galSpinAngle * (1.8 - r * 0.85);
          const gx = Math.cos(a) * r;
          const gyPlain = Math.sin(a) * r;
          const gzPlain = galHeight[i];

          const gy = gyPlain * cosGalTilt - gzPlain * sinGalTilt;
          const gz = gyPlain * sinGalTilt + gzPlain * cosGalTilt;

          x += (gx - x) * toGalaxy;
          y += (gy - y) * toGalaxy;
          z += (gz - z) * toGalaxy;
        }

        if (toWoman > 0.001) {
          const orderDelay = femOrder[i] * 0.38;
          const localW = easeInOutCubic(
            clamp((toWoman - orderDelay) / (1 - orderDelay), 0, 1)
          );
          x += (femX[i] - x) * localW;
          y += (femY[i] - y) * localW;
          z += (femZ[i] - z) * localW;
        }

        const phase = pPhase[i];
        const microFloat = 0.0016 * (1 - definition * 0.65);
        const amp = transitionTurbulence + microFloat;
        x += Math.sin(rawElapsed * 2.1 + phase) * amp;
        y += Math.cos(rawElapsed * 1.8 + phase * 1.3) * amp;

        const proj = project3D(
          x,
          y,
          z,
          rotX,
          rotY,
          zCamOffset,
          scale,
          centerX,
          centerY
        );

        if (
          proj.sx < -24 ||
          proj.sx > width + 24 ||
          proj.sy < -24 ||
          proj.sy > height + 24
        ) {
          continue;
        }

        const twinkle = 0.82 + 0.18 * Math.sin(rawElapsed * 3.2 + phase);
        let currentBright =
          textBright[i] * (1 - toGalaxy) +
          galBright[i] * galaxyActive +
          femBright[i] * toWoman;

        // 1. Aumento masivo del nivel de partículas mientras la galaxia se desintegra y esculpe a la chica
        currentBright += particleSurge * 0.48 * toWoman;

        let alpha = clamp(
          currentBright * twinkle * smoothstep(0.0, 0.5, elapsed),
          0.10,
          1.0
        );

        if (width >= 1024 && proj.sx > width * 0.50) {
          const dissolve = clamp(1.0 - (proj.sx - width * 0.50) / (width * 0.30), 0, 1);
          alpha *= dissolve;
        }

        const t = pType[i];

        // 2. Descenso del nivel de partículas para que la imagen de la chica se vea 100% nítida
        if (toWoman > 0.35) {
          if (t === 0) {
            // Partículas difusas de relleno: se atenúan fuertemente para despejar el rostro
            alpha *= (1.0 - settleToSharp * 0.85);
          } else if (t === 1) {
            // Partículas de contorno cian: atenuación moderada
            alpha *= (1.0 - settleToSharp * 0.48);
          } else {
            // Nodos estelares y constelaciones: se mantienen luminosos y titilantes
            alpha *= (1.0 - settleToSharp * 0.12);
          }
        }

        if (alpha < 0.025) continue;

        // Tamaño dinámico: mayor en la galaxia y en el torbellino de formación
        const galSizeBoost = galaxyActive * 0.48;
        const sizeMod = 1.0 + particleSurge * 0.40 + galSizeBoost - settleToSharp * 0.24;
        const drawSize = pSize[i] * proj.persp * Math.max(0.65, sizeMod);

        if (t === 2) {
          ctx.globalAlpha = alpha;
          ctx.drawImage(
            sprites.flare,
            proj.sx - drawSize * 0.6,
            proj.sy - drawSize * 0.6,
            drawSize * 1.2,
            drawSize * 1.2
          );
        } else if (t === 1 || galaxyActive > 0.2) {
          ctx.globalAlpha = alpha * 0.9;
          ctx.drawImage(
            sprites.cyan,
            proj.sx - drawSize * 0.5,
            proj.sy - drawSize * 0.5,
            drawSize,
            drawSize
          );
        } else {
          ctx.globalAlpha = alpha * 0.78;
          ctx.drawImage(
            sprites.blue,
            proj.sx - drawSize * 0.5,
            proj.sy - drawSize * 0.5,
            drawSize,
            drawSize
          );
        }

        if (textVisibility > 0.08 && i % 5 === 0) {
          const reflY = centerY + (scale * 0.36 - (proj.sy - centerY) * 0.30);
          ctx.globalAlpha = alpha * textVisibility * 0.26;
          ctx.drawImage(
            sprites.blue,
            proj.sx - drawSize * 0.5,
            reflY - drawSize * 0.3,
            drawSize,
            drawSize * 0.6
          );
        }
      }

      ctx.restore();

      // 6. Órbitas delanteras (Z >= 0)
      renderOrbitsLayer(
        true,
        orbitIntro,
        galaxyActive,
        rawElapsed,
        rotX,
        rotY,
        zCamOffset,
        scale,
        centerX,
        centerY
      );
    };

    rafId = requestAnimationFrame(renderFrame);

    return () => {
      if (rafId) cancelAnimationFrame(rafId);
      resizeObserver.disconnect();
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [containerRef, canvasRef, mockupSrc, cropX, cropY, cropW, cropH]);
}
