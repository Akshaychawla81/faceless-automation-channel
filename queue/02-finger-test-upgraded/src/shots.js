// 99% FAIL THIS FINGER TEST! — Upgraded high-variety visual Short (1080x1920 @ 30fps)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText } from './core/lib.js';
import { L, Le, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawHand(cx, cy, s, { middleFold = 0, ringLift = 0, strain = 0, xray = false } = {}) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s, s);

  const skin = xray ? C.xnavy : C.skin;
  const edge = xray ? C.cyan : C.ink;
  const shade = xray ? '#0E7490' : C.skinShade;

  // Forearm / wrist
  ctx.beginPath();
  ctx.roundRect(-78, 120, 156, 220, 32);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 10;
  ctx.strokeStyle = edge;
  ctx.stroke();

  // Four main fingers: Index (-96), Middle (-32), Ring (+32), Pinky (+96)
  const specs = [
    { x: -96, h: 195, w: 48, fold: 0, lift: 0, col: skin },
    { x: -32, h: 225, w: 50, fold: middleFold, lift: 0, col: middleFold > 0.5 ? shade : skin },
    { x: 32, h: 205, w: 48, fold: 0, lift: ringLift, col: strain > 0.2 ? '#FCA5A5' : skin },
    { x: 96, h: 158, w: 44, fold: 0, lift: 0, col: skin },
  ];

  for (const f of specs) {
    const vib = strain > 0 && f.x === 32 ? Math.sin(strain * 60) * 6 : 0;
    const len = lerp(f.h, 58, f.fold) + f.lift * 34;
    const yTop = -85 - len;
    ctx.save();
    ctx.translate(f.x + vib, 0);
    ctx.beginPath();
    ctx.roundRect(-f.w / 2, yTop, f.w, len + 45, f.w / 2);
    ctx.fillStyle = f.col;
    ctx.fill();
    ctx.lineWidth = 9;
    ctx.strokeStyle = edge;
    ctx.stroke();

    // Knuckle / nail detail
    if (f.fold > 0.5) {
      ctx.beginPath();
      ctx.ellipse(0, yTop + 26, f.w * 0.34, 16, 0, 0, Math.PI * 2);
      ctx.fillStyle = xray ? C.cyan : C.white;
      ctx.globalAlpha = 0.65;
      ctx.fill();
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  }

  // Thumb on left
  ctx.save();
  ctx.translate(-128, 30);
  ctx.rotate(-0.55);
  ctx.beginPath();
  ctx.roundRect(-24, -135, 48, 160, 24);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 9;
  ctx.strokeStyle = edge;
  ctx.stroke();
  ctx.restore();

  // Palm
  ctx.beginPath();
  ctx.roundRect(-132, -95, 264, 245, 58);
  ctx.fillStyle = skin;
  ctx.fill();
  ctx.lineWidth = 10;
  ctx.strokeStyle = edge;
  ctx.stroke();

  // Folded middle fingertip tuck circle on palm
  if (middleFold > 0.4) {
    ctx.beginPath();
    ctx.roundRect(-58, -10, 52, 66, 24);
    ctx.fillStyle = skin;
    ctx.fill();
    ctx.lineWidth = 9;
    ctx.strokeStyle = edge;
    ctx.stroke();
  }

  // X-ray glowing tendons inside hand if xray=true
  if (xray) {
    ctx.strokeStyle = C.yellow;
    ctx.lineWidth = 12;
    ctx.lineCap = 'round';
    // Shared Y-tendon from wrist splitting to Middle (-32) & Ring (+32)
    ctx.beginPath();
    ctx.moveTo(0, 310);
    ctx.lineTo(0, 25);
    ctx.lineTo(-32, -140);
    ctx.moveTo(0, 25);
    ctx.lineTo(32, -250);
    ctx.stroke();

    ctx.fillStyle = C.red;
    ctx.beginPath();
    ctx.arc(0, 25, 18, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── S01: Split-Screen Frame-1 Challenge (Zero Delay) ──────────────────────
  {
    const st = cut(0);
    add({
      id: 'S01',
      at: st,
      cam: [540, 560],
      zoom: 0.14,
      note: 'Split-screen Frame-1 challenge: fold middle finger vs try lifting ring',
      draw(lt, d, t) {
        ctx.fillStyle = '#FFE5E5';
        ctx.fillRect(-200, -200, 740, H + 400);
        ctx.fillStyle = '#E0F2FE';
        ctx.fillRect(540, -200, 740, H + 400);
        ctx.fillStyle = C.ink;
        ctx.fillRect(534, -200, 12, H + 400);

        K.pill('1. FOLD MIDDLE', 270, 425, 34, '#FF595E', C.white, 1);
        K.pill('2. LIFT RING?', 810, 425, 34, '#1982C4', C.white, 1);

        const foldP = eio(seg(lt, 0.2, 1.1));
        drawHand(270, 900, 0.92, { middleFold: foldP });
        drawHand(810, 900, 0.92, { middleFold: 1, strain: lt + 0.5 });

        K.shockLines(840, 680, 115, 0.65 + 0.35 * Math.sin(lt * 16));
        K.factCard('99% FAIL THIS!', 'TRY IT RIGHT NOW', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#FF595E');
      },
    });
    cue(st + 0.1, 'pop', { gain: 0.7 });
  }

  // ── S02: Lab Countdown (3-2-1) + Straining Ring Finger ────────────────────
  {
    const st = cut(1), liftT = Wd('lift', 1) - st;
    add({
      id: 'S02',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Lab scene with 3-2-1 countdown and shaking ring finger',
      draw(lt, d, t) {
        K.labScene(t);
        const span = Math.max(0.9, liftT + 0.15);
        const step = Math.min(3, 1 + Math.floor(lt / (span / 3)));
        const n = Math.max(1, 4 - step);
        K.countdown(n, 540, 315, 0.95 + 0.08 * Math.sin(lt * 18), n === 1 ? '#FF595E' : '#1982C4');

        drawHand(540, 920, 1.32, { middleFold: 1, strain: lt + 0.3 });
        if (lt > liftT) {
          bigText('PULL!', 830, 560, 86, C.red, -0.14, eob(seg(lt, liftT, liftT + 0.15)));
        }
      },
    });
    cue(st, 'tock');
    cue(st + 0.45, 'tock');
    cue(st + 0.9, 'tock');
    cue(st + liftT, 'boing', { gain: 0.75 });
  }

  // ── S03: Room Hero Shock + Red X Slam ("STUCK SOLID!") ────────────────────
  {
    const st = cut(2), gluedT = Wd('glued', 2) - st;
    add({
      id: 'S03',
      at: st,
      cam: [540, 620],
      zoom: 0.12,
      note: 'Room reaction with hero shocked and Red X slamming on stuck finger',
      draw(lt, d, t) {
        K.room();
        const shake = lt > gluedT ? Math.sin(lt * 80) * 14 * Math.max(0, 1 - (lt - gluedT) * 4) : 0;
        ctx.save();
        ctx.translate(shake, 0);

        K.man({
          x: 340,
          y: 1210,
          s: 1.45,
          arm: K.ARM.wave,
          eyes: 'wide',
          mouth: 'o',
          brow: 1,
        });
        drawHand(770, 910, 1.0, { middleFold: 1, strain: 1.2 });
        if (lt > 0.12) {
          K.redX(770, 850, 0.65, eob(seg(lt, 0.12, 0.35)));
        }
        K.factCard('RING FINGER', 'LOCKED SOLID!', 265, 0.95, '#FF595E');
        ctx.restore();
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.15, 'slam', { gain: 0.85 });
  }

  // ── S04: X-Ray Arm Reveal (Hidden Catch Inside) ───────────────────────────
  {
    const st = cut(3);
    add({
      id: 'S04',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'X-ray arm & hand revealing glowing Y-shaped extensor tendon',
      draw(lt, d, t) {
        K.xray(t);
        drawHand(540, 940, 1.35, { middleFold: 1, xray: true });
        K.sparkles(540, 965, t, 8, '#FFD43B');
        K.tag('SHARED NODE', 235, 680, 520, 965, 44, eob(seg(lt, 0.2, 0.5)));
        K.factCard('THE HIDDEN CATCH', 'LOOK INSIDE!', 265, 0.95, '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'sparkle', { dur: 0.9, gain: 0.7 });
  }

  // ── S05: Tendon Pulley Tension Diagram (Vibrant Dark Contrast) ──────────────
  {
    const st = cut(4);
    add({
      id: 'S05',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Animated tendon pulley showing middle and ring tethered to one rope',
      draw(lt, d, t) {
        ctx.fillStyle = '#0F172A';
        ctx.fillRect(-300, -300, W + 600, H + 600);

        const tug = Math.sin(lt * 9) * 18;
        // Anchor muscle block at bottom
        ctx.beginPath();
        ctx.roundRect(350, 1080, 380, 140, 36);
        ctx.fillStyle = C.pink;
        ctx.fill();
        ctx.lineWidth = 10;
        ctx.strokeStyle = C.pinkDark;
        ctx.stroke();
        ctx.fillStyle = C.white;
        ctx.font = '900 42px Inter';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('EXTENSOR MUSCLE', 540, 1150);

        // Glowing Y-cable connecting muscle to BOTH middle & ring finger nodes
        ctx.strokeStyle = C.yellow;
        ctx.lineWidth = 22;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(540, 1080);
        ctx.lineTo(540, 860 + tug * 0.4);
        ctx.lineTo(350, 620 + tug);
        ctx.moveTo(540, 860 + tug * 0.4);
        ctx.lineTo(730, 580 - tug);
        ctx.stroke();

        // Middle & Ring finger caps
        for (const [fx, fy, lbl, col] of [
          [350, 600 + tug, 'MIDDLE', '#FF595E'],
          [730, 560 - tug, 'RING', '#38BDF8'],
        ]) {
          ctx.beginPath();
          ctx.arc(fx, fy, 92, 0, Math.PI * 2);
          ctx.fillStyle = col;
          ctx.fill();
          ctx.lineWidth = 10;
          ctx.strokeStyle = C.white;
          ctx.stroke();
          ctx.fillStyle = C.white;
          ctx.font = '900 36px Inter';
          ctx.fillText(lbl, fx, fy);
        }

        // Tension junction knot
        ctx.beginPath();
        ctx.arc(540, 860 + tug * 0.4, 34, 0, Math.PI * 2);
        ctx.fillStyle = C.red;
        ctx.fill();
        ctx.lineWidth = 8;
        ctx.strokeStyle = C.white;
        ctx.stroke();

        K.factCard('ONE COMMON TENDON', 'SAME CABLE!', 265, 0.95, '#FF595E');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.3, 'pop', { gain: 0.7 });
  }

  // ── S06: Two Puppets on One String (X-Ray Brain Signal Blocked) ───────────
  {
    const st = cut(5);
    add({
      id: 'S06',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Puppet cross-bar + X-ray hero showing shared tendon tether',
      draw(lt, d, t) {
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#1E1B4B');
        g.addColorStop(1, '#312E81');
        ctx.fillStyle = g;
        ctx.fillRect(-300, -300, W + 600, H + 600);

        const swing = Math.sin(lt * 7) * 0.14;
        // Puppet control bar at top
        ctx.save();
        ctx.translate(540, 500);
        ctx.rotate(swing);
        ctx.beginPath();
        ctx.roundRect(-240, -24, 480, 48, 24);
        ctx.fillStyle = '#F59E0B';
        ctx.fill();
        ctx.lineWidth = 9;
        ctx.strokeStyle = C.ink;
        ctx.stroke();
        ctx.restore();

        // Single master string pulling both
        const dy = Math.sin(swing) * 160;
        ctx.strokeStyle = C.yellow;
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.moveTo(275, 500 - dy * 1.1);
        ctx.lineTo(275, 680);
        ctx.moveTo(805, 500 + dy * 1.1);
        ctx.lineTo(805, 680);
        ctx.stroke();

        // Two tethered blocks ("MIDDLE" pinned down, "RING" trapped)
        K.pill('MIDDLE: PINNED', 275, 700, 30, '#FF595E', C.white, 1);
        K.pill('RING: TRAPPED!', 805, 700, 30, '#1982C4', C.white, 1);

        K.man({
          x: 540,
          y: 1310,
          s: 0.96,
          xray: true,
          arm: K.ARM.point,
          eyes: 'wide',
          mouth: 'o',
          brow: 0.8,
        });
        K.factCard('ZERO INDEPENDENCE', 'TWO PUPPETS!', 265, 0.95, '#F59E0B');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.3, 'boing', { gain: 0.65 });
  }

  // ── S07: Debate Loop Payoff ("DID IT LIFT? / COMMENT YES / NO") ────────────
  {
    const st = cut(6);
    add({
      id: 'S07',
      at: st,
      cam: [540, 580],
      zoom: 0.16,
      note: 'Final challenge loop back to Shot 1 with binary comment prompt',
      draw(lt, d, t) {
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#FFF1E6');
        g.addColorStop(1, '#FFD6BA');
        ctx.fillStyle = g;
        ctx.fillRect(-300, -300, W + 600, H + 600);

        drawHand(540, 910, 1.3, { middleFold: 1, strain: lt + 1.0 });
        K.shockLines(575, 580, 130, 0.7 + 0.3 * Math.sin(lt * 16));
        K.factCard('DID YOURS LIFT?', 'COMMENT YES / NO', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'pop', { gain: 0.7 });
  }

  return { shots: S, cues: CUES };
}
