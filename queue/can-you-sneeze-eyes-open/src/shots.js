// CAN YOU SNEEZE WITH YOUR EYES OPEN? — Fast-paced all-ages science Short (1080x1920 @ 30fps)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText } from './core/lib.js';
import { L, Le, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawBigEye(cx, cy, rx, ry, pupilR, openAmt, lookX = 0, strain = 0) {
  ctx.save();
  ctx.translate(cx, cy);
  // Subtle eyelid shadow & socket
  ctx.beginPath();
  ctx.ellipse(0, 6, rx + 14, ry + 14, 0, 0, Math.PI * 2);
  ctx.fillStyle = '#E8C5B0';
  ctx.fill();

  // Sclera (white of eye)
  ctx.beginPath();
  ctx.ellipse(0, 0, rx, Math.max(10, ry * openAmt), 0, 0, Math.PI * 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.lineWidth = 10;
  ctx.strokeStyle = C.ink;
  ctx.stroke();

  if (openAmt > 0.18) {
    ctx.save();
    ctx.clip();
    // Red strain veins when building sneeze pressure
    if (strain > 0) {
      ctx.strokeStyle = C.red;
      ctx.lineWidth = 4;
      ctx.globalAlpha = clamp(strain);
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2 + 0.3;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * rx * 0.95, Math.sin(a) * ry * 0.95);
        ctx.lineTo(Math.cos(a) * rx * 0.52, Math.sin(a) * ry * 0.52);
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
    // Iris + pupil
    const px = lookX * rx * 0.25;
    ctx.beginPath();
    ctx.arc(px, 0, pupilR * 1.45, 0, Math.PI * 2);
    ctx.fillStyle = '#1982C4';
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = C.ink;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(px, 0, pupilR * 0.78, 0, Math.PI * 2);
    ctx.fillStyle = C.ink;
    ctx.fill();

    // Specular highlight
    ctx.beginPath();
    ctx.arc(px - pupilR * 0.42, -pupilR * 0.42, pupilR * 0.28, 0, Math.PI * 2);
    ctx.fillStyle = C.white;
    ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── S01: EXTREME CLOSE-UP Frame-1 Hook (Eyes Wide Open + Sneeze Tremor) ──
  {
    const st = cut(0);
    add({
      id: 'S01',
      at: st,
      cam: [540, 560],
      zoom: 0.22,
      note: 'Frame-1 extreme close-up: wide open eyes shaking before sneeze',
      draw(lt, d, t) {
        // Vibrant coral-warm backdrop
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#FFF1E6');
        g.addColorStop(1, '#FFD6BA');
        ctx.fillStyle = g;
        ctx.fillRect(-300, -300, W + 600, H + 600);

        const vib = Math.sin(lt * 32) * 5;
        // Oversized wide-open eyes (>620px total span)
        drawBigEye(330 + vib, 860, 175, 195, 62, 1.0, Math.sin(lt * 8) * 0.15, 0.35 + 0.35 * Math.sin(lt * 10));
        drawBigEye(750 + vib, 860, 175, 195, 62, 1.0, Math.sin(lt * 8) * 0.15, 0.35 + 0.35 * Math.sin(lt * 10));

        // Raised tense eyebrows
        ctx.strokeStyle = C.ink;
        ctx.lineWidth = 22;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(185, 615 + vib * 0.4);
        ctx.quadraticCurveTo(330, 560, 465, 615);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(615, 615);
        ctx.quadraticCurveTo(750, 560, 895, 615 + vib * 0.4);
        ctx.stroke();

        K.shockLines(540, 840, 355, 0.75 + 0.25 * Math.sin(lt * 16));
        K.factCard('SNEEZE CHALLENGE', 'EYES STAY OPEN?', 265, 0.94 + 0.03 * Math.sin(lt * 8), '#FF595E');
      },
    });
    cue(st + 0.05, 'inhale', { dur: 1.0, gain: 0.7 });
    cue(st + 0.2, 'pop', { gain: 0.6 });
  }

  // ── S02: 3-2-1 Countdown + Eyeball Strain ─────────────────────────────────
  {
    const st = cut(1), popT = Wd('pop', 1) - st;
    add({
      id: 'S02',
      at: st,
      cam: [540, 830],
      zoom: 0.2,
      note: '3-2-1 countdown as eyeball strains forward on POP',
      draw(lt, d, t) {
        K.labScene(t);
        const span = Math.max(0.8, popT - 0.15);
        const step = Math.min(3, 1 + Math.floor(lt / (span / 3)));
        const n = Math.max(1, 4 - step);
        const pulse = eob(seg((lt % (span / 3)), 0, 0.16));
        K.countdown(n, 540, 320, 0.9 + 0.15 * pulse, n === 1 ? '#FF595E' : '#1982C4');

        // Giant central eyeball springing forward
        const popAnim = lt > popT ? eob(seg(lt, popT, popT + 0.25)) : 0;
        const sc = 1 + 0.28 * popAnim + 0.05 * Math.sin(lt * 32);
        ctx.save();
        ctx.translate(540, 860);
        ctx.scale(sc, sc);
        drawBigEye(0, 0, 230, 230, 74, 1.0, 0, 0.85);
        ctx.restore();

        if (lt > popT) {
          K.shockLines(540, 860, 280, clamp((lt - popT) * 5));
          bigText('POP?!', 540, 560, 108, C.red, -0.08, eob(seg(lt, popT, popT + 0.15)));
        }
      },
    });
    cue(st, 'tock');
    cue(st + 0.45, 'tock');
    cue(st + 0.9, 'tock');
    cue(st + popT, 'boing', { gain: 0.8 });
  }

  // ── S03: Myth Busted Slam + Ocular Muscle Lock ────────────────────────────
  {
    const st = cut(2), mythT = Wd('myth', 2) - st, lockT = Wd('lock', 2) - st;
    add({
      id: 'S03',
      at: st,
      cam: [540, 820],
      zoom: 0.14,
      note: 'X-ray eye socket with 6 ocular muscles locking eyeball + RED X slam',
      draw(lt, d, t) {
        K.xray(t);
        const shake = lt > mythT ? Math.sin(lt * 85) * 14 * Math.max(0, 1 - (lt - mythT) * 4) : 0;
        ctx.save();
        ctx.translate(shake, 0);

        // Skull socket ring
        ctx.beginPath();
        ctx.arc(540, 850, 320, 0, Math.PI * 2);
        ctx.fillStyle = C.xnavy;
        ctx.fill();
        ctx.lineWidth = 14;
        ctx.strokeStyle = C.cyan;
        ctx.stroke();

        // 6 glowing muscle anchor bands holding the eyeball firmly inside
        const lockP = clamp((lt - lockT * 0.4) * 3);
        const tension = 0.5 + 0.5 * Math.sin(lt * 14);
        ctx.lineCap = 'round';
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * Math.PI * 2 + 0.25;
          const x1 = 540 + Math.cos(a) * 160;
          const y1 = 850 + Math.sin(a) * 160;
          const x2 = 540 + Math.cos(a) * 310;
          const y2 = 850 + Math.sin(a) * 310;
          ctx.strokeStyle = C.pinkDark;
          ctx.lineWidth = 42 + tension * 8 * lockP;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
          ctx.strokeStyle = C.pink;
          ctx.lineWidth = 28 + tension * 6 * lockP;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        }

        drawBigEye(540, 850, 175, 175, 58, 1.0, 0, 0.2);

        // Red X slams on "MYTH" then fades gently to reveal muscles
        if (lt > mythT && lt < mythT + 1.05) {
          const p = seg(lt, mythT, mythT + 0.2);
          const alpha = clamp(p * 3) * clamp((mythT + 1.05 - lt) * 3);
          K.redX(540, 850, lerp(1.5, 0.95, eo(p)), alpha);
        }
        K.factCard('EYEBALLS POP?', 'TOTAL MYTH!', 240, eob(seg(lt, 0.05, 0.3)), '#FF595E');
        ctx.restore();
      },
    });
    cue(st, 'whoosh');
    cue(st + mythT, 'slam', { gain: 0.85 });
    cue(st + lockT, 'pop', { gain: 0.65 });
  }

  // ── S04: Brain-to-Eye Protective Blink Reflex ─────────────────────────────
  {
    const st = cut(3), blinkT = Wd('blink', 3) - st;
    add({
      id: 'S04',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'X-ray hero showing brain nerve pulse firing fast protective blink',
      draw(lt, d, t) {
        K.xray(t);
        const blinkCycle = (lt * 2.8) % 1;
        const eyesClosed = lt > blinkT * 0.5 && blinkCycle < 0.48;
        K.man({
          x: 540,
          y: 1200,
          s: 1.55,
          xray: true,
          arm: K.ARM.point,
          eyes: eyesClosed ? 'closed' : 'wide',
          mouth: 'o',
          brow: 0.9,
        });

        // Glowing neural signal arc shooting toward head/eyes
        const sig = seg(lt, 0.1, Math.max(0.5, blinkT));
        if (sig > 0) {
          const sy = lerp(740, 640, eo(sig));
          ctx.save();
          ctx.strokeStyle = C.yellow;
          ctx.lineWidth = 12;
          ctx.beginPath();
          ctx.arc(540, 655, 130 + Math.sin(lt * 20) * 10, 0, Math.PI * 2);
          ctx.globalAlpha = 0.55 + 0.4 * Math.sin(lt * 24);
          ctx.stroke();
          ctx.restore();
          K.sparkles(540, sy, t, 8, '#FFD43B');
        }
        K.factCard('BRAIN REFLEX', 'AUTO BLINK!', 270, 0.92 * eob(seg(lt, 0.05, 0.3)), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'sparkle', { dur: 0.9, gain: 0.7 });
    cue(st + blinkT, 'zip', { gain: 0.65 });
  }

  // ── S05: Sneeze Blasts Germs at Highway Speed ─────────────────────────────
  {
    const st = cut(4), blastT = Wd('blasts', 4) - st;
    add({
      id: 'S05',
      at: st,
      cam: [540, 640],
      zoom: 0.12,
      note: 'Side-profile sneeze jet blasting glowing germ droplets across frame',
      draw(lt, d, t) {
        // High-energy dark backdrop
        ctx.fillStyle = '#111827';
        ctx.fillRect(-300, -300, W + 600, H + 600);

        // Stylized profile face on left edge blasting rightwards
        ctx.save();
        ctx.fillStyle = C.skin;
        ctx.strokeStyle = C.ink;
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.arc(140, 820, 210, -Math.PI * 0.55, Math.PI * 0.55);
        ctx.lineTo(60, 1080);
        ctx.lineTo(-80, 1080);
        ctx.lineTo(-80, 560);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
        // Closed eye during sneeze blast
        ctx.beginPath();
        ctx.arc(190, 740, 26, 0.15 * Math.PI, 0.85 * Math.PI);
        ctx.strokeStyle = C.ink;
        ctx.lineWidth = 10;
        ctx.stroke();
        ctx.restore();

        // Blast cone + speeding germ particles
        const b = clamp((lt - Math.max(0.05, blastT - 0.2)) * 2.5);
        if (b > 0) {
          ctx.save();
          const coneGrad = ctx.createLinearGradient(280, 860, 1080, 860);
          coneGrad.addColorStop(0, 'rgba(56, 189, 248, 0.65)');
          coneGrad.addColorStop(1, 'rgba(138, 201, 38, 0.05)');
          ctx.fillStyle = coneGrad;
          ctx.beginPath();
          ctx.moveTo(270, 845);
          ctx.lineTo(1140, 520);
          ctx.lineTo(1140, 1180);
          ctx.closePath();
          ctx.fill();

          for (let i = 0; i < 28; i++) {
            const p = (lt * (1.2 + rnd(i) * 0.9) + rnd(i + 7)) % 1;
            const x = lerp(290, 1120, p);
            const spread = (rnd(i + 15) - 0.5) * 620 * p;
            const y = 850 + spread + Math.sin(t * 10 + i) * 12;
            const r = 10 + rnd(i + 30) * 18;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fillStyle = i % 3 === 0 ? '#8AC926' : i % 3 === 1 ? '#FFD43B' : '#38BDF8';
            ctx.fill();
            ctx.lineWidth = 4;
            ctx.strokeStyle = C.ink;
            ctx.stroke();
          }
          K.speedLines(860, 850, 0.85);
          ctx.restore();
        }
        K.factCard('SNEEZE BLAST', 'HIGHWAY SPEED!', 270, 0.92 * eob(seg(lt, 0.05, 0.3)), '#8AC926');
      },
    });
    cue(st, 'whoosh');
    cue(st + Math.max(0.1, blastT), 'whoosh', { dur: 0.6, gain: 0.95 });
    cue(st + Math.max(0.2, blastT + 0.1), 'bubbles', { dur: 1.0, gain: 0.7 });
  }

  // ── S06: Split-Screen MYTH vs FACT + Eyes Forced Open ─────────────────────
  {
    const st = cut(5);
    add({
      id: 'S06',
      at: st,
      cam: [540, 660],
      zoom: 0.1,
      note: 'Split-screen MYTH vs FACT comparison with open-eyed hero',
      draw(lt, d, t) {
        // Left panel: MYTH (coral red) | Right panel: FACT (mint/teal)
        ctx.fillStyle = '#FFE5E5';
        ctx.fillRect(-200, -200, 740, H + 400);
        ctx.fillStyle = '#DCFCE7';
        ctx.fillRect(540, -200, 740, H + 400);

        // Center divider
        ctx.fillStyle = C.ink;
        ctx.fillRect(533, -200, 14, H + 400);

        // Left & right header badges (kept below factCard, above captions)
        K.pill('MYTH: POP', 270, 470, 40, '#FF595E', C.white, eob(seg(lt, 0.05, 0.3)));
        K.pill('FACT: SAFE', 810, 470, 40, '#16A34A', C.white, eob(seg(lt, 0.12, 0.38)));

        // Left mini eyeball + Red X
        drawBigEye(270, 760, 115, 115, 38, 1.0, 0, 0.9);
        K.redX(270, 760, 0.45, eob(seg(lt, 0.2, 0.45)));

        // Right hero confidently forcing eyes wide open
        K.man({
          x: 785,
          y: 1030,
          s: 0.94,
          arm: K.ARM.point,
          eyes: 'wide',
          mouth: 'grin',
          brow: 0.8,
        });
        K.sparkles(785, 650, t, 8, '#FFD43B');

        K.factCard('CAN YOU DO IT?', 'YES — RARE!', 270, 0.92 * eob(seg(lt, 0.05, 0.3)), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.3, 'sparkle', { dur: 0.8, gain: 0.65 });
  }

  // ── S07: Loop Payoff Back Into Shot 1 ─────────────────────────────────────
  {
    const st = cut(6);
    add({
      id: 'S07',
      at: st,
      cam: [540, 560],
      zoom: 0.2,
      note: 'Zoom back into wide-open eyes looping seamlessly into Shot 1',
      draw(lt, d, t) {
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#FFF1E6');
        g.addColorStop(1, '#FFD6BA');
        ctx.fillStyle = g;
        ctx.fillRect(-300, -300, W + 600, H + 600);

        const vib = Math.sin(lt * 45) * 4;
        drawBigEye(330 + vib, 860, 175, 195, 62, 1.0, 0, 0.25);
        drawBigEye(750 + vib, 860, 175, 195, 62, 1.0, 0, 0.25);

        K.shockLines(540, 840, 355, 0.6 + 0.3 * Math.sin(lt * 14));
        K.factCard('DID IT WORK?', 'COMMENT YES / NO', 265, 0.94 + 0.03 * Math.sin(lt * 8), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'pop', { gain: 0.65 });
  }

  return { shots: S, cues: CUES };
}
