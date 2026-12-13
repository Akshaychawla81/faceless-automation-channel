// BODY GLITCH #2: YOUR FOOT CAN'T DRAW A 6! — High-variety 7-cut visual Short (1080x1920 @ 30fps)
import { ctx, C, W, H, clamp, lerp, seg, eo, eio, eob, rnd, bigText } from './core/lib.js';
import { L, Le, Wd, T } from './core/timing.js';
import * as K from './core/kit.js';

function drawFootOrbit(cx, cy, r, ang, cw = true, col = '#1982C4') {
  ctx.save();
  ctx.translate(cx, cy);
  // Dashed circular track
  ctx.beginPath();
  ctx.arc(0, 0, r, 0, Math.PI * 2);
  ctx.strokeStyle = 'rgba(15, 23, 42, 0.22)';
  ctx.lineWidth = 14;
  ctx.setLineDash([24, 18]);
  ctx.stroke();
  ctx.setLineDash([]);

  // Direction arc arrow
  const dir = cw ? 1 : -1;
  ctx.beginPath();
  ctx.arc(0, 0, r, -0.8, 0.8);
  ctx.strokeStyle = col;
  ctx.lineWidth = 16;
  ctx.lineCap = 'round';
  ctx.stroke();

  // Moving sneaker on orbit
  const sx = Math.cos(ang * dir) * r * 0.45;
  const sy = Math.sin(ang * dir) * r * 0.45;
  ctx.save();
  ctx.translate(sx, sy);
  ctx.rotate(ang * dir * 0.25);
  ctx.beginPath();
  ctx.roundRect(-85, -42, 170, 74, 34);
  ctx.fillStyle = col;
  ctx.fill();
  ctx.lineWidth = 9;
  ctx.strokeStyle = C.ink;
  ctx.stroke();
  // White sole + toe cap
  ctx.beginPath();
  ctx.roundRect(-82, 16, 164, 24, 12);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.lineWidth = 6;
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(54, -8, 22, -Math.PI / 2, Math.PI / 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.restore();
  ctx.restore();
}

function drawSixTrace(cx, cy, s, prog = 1, col = '#FF595E') {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(s, s);
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // Bold outline "6" path
  const path = () => {
    ctx.beginPath();
    ctx.moveTo(75, -145);
    ctx.bezierCurveTo(-110, -145, -125, 130, 0, 130);
    ctx.bezierCurveTo(115, 130, 115, -15, -10, -15);
    ctx.bezierCurveTo(-95, -15, -95, 120, 0, 130);
  };
  path();
  ctx.strokeStyle = 'rgba(15, 23, 42, 0.16)';
  ctx.lineWidth = 40;
  ctx.stroke();

  path();
  ctx.strokeStyle = col;
  ctx.lineWidth = 28;
  ctx.stroke();

  // Moving tracer dot along spiral
  const a = prog * Math.PI * 2;
  const px = Math.cos(a) * 55;
  const py = 55 + Math.sin(a) * 55;
  ctx.beginPath();
  ctx.arc(px, py, 24, 0, Math.PI * 2);
  ctx.fillStyle = C.yellow;
  ctx.fill();
  ctx.lineWidth = 7;
  ctx.strokeStyle = C.ink;
  ctx.stroke();
  ctx.restore();
}

export function buildShots() {
  const S = [], CUES = [];
  const add = (o) => (S.push(o), o);
  const cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);

  // ── S01: Split-Screen Frame-1 Challenge (Foot CW vs Hand 6) ───────────────
  {
    const st = cut(0);
    add({
      id: 'S01',
      at: st,
      cam: [540, 560],
      zoom: 0.14,
      note: 'Split-screen Frame-1: spin foot clockwise while drawing 6',
      draw(lt) {
        ctx.fillStyle = '#E0F2FE';
        ctx.fillRect(-200, -200, 740, H + 400);
        ctx.fillStyle = '#FFE5E5';
        ctx.fillRect(540, -200, 740, H + 400);
        ctx.fillStyle = C.ink;
        ctx.fillRect(534, -200, 12, H + 400);

        K.pill('1. FOOT: CW', 270, 425, 34, '#1982C4', C.white, 1);
        K.pill('2. DRAW A 6', 810, 425, 34, '#FF595E', C.white, 1);

        drawFootOrbit(270, 860, 175, lt * 5, true, '#1982C4');
        drawSixTrace(810, 860, 1.1, lt * 1.4, '#FF595E');

        K.factCard('BODY GLITCH #2', 'TRY THIS RIGHT NOW', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#FF595E');
      },
    });
    cue(st + 0.1, 'pop', { gain: 0.7 });
  }

  // ── S02: Lab Scene + Countdown as Giant 6 Appears ─────────────────────────
  {
    const st = cut(1), sixT = Wd('six', 1) - st;
    add({
      id: 'S02',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Lab scene countdown with giant 6 drawn in mid-air',
      draw(lt, d, t) {
        K.labScene(t);
        const span = Math.max(0.8, sixT + 0.2);
        const step = Math.min(3, 1 + Math.floor(lt / (span / 3)));
        const n = Math.max(1, 4 - step);
        K.countdown(n, 540, 315, 0.95 + 0.06 * Math.sin(lt * 16), n === 1 ? '#FF595E' : '#1982C4');
        drawSixTrace(540, 880, 1.8, lt * 1.6, '#FF595E');
      },
    });
    cue(st, 'tock');
    cue(st + 0.45, 'tock');
    cue(st + 0.9, 'tock');
    cue(st + sixT, 'zip', { gain: 0.7 });
  }

  // ── S03: Room Hero Shock + Foot Flips Backward + Red X ────────────────────
  {
    const st = cut(2), flipT = Wd('flip', 2) - st;
    add({
      id: 'S03',
      at: st,
      cam: [540, 620],
      zoom: 0.12,
      note: 'Room hero shocked as foot reverses backward with Red X',
      draw(lt) {
        K.room();
        const shake = lt > flipT ? Math.sin(lt * 75) * 14 * Math.max(0, 1 - (lt - flipT) * 4) : 0;
        ctx.save();
        ctx.translate(shake, 0);

        K.man({
          x: 330,
          y: 1210,
          s: 1.45,
          arm: K.ARM.wave,
          eyes: 'wide',
          mouth: 'o',
          brow: 1,
        });
        drawFootOrbit(775, 890, 165, lt * 6, false, '#FF595E');
        if (lt > 0.12) {
          K.redX(775, 890, 0.58, eob(seg(lt, 0.12, 0.35)));
        }
        K.factCard('YOUR FOOT', 'REVERSED ITSELF!', 265, 0.95, '#FF595E');
        ctx.restore();
      },
    });
    cue(st, 'whoosh');
    cue(st + flipT, 'boing', { gain: 0.8 });
  }

  // ── S04: X-Ray Brain Jam ("YOUR BRAIN LITERALLY JAMS!") ───────────────────
  {
    const st = cut(3);
    add({
      id: 'S04',
      at: st,
      cam: [540, 620],
      zoom: 0.15,
      note: 'X-ray hero showing brain overload and signal jam warning',
      draw(lt, d, t) {
        K.xray(t);
        K.man({
          x: 540,
          y: 1200,
          s: 1.5,
          xray: true,
          arm: K.ARM.point,
          eyes: 'wide',
          mouth: 'o',
          brow: 1,
        });
        K.sparkles(540, 650, t, 10, '#FFD43B');
        K.warning(540, 650, 0.55 + 0.08 * Math.sin(lt * 20));
        K.factCard('TRY FIGHTING IT', 'SIGNAL JAM!', 265, 0.95, '#F59E0B');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.2, 'alarm', { dur: 1.2, gain: 0.65 });
  }

  // ── S05: Motor Cortex Collision Diagram (Dark Navy Contrast) ──────────────
  {
    const st = cut(4);
    add({
      id: 'S05',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Motor cortex hub wired to both right hand and right foot',
      draw(lt, d, t) {
        ctx.fillStyle = '#0F172A';
        ctx.fillRect(-300, -300, W + 600, H + 600);

        const pulse = 1 + 0.06 * Math.sin(lt * 12);
        // Master Motor Cortex hub
        ctx.save();
        ctx.translate(540, 640);
        ctx.scale(pulse, pulse);
        ctx.beginPath();
        ctx.roundRect(-270, -80, 540, 160, 44);
        ctx.fillStyle = '#8B5CF6';
        ctx.fill();
        ctx.lineWidth = 10;
        ctx.strokeStyle = C.white;
        ctx.stroke();
        ctx.fillStyle = C.white;
        ctx.font = '900 36px Inter';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText('LEFT MOTOR CORTEX', 0, 0);
        ctx.restore();

        // Two shared cables running down to HAND & FOOT
        ctx.strokeStyle = C.yellow;
        ctx.lineWidth = 20;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(430, 725);
        ctx.lineTo(290, 990);
        ctx.moveTo(650, 725);
        ctx.lineTo(790, 990);
        ctx.stroke();

        K.pill('RIGHT HAND', 290, 1020, 34, '#FF595E', C.white, 1);
        K.pill('RIGHT FOOT', 790, 1020, 34, '#1982C4', C.white, 1);
        K.burst(540, 820, 1.3, 0.7 + 0.3 * Math.sin(lt * 16));
        K.factCard('ONE SHARED HUB', 'RIGHT SIDE!', 265, 0.95, '#8B5CF6');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'sparkle', { dur: 0.9, gain: 0.65 });
  }

  // ── S06: Counter-Clockwise 6 Hijacks Foot Direction ───────────────────────
  {
    const st = cut(5);
    add({
      id: 'S06',
      at: st,
      cam: [540, 620],
      zoom: 0.14,
      note: 'Space backdrop showing counter-clockwise 6 hijacking foot',
      draw(lt, d, t) {
        K.spaceScene(t);
        drawSixTrace(320, 850, 1.15, -lt * 1.5, '#FF595E');
        K.arrow(540, 850, 180, 0, 1);
        drawFootOrbit(770, 850, 165, lt * 6, false, '#38BDF8');

        K.pill('HAND: CCW', 320, 560, 34, '#FF595E', C.white, 1);
        K.pill('FOOT: HIJACKED!', 770, 560, 34, '#1982C4', C.white, 1);
        K.factCard('DIRECTION CLASH', 'HAND WINS!', 265, 0.95, '#FF595E');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.35, 'slam', { gain: 0.75 });
  }

  // ── S07: Debate Loop Payoff ("DID IT FLIP? / COMMENT YES / NO") ─────────────
  {
    const st = cut(6);
    add({
      id: 'S07',
      at: st,
      cam: [540, 580],
      zoom: 0.15,
      note: 'Final challenge loop back to Shot 1 with binary comment prompt',
      draw(lt) {
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#FFF1E6');
        g.addColorStop(1, '#FFD6BA');
        ctx.fillStyle = g;
        ctx.fillRect(-300, -300, W + 600, H + 600);

        drawFootOrbit(540, 880, 210, lt * 6, false, '#FF595E');
        K.shockLines(540, 880, 230, 0.7 + 0.3 * Math.sin(lt * 16));
        K.factCard('DID IT REVERSE?', 'COMMENT YES / NO', 265, 0.95 + 0.02 * Math.sin(lt * 8), '#1982C4');
      },
    });
    cue(st, 'whoosh');
    cue(st + 0.25, 'pop', { gain: 0.7 });
  }

  return { shots: S, cues: CUES };
}
