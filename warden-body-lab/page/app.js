// Full character viewer. base.json holds the skeleton, head and moves; parts/<part>-<version>.json holds one body part built one way.
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';
const $ = id => document.getElementById(id), { PARTS, VERSIONS } = window;
// Make GLTFLoader load textures as <img>, because a page here may not fetch() blob: URLs.
try { self.createImageBitmap = undefined; } catch {}
const { GLTFLoader } = await import('./vendor/loaders/GLTFLoader.js');

const view = $('view'), r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
r.shadowMap.enabled = true; view.prepend(r.domElement);
r.domElement.setAttribute('aria-label', '3D character, drag to spin');
const scene = new THREE.Scene(), C = new THREE.Vector3(0, 15.6, 0);
scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
const key = new THREE.DirectionalLight(0xffffff, 1.5), hemi = new THREE.HemisphereLight(0xdfe9f5, 0x8a7f74, .6);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0006; key.shadow.normalBias = .08;
Object.assign(key.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22, near: 1, far: 110 });
key.target.position.copy(C); scene.add(key, key.target, hemi);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(160, 160), new THREE.ShadowMaterial({ opacity: .3 }));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
const cam = new THREE.PerspectiveCamera(28, 1, 1, 400), ctl = new OrbitControls(cam, r.domElement);
ctl.target.copy(C); ctl.enablePan = false; ctl.minDistance = 16; ctl.maxDistance = 170; ctl.enableDamping = true; r.domElement.style.touchAction = 'pan-y';

let night = false, spin = false, slow = false, dist = 78;
function light() {
  $('stage').classList.toggle('night', night);
  scene.environmentIntensity = night ? .08 : .35; key.intensity = night ? .35 : 1.5; hemi.intensity = night ? .12 : .6;
}
function look(az, el = 5, zoom = 1, y = 15.6, z = 0) {
  ctl.target.set(0, y, z); const a = az * Math.PI / 180, e = el * Math.PI / 180;
  cam.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(dist * zoom).add(ctl.target); ctl.update();
}
function resize() {
  const w = view.clientWidth, h = view.clientHeight; if (!w || !h) return;
  r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
  const old = dist; dist = 78 * Math.max(1, .78 / cam.aspect); cam.position.sub(ctl.target).multiplyScalar(dist / old).add(ctl.target);
}
// Models are stored as base64 in JSON, because the host does not serve .glb files to a page.
const loader = new GLTFLoader(), files = new Map();
function model(url) {
  if (!files.has(url)) files.set(url, (async () => {
    const q = await fetch(url); if (!q.ok) throw Error(`${url}: ${q.status}`);
    const g = await loader.parseAsync(Uint8Array.from(atob((await q.json()).b64), c => c.charCodeAt(0)).buffer, '');
    g.scene.traverse(m => { if (m.isMesh) m.castShadow = m.receiveShadow = true; }); return g;
  })().catch(e => { files.delete(url); throw e; }));
  return files.get(url);
}

// ---- parts
const PICKS = Object.fromEntries(PARTS.map(p => [p.id, p.pick])), now = {}, worn = {}, wish = {}; let hero, mixer, clips = {};
async function wear(id, v) {
  wish[id] = v; paint();
  const g = await model(`parts/${id}-${v}.json`); if (wish[id] !== v || now[id] === v) return;
  // Remember each piece and its bone on first use, since wearing a part moves its pieces out of the loaded file.
  const add = g.pieces ??= (l => { g.scene.traverse(m => { if (m.name.startsWith('mesh_')) l.push([m, m.parent.name]); }); return l; })([]);
  for (const m of worn[id] || []) m.removeFromParent();
  for (const [m, bone] of add) hero.getObjectByName(bone).add(m); // same local position on every version's skeleton
  worn[id] = add.map(a => a[0]); now[id] = v;
}
async function wearAll(set) {
  $('msg').textContent = 'Loading parts'; let n = 0, bad = 0;
  await Promise.all(PARTS.map(p => wear(p.id, set[p.id]).catch(e => { console.error(e); bad++; }).then(() => { $('msg').textContent = `Loading parts, ${++n} of ${PARTS.length}`; })));
  $('msg').textContent = bad ? `${bad} parts did not load. Try reloading the page.` : '';
}
function paint() {
  for (const b of document.querySelectorAll('.pick button')) b.setAttribute('aria-pressed', wish[b.dataset.part] === b.dataset.v);
  for (const b of $('sets').querySelectorAll('[data-set]')) { const s = SETS[b.dataset.set]; b.setAttribute('aria-pressed', PARTS.every(p => wish[p.id] === s[p.id])); }
  try { localStorage.setItem('warden-parts', JSON.stringify(wish)); } catch {}
}
const all = v => Object.fromEntries(PARTS.map(p => [p.id, v])), SETS = { 'My picks': PICKS, 'All picture paint': all('A'), 'All raised relief': all('B'), 'All fresh paint': all('C') };

// ---- moves
const MOVES = { Stand: 'idle', Walk: 'walk', Run: 'run', Jump: 'jump', Swing: 'attack', 'Take a hit': 'hit', Fall: 'death' };
let base = 'idle', act = null, swing = 0, hop = -1;
function play(name) {
  if (!mixer) return; const loop = ['idle', 'walk', 'run'].includes(name); let c = name;
  if (loop) base = name; if (name === 'attack' && swing++ % 2) c = 'attack2';
  const a = clips[c]; if (loop && act === a) return;
  a.reset().setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce); a.clampWhenFinished = true; a.play();
  if (act && act !== a) act.crossFadeTo(a, loop ? .22 : .07, false); act = a; hop = name === 'jump' ? 0 : -1; mark(name);
}
function mark(name) { for (const b of $('moves').querySelectorAll('[data-m]')) b.setAttribute('aria-pressed', b.dataset.m === name); }

const add = (box, label, fn, data = {}) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; Object.assign(b.dataset, data); b.onclick = () => fn(b); box.append(b); return b; };
for (const n in MOVES) add($('moves'), n, () => { if (n === 'Fall') look(62, 12, 1.1, 8, 9); else if (act === clips.death) look(28); play(MOVES[n]); }, { m: MOVES[n] }).setAttribute('aria-pressed', n === 'Stand');
add($('moves'), 'Slow motion', b => { slow = !slow; b.setAttribute('aria-pressed', slow); }).setAttribute('aria-pressed', false);
const A = { Front: ['front', 0], Side: ['side', -90], Back: ['back', 180], 'Three-quarter': ['hero', 28], 'Chest close-up': ['hero', 20, 8, .42, 21], 'Legs close-up': ['front', 25, 4, .45, 6] };
let spinB;
function angle(n) { const [ref, ...v] = A[n]; spin = false; spinB.setAttribute('aria-pressed', false); look(...v); $('ref').src = `ref/${ref}.webp`; $('refcap').textContent = ref === 'hero' ? 'Your picture, in the snow' : `Your picture, ${ref}`; }
for (const n in A) add($('angles'), n, () => angle(n));
spinB = add($('angles'), 'Spin', b => { spin = !spin; b.setAttribute('aria-pressed', spin); }); spinB.setAttribute('aria-pressed', false);
add($('angles'), 'Night light', b => { night = !night; b.setAttribute('aria-pressed', night); light(); }).setAttribute('aria-pressed', false);
for (const s in SETS) add($('sets'), s, () => wearAll(SETS[s]), { set: s });
add($('sets'), 'Copy my choices', async b => {
  const t = 'My part choices:\n' + PARTS.map(p => `${p.name}: ${VERSIONS[wish[p.id]].name}`).join('\n');
  try { await navigator.clipboard.writeText(t); b.textContent = 'Copied'; } catch { b.textContent = 'Copying was blocked'; } setTimeout(() => b.textContent = 'Copy my choices', 1800);
});
for (const p of PARTS) {
  const li = document.createElement('li'), h = document.createElement('h3'), w = document.createElement('p'), g = document.createElement('div'); h.textContent = p.name; w.textContent = p.why; g.className = 'pick'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', p.name);
  for (const v in VERSIONS) {
    const b = add(g, '', () => wear(p.id, v).then(() => $('msg').textContent = '', e => { console.error(e); $('msg').textContent = 'That part did not load. Tap it again.'; }), { part: p.id, v });
    const i = new Image(); i.src = `thumbs/${p.id}-${v}.webp`; i.alt = ''; i.loading = 'lazy'; const s = document.createElement('span'); s.textContent = v === p.pick ? 'My pick' : ''; b.append(i, VERSIONS[v].name, s);
  }
  li.append(h, w, g); $('parts').append(li);
}

const right = new THREE.Vector3(), dir = new THREE.Vector3(); let last = performance.now();
new ResizeObserver(resize).observe(view); resize(); light(); look(10);
r.setAnimationLoop(t => {
  const dt = Math.min(.05, Math.max(0, (t - last) / 1000)) * (slow ? .2 : 1); last = t;
  if (mixer) { mixer.update(dt); if (hop >= 0) hop += dt; const u = (hop - .14) / .3; hero.position.y = u > 0 && u < 1 ? 11 * u * (1 - u) : 0; }
  ctl.autoRotate = spin; ctl.autoRotateSpeed = 3; ctl.update();
  dir.copy(cam.position).sub(ctl.target).normalize(); right.set(dir.z, 0, -dir.x).normalize();
  key.position.copy(C).addScaledVector(dir, 27).addScaledVector(right, -12); key.position.y += 30; // light stays at the upper left, as in the pictures
  r.render(scene, cam);
});
window.viewer = { get now() { return now; }, get pieces() { let n = 0; hero.traverse(m => n += m.name.startsWith('mesh_')); return n; }, get clip() { return act?.getClip().name; }, freeze(n, t) { play(n); mixer.update(1); act.time = t * act.getClip().duration; mixer.update(0); slow = true; } };
try {
  $('msg').textContent = 'Loading the head and moves';
  const g = await model('base.json'); hero = g.scene; scene.add(hero);
  mixer = new THREE.AnimationMixer(hero); for (const c of g.animations) clips[c.name] = mixer.clipAction(c);
  mixer.addEventListener('finished', e => { if (e.action === act && act !== clips.death) play(base); });
  play('idle'); let saved = {}; try { saved = JSON.parse(localStorage.getItem('warden-parts')) || {}; } catch {}
  await wearAll(Object.fromEntries(PARTS.map(p => [p.id, VERSIONS[saved[p.id]] ? saved[p.id] : p.pick])));
} catch (e) { console.error(e); $('msg').textContent = 'The character did not load. Try reloading the page.'; }
