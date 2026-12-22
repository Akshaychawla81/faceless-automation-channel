// Render 1080x1920 photoreal-lit 3D dark-studio macro stills via Three.js + headless Chrome CDP.
// Usage: node scripts/render_3d_stills.mjs <scenes_3d.json> <assets_dir>
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const [specPath, outDir] = process.argv.slice(2);
if (!specPath || !outDir) {
  console.error('Usage: node scripts/render_3d_stills.mjs <scenes_3d.json> <assets_dir>');
  process.exit(1);
}

const CHROME = [
  process.env.CHROME,
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
].find((p) => p && fs.existsSync(p));

if (!CHROME) throw new Error('Chrome not found for 3D macro rendering');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
fs.mkdirSync(outDir, { recursive: true });

const HTML = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  html, body { margin: 0; padding: 0; width: 1080px; height: 1920px; overflow: hidden; background: #070b14; }
  canvas { display: block; width: 1080px; height: 1920px; }
</style>
<script type="module">
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js';

const canvas = document.createElement('canvas');
canvas.width = 1080;
canvas.height = 1920;
document.body.appendChild(canvas);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: false });
renderer.setSize(1080, 1920, false);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.25;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

function makeBrushedTexture() {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#808080';
  g.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 256; y++) {
    const v = 110 + Math.floor(Math.random() * 40);
    g.fillStyle = 'rgb(' + v + ',' + v + ',' + v + ')';
    g.fillRect(0, y, 256, 1);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  return tex;
}

function makeGlowSprite(hexColor, size = 12) {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const g = c.getContext('2d');
  const col = new THREE.Color(hexColor);
  const rgb = Math.round(col.r * 255) + ',' + Math.round(col.g * 255) + ',' + Math.round(col.b * 255);
  const grad = g.createRadialGradient(128, 128, 4, 128, 128, 126);
  grad.addColorStop(0, 'rgba(' + rgb + ',0.92)');
  grad.addColorStop(0.32, 'rgba(' + rgb + ',0.38)');
  grad.addColorStop(1, 'rgba(' + rgb + ',0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 256, 256);
  const tex = new THREE.CanvasTexture(c);
  const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  const sp = new THREE.Sprite(mat);
  sp.scale.set(size, size, 1);
  return sp;
}

function makeStudioEnv() {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color('#091020');
  const topLight = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), new THREE.MeshBasicMaterial({ color: '#e2e8f0', side: THREE.DoubleSide }));
  topLight.position.set(0, 12, 4); topLight.rotation.x = Math.PI / 2;
  envScene.add(topLight);
  const warmPanel = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), new THREE.MeshBasicMaterial({ color: '#fb923c', side: THREE.DoubleSide }));
  warmPanel.position.set(-12, 2, 2); warmPanel.rotation.y = Math.PI / 2;
  envScene.add(warmPanel);
  const coolPanel = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), new THREE.MeshBasicMaterial({ color: '#38bdf8', side: THREE.DoubleSide }));
  coolPanel.position.set(12, 3, -2); coolPanel.rotation.y = -Math.PI / 2;
  envScene.add(coolPanel);
  return pmrem.fromScene(envScene, 0.04).texture;
}

const brushTex = makeBrushedTexture();
const envMap = makeStudioEnv();

window.renderMacroScene = (cfg) => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(cfg.bg || '#070b14');
  scene.fog = new THREE.FogExp2(cfg.bg || '#070b14', 0.045);
  scene.environment = envMap;

  const cam = cfg.camera || {};
  const camera = new THREE.PerspectiveCamera(cam.fov || 36, 1080 / 1920, 0.1, 100);
  const cp = cam.pos || [3.8, 2.2, 7.6];
  const ct = cam.target || [0, -0.1, 0];
  camera.position.set(cp[0], cp[1], cp[2]);
  camera.lookAt(ct[0], ct[1], ct[2]);

  scene.add(new THREE.AmbientLight('#1e293b', 0.9));
  const key = new THREE.DirectionalLight(cfg.key_color || '#fff1d6', 3.4);
  key.position.set(5, 8, 6);
  key.castShadow = true;
  scene.add(key);

  const rim = new THREE.DirectionalLight(cfg.rim_color || '#38bdf8', 2.8);
  rim.position.set(-6, 4, -5);
  scene.add(rim);

  const fill = new THREE.PointLight(cfg.glow_color || '#f59e0b', 18, 20, 1.4);
  fill.position.set(0, 0.2, 2.4);
  scene.add(fill);

  // Subtle dark studio ground plane
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(40, 40),
    new THREE.MeshStandardMaterial({ color: '#050811', roughness: 0.35, metalness: 0.75 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -3.4;
  floor.receiveShadow = true;
  scene.add(floor);

  // Atmospheric radial glow behind hero
  const bgGlow = makeGlowSprite(cfg.glow_color || '#f59e0b', 11);
  bgGlow.position.set(0, -0.2, -3.2);
  scene.add(bgGlow);

  for (const obj of (cfg.objects || [])) {
    const kind = obj.type || 'sphere';
    const pos = obj.pos || [0, 0, 0];
    const rot = obj.rot || [0, 0, 0];
    const scl = obj.scale || [1, 1, 1];
    const col = obj.color || '#94a3b8';

    let mat;
    if (obj.glass) {
      mat = new THREE.MeshPhysicalMaterial({
        color: col,
        roughness: obj.roughness ?? 0.08,
        metalness: 0.05,
        transmission: 0.78,
        transparent: true,
        opacity: obj.opacity ?? 0.52,
        ior: 1.5,
        thickness: 0.6,
        clearcoat: 1.0,
        emissive: obj.emissive || '#000000',
        emissiveIntensity: obj.emissive_intensity || 0,
      });
    } else {
      mat = new THREE.MeshStandardMaterial({
        color: col,
        roughness: obj.roughness ?? 0.28,
        metalness: obj.metalness ?? 0.75,
        bumpMap: (obj.metalness ?? 0.75) > 0.5 ? brushTex : null,
        bumpScale: 0.02,
        emissive: obj.emissive || '#000000',
        emissiveIntensity: obj.emissive_intensity ?? (obj.emissive ? 1.8 : 0),
        transparent: (obj.opacity ?? 1) < 1,
        opacity: obj.opacity ?? 1,
      });
    }

    if (kind === 'wave_ribbon') {
      const pts = [];
      const amp = obj.amp ?? 0.55;
      const freq = obj.freq ?? 3.2;
      const span = obj.span ?? 5.4;
      for (let i = 0; i <= 48; i++) {
        const u = i / 48;
        const x = (u - 0.5) * span;
        const y = Math.sin(u * Math.PI * freq) * amp;
        pts.push(new THREE.Vector3(x, y, 0));
      }
      const curve = new THREE.CatmullRomCurve3(pts);
      const geo = new THREE.TubeGeometry(curve, 72, obj.radius ?? 0.08, 16, false);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(pos[0], pos[1], pos[2]);
      mesh.rotation.set(rot[0], rot[1], rot[2]);
      mesh.scale.set(scl[0], scl[1], scl[2]);
      scene.add(mesh);
      continue;
    }

    if (kind === 'particles') {
      const count = Math.min(80, obj.count || 32);
      const spread = obj.spread || [3.5, 3.5, 2.5];
      const geo = new THREE.SphereGeometry(obj.radius ?? 0.07, 14, 14);
      for (let i = 0; i < count; i++) {
        const m = new THREE.Mesh(geo, mat);
        const rx = ((Math.sin(i * 12.9898) * 43758.5453) % 1 + 1) % 1 - 0.5;
        const ry = ((Math.sin(i * 78.233) * 43758.5453) % 1 + 1) % 1 - 0.5;
        const rz = ((Math.sin(i * 45.164) * 43758.5453) % 1 + 1) % 1 - 0.5;
        m.position.set(pos[0] + rx * spread[0], pos[1] + ry * spread[1], pos[2] + rz * spread[2]);
        scene.add(m);
      }
      continue;
    }

    if (kind === 'perforated_plate') {
      const group = new THREE.Group();
      const plate = new THREE.Mesh(new THREE.BoxGeometry(2.8, 3.4, 0.14), mat);
      plate.castShadow = true; plate.receiveShadow = true;
      group.add(plate);
      const holeMat = new THREE.MeshStandardMaterial({ color: '#02040a', roughness: 0.9, metalness: 0.1 });
      const holeGeo = new THREE.CylinderGeometry(0.065, 0.065, 0.16, 12);
      holeGeo.rotateX(Math.PI / 2);
      for (let r = -5; r <= 5; r++) {
        for (let c = -4; c <= 4; c++) {
          const h = new THREE.Mesh(holeGeo, holeMat);
          h.position.set(c * 0.28 + (r % 2 ? 0.14 : 0), r * 0.26, 0);
          group.add(h);
        }
      }
      group.position.set(pos[0], pos[1], pos[2]);
      group.rotation.set(rot[0], rot[1], rot[2]);
      group.scale.set(scl[0], scl[1], scl[2]);
      scene.add(group);
      continue;
    }

    let geo;
    if (kind === 'box') geo = new THREE.BoxGeometry(1.5, 1.5, 1.5);
    else if (kind === 'cylinder') geo = new THREE.CylinderGeometry(0.7, 0.7, 2.0, 40);
    else if (kind === 'torus') geo = new THREE.TorusGeometry(0.9, 0.24, 24, 64);
    else if (kind === 'cone') geo = new THREE.ConeGeometry(0.85, 1.8, 40);
    else if (kind === 'capsule') geo = new THREE.CapsuleGeometry(0.5, 1.2, 16, 32);
    else if (kind === 'ring') geo = new THREE.TorusGeometry(1.1, 0.06, 16, 64);
    else geo = new THREE.SphereGeometry(0.95, 48, 48);

    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(pos[0], pos[1], pos[2]);
    mesh.rotation.set(rot[0], rot[1], rot[2]);
    mesh.scale.set(scl[0], scl[1], scl[2]);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    scene.add(mesh);

    if (obj.emissive) {
      const sp = makeGlowSprite(obj.emissive, 4.5);
      sp.position.set(pos[0], pos[1], pos[2]);
      scene.add(sp);
    }
  }

  renderer.render(scene, camera);
  return true;
};
window.__READY = true;
</script>
</head>
<body></body>
</html>`;

const server = http.createServer((req, res) => {
  res.writeHead(200, { 'Content-Type': 'text/html', 'Cache-Control': 'no-store' });
  res.end(HTML);
});

await new Promise((res) => server.listen(0, '127.0.0.1', res));
const port = server.address().port;

const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'hf3d-'));
const chrome = spawn(
  CHROME,
  [
    '--headless=new',
    '--remote-debugging-port=0',
    `--user-data-dir=${prof}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-scrollbars',
    '--window-size=1080,1920',
    '--ignore-gpu-blocklist',
    '--enable-unsafe-swiftshader',
    '--use-angle=swiftshader',
    ...(process.getuid?.() === 0 ? ['--no-sandbox'] : []),
    'about:blank',
  ],
  { stdio: 'ignore' }
);

let dbg;
for (let i = 0; i < 200 && !dbg; i++) {
  try {
    const p = parseInt(fs.readFileSync(path.join(prof, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(), 10);
    if (p > 0 && p < 65536) dbg = p;
  } catch {}
  if (!dbg) await sleep(100);
}
if (!dbg) throw new Error('Chrome CDP failed to launch');

const target = await (await fetch(`http://127.0.0.1:${dbg}/json/new?${encodeURIComponent(`http://127.0.0.1:${port}/`)}`, { method: 'PUT' })).json();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

let msgId = 0;
const pending = new Map();
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) {
    pending.get(m.id)(m);
    pending.delete(m.id);
  }
};
const cdp = (method, params = {}) =>
  new Promise((res) => {
    const id = ++msgId;
    pending.set(id, res);
    ws.send(JSON.stringify({ id, method, params }));
  });

await cdp('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
for (let i = 0; i < 150; i++) {
  const r = await cdp('Runtime.evaluate', { expression: 'Boolean(window.__READY)', returnByValue: true });
  if (r.result?.result?.value) break;
  await sleep(100);
}

for (const [name, sceneCfg] of Object.entries(spec)) {
  await cdp('Runtime.evaluate', {
    expression: `window.renderMacroScene(${JSON.stringify(sceneCfg)})`,
    returnByValue: true,
  });
  await sleep(60);
  const shot = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
  const outPath = path.join(outDir, `${name}.jpg`);
  fs.writeFileSync(outPath, Buffer.from(shot.result.data, 'base64'));
  console.log(`Rendered 3D macro still: ${outPath}`);
}

ws.close();
chrome.kill();
server.close();
await sleep(250);
try {
  fs.rmSync(prof, { recursive: true, force: true });
} catch {}
process.exit(0);
