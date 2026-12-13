// OPTICAL ILLUSION: NEGATIVE AFTERIMAGE COLOR HACK — 7-cut visual Short (1080x1920 @ 30fps)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText } from './core/lib.js';
import { L, Le, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawIllusionGrid(cx, cy, size = 310) {
  ctx.save();
  ctx.translate(cx, cy);
  const gap = 16;
  const cells = [
    [-size - gap, -size - gap, '#00F5D4'], // Cyan -> produces Red/Coral ghost
    [gap, -size - gap, '#FFE600'],         // Yellow -> produces Blue/Violet ghost
    [-size - gap, gap, '#FF2A85'],         // Magenta -> produces Neon Green ghost
    [gap, gap, '#00BBF9'],                 // Sky Cyan -> produces Orange ghost
  ];
  for (const [x, y, col] of cells) {
    ctx.beginPath();
    ctx.roundRect(x, y, size, size, 28);
    ctx.fillStyle = col;
    ctx.fill();
    ctx.lineWidth = 8;
    ctx.strokeStyle = C.ink;
    ctx.stroke();
  }
  // Crisp white fixation circle + black '+' dead-center
  ctx.beginPath();
  ctx.arc(0, 0, 42, 0, Math.PI * 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.lineWidth = 6;
  ctx.strokeStyle = C.ink;
  ctx.stroke();

  ctx.strokeStyle = C.ink;
  ctx.lineWidth = 10;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(-18, 0); ctx.lineTo(18, 0);
  ctx.moveTo(0, -18); ctx.lineTo(0, 18);
  ctx.stroke();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── S01: Frame-1 Fixation Target ("DO NOT BLINK!") ────────────────────────
  {
    const st = cut(0);
    add({
      id: 'S01',
      at: st,
      cam: [540, 840],
      zoom: 0.02,
      note: 'Frame-1 bright optical illusion target with dead-center plus sign',
      draw(lt) {
        ctx.fillStyle = '#F8FAFC';
        ctx.fillRect(-300, -300, W + 600, H + 600);
        drawIllusionGrid(540, 840, 305);
        K.factCard('OPTICAL ILLUSION', 'DO NOT BLINK!', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#FF595E');
      },
    });
    cue(st + 0.08, 'pop', { gain: 0.7 });
  }

  // ── S02: 5-Second Countdown While Fixating on '+' ─────────────────────────
  {
    const st = cut(1), end = cut(2), span = Math.max(2.0, end - st);
    add({
      id: 'S02',
      at: st,
      cam: [540, 840],
      zoom: 0.02,
      note: '5-4-3-2-1 countdown keeping fixation locked on center plus',
      draw(lt) {
        ctx.fillStyle = '#F8FAFC';
        ctx.fillRect(-300, -300, W + 600, H + 600);
        drawIllusionGrid(540, 840, 305);
        const step = Math.min(5, 1 + Math.floor((lt / span) * 5));
        const n = Math.max(1, 6 - step);
        K.countdown(n, 540, 315, 0.92 + 0.06 * Math.sin(lt * 16), n <= 2 ? '#FF595E' : '#1982C4');
      },
    });
    for (let k = 0; k < 5; k++) cue(st + (k * span) / 5, 'tock', { gain: 0.75 });
  }

  // ── S03: Pure Neutral Grey Canvas Snap (Retina Projects Ghost Colors!) ────
  {
    const st = cut(2);
    add({
      id: 'S03',
      at: st,
      cam: [540, 840],
      zoom: 0.02,
      note: '100% pure neutral grey screen triggering vivid afterimage colors',
      draw(lt) {
        ctx.fillStyle = '#D4D4D8';
        ctx.fillRect(-300, -300, W + 600, H + 600);
        // Subtle faint plus so eyes stay centered on the grey field
        ctx.strokeStyle = '#3F3F46';
        ctx.lineWidth = 8;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(522, 840); ctx.lineTo(558, 840);
        ctx.moveTo(540, 822); ctx.lineTo(540, 858);
        ctx.stroke();
        K.factCard('100% PURE GREY', 'SEE COLORS?!', 265, 0.95, '#1982C4');
      },
    });
    cue(st, 'sparkle', { dur: 1.2, gain: 0.75 });
  }

  // ── S04: Split Proof (Fake Ghost Colors vs Real #D4D4D8 Grey Pixels) ──────
  {
    const st = cut(3);
    add({
      id: 'S04',
      at: st,
      cam: [540, 620],
      zoom: 0.12,
      note: 'Split proof comparing ghost perception vs real grey pixels',
      draw(lt) {
        ctx.fillStyle = '#E4E4E7';
        ctx.fillRect(-200, -200, 740, H + 400);
        ctx.fillStyle = '#D4D4D8';
        ctx.fillRect(540, -200, 740, H + 400);
        ctx.fillStyle = C.ink;
        ctx.fillRect(534, -200, 12, H + 400);

        K.pill('WHAT YOU SAW', 270, 435, 32, '#FF595E', C.white, 1);
        K.pill('REAL PIXELS', 810, 435, 32, '#3F3F46', C.white, 1);

        // Left: ghost inverse squares
        const gSize = 155, gap = 12;
        for (const [dx, dy, col] of [
          [-gSize - gap, -gSize - gap, 'rgba(255, 110, 95, 0.75)'],
          [gap, -gSize - gap, 'rgba(130, 140, 255, 0.75)'],
          [-gSize - gap, gap, 'rgba(90, 230, 130, 0.75)'],
          [gap, gap, 'rgba(255, 175, 70, 0.75)'],
        ]) {
          ctx.beginPath();
          ctx.roundRect(270 + dx, 840 + dy, gSize, gSize, 20);
          ctx.fillStyle = col;
          ctx.fill();
        }
        // Right: solid grey swatch card
        ctx.beginPath();
        ctx.roundRect(650, 680, 320, 320, 32);
        ctx.fillStyle = '#D4D4D8';
        ctx.fill();
        ctx.lineWidth = 10;
        ctx.strokeStyle = C.ink;
        ctx.stroke();
        ctx.fillStyle = C.ink;
        ctx.font = '900 44px Inter';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('GREY', 810, 840);

        K.factCard('ZERO COLOR PIXELS', 'ALL IN YOUR HEAD!', 265, 0.95, '#FF595E');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'pop', { gain: 0.7 });
  }

  // ── S05: X-Ray Eye Cones Fatigued (R / G / B Receptors) ───────────────────
  {
    const st = cut(4);
    add({
      id: 'S05',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'X-ray eye showing fatigued R, G, B cone receptors',
      draw(lt, d, t) {
        K.xray(t);
        // Giant X-ray eyeball outline
        ctx.beginPath();
        ctx.ellipse(540, 740, 260, 175, 0, 0, Math.PI * 2);
        ctx.fillStyle = C.xnavy;
        ctx.fill();
        ctx.lineWidth = 12;
        ctx.strokeStyle = C.cyan;
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(540, 740, 96, 0, Math.PI * 2);
        ctx.fillStyle = '#38BDF8';
        ctx.fill();
        ctx.beginPath();
        ctx.arc(540, 740, 48, 0, Math.PI * 2);
        ctx.fillStyle = C.ink;
        ctx.fill();

        // Three draining R / G / B cone batteries
        const cones = [
          [260, 'RED CONE', '#EF4444', 0.25],
          [540, 'GREEN CONE', '#22C55E', 0.35],
          [820, 'BLUE CONE', '#3B82F6', 0.28],
        ];
        for (const [cx, lbl, col, lvl] of cones) {
          const drain = Math.max(0.15, lvl + 0.15 * Math.sin(lt * 8 + cx));
          ctx.beginPath();
          ctx.roundRect(cx - 85, 980, 170, 190, 24);
          ctx.fillStyle = '#0F172A';
          ctx.fill();
          ctx.lineWidth = 8;
          ctx.strokeStyle = col;
          ctx.stroke();

          ctx.beginPath();
          ctx.roundRect(cx - 72, 980 + 170 * (1 - drain), 144, 170 * drain, 14);
          ctx.fillStyle = col;
          ctx.fill();

          ctx.fillStyle = C.white;
          ctx.font = '900 26px Inter';
          ctx.textAlign = 'center';
          ctx.fillText(lbl, cx, 1020);
        }
        K.sparkles(540, 740, t, 8, '#FFD43B');
        K.factCard('PHOTORECEPTORS', 'CONE FATIGUE!', 265, 0.95, '#38BDF8');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.3, 'sizzle', { dur: 0.9, gain: 0.65 });
  }

  // ── S06: Brain Invents Opposite Ghost Colors ──────────────────────────────
  {
    const st = cut(5);
    add({
      id: 'S06',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'X-ray hero showing brain generating opposite color ghost signals',
      draw(lt, d, t) {
        ctx.fillStyle = '#1E1B4B';
        ctx.fillRect(-300, -300, W + 600, H + 600);
        K.man({
          x: 540,
          y: 1220,
          s: 1.35,
          xray: true,
          arm: K.ARM.point,
          eyes: 'wide',
          mouth: 'o',
          brow: 0.9,
        });
        K.sparkles(540, 680, t, 10, '#FFD43B');
        K.pill('OPPOSITE SIGNAL FIRED!', 540, 500, 34, '#EC4899', C.white, 1);
        K.factCard('RETINA REBOUND', 'FAKE COLORS!', 265, 0.95, '#EC4899');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'boing', { gain: 0.7 });
  }

  // ── S07: Loop Payoff Back Into Shot 1 ─────────────────────────────────────
  {
    const st = cut(6);
    add({
      id: 'S07',
      at: st,
      cam: [540, 840],
      zoom: 0.04,
      note: 'Loop back onto plus sign with binary comment debate card',
      draw(lt) {
        ctx.fillStyle = '#F8FAFC';
        ctx.fillRect(-300, -300, W + 600, H + 600);
        drawIllusionGrid(540, 840, 305);
        K.factCard('SAW COLOR ON GREY?', 'COMMENT YES / NO', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.2, 'pop', { gain: 0.7 });
  }

  return { shots: S, cues: CUES };
}
