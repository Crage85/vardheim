// Viewer for the head versions listed in heads.js. Only one head is on screen; the last few stay in memory.
import * as THREE from 'three';
import {OrbitControls} from './vendor/OrbitControls.js';
import {RoomEnvironment} from './vendor/RoomEnvironment.js';
const $ = id => document.getElementById(id), heads = window.HEADS;
// Make GLTFLoader load textures as <img>, because a page here may not fetch() blob: URLs.
try { self.createImageBitmap = undefined; } catch {}
const { GLTFLoader } = await import('./vendor/loaders/GLTFLoader.js');

const view = $('view'), r = new THREE.WebGLRenderer({ antialias: true, alpha: true });
r.shadowMap.enabled = true; view.prepend(r.domElement);
r.domElement.setAttribute('aria-label', '3D model, drag to spin');
const scene = new THREE.Scene(), C = new THREE.Vector3(0, 5, 0);
scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), .04).texture;
const key = new THREE.DirectionalLight(0xffffff, 1.5), hemi = new THREE.HemisphereLight(0xdfe9f5, 0x8a7f74, .6);
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0006; key.shadow.normalBias = .03;
Object.assign(key.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 1, far: 40 });
key.target.position.copy(C); scene.add(key, key.target, hemi);
const cam = new THREE.PerspectiveCamera(28, 1, .5, 100), ctl = new OrbitControls(cam, r.domElement);
ctl.target.copy(C); ctl.enablePan = false; ctl.minDistance = 6; ctl.maxDistance = 45; ctl.enableDamping = true; r.domElement.style.touchAction = 'pan-y';

let px = 2, night = false, cur = null, want = '', spin = false, dist = 24, moved = false;
const cache = new Map();
function light() {
  $('stage').classList.toggle('night', night);
  scene.environmentIntensity = night ? .08 : .35; key.intensity = night ? .35 : 1.5; hemi.intensity = night ? .12 : .6;
}
function look(az, el = 0, zoom = 1, y = 5, z = 0) {
  ctl.target.set(0, y, z);
  const a = az * Math.PI / 180, e = el * Math.PI / 180;
  cam.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(dist * zoom).add(ctl.target); ctl.update();
}
function resize() {
  const w = view.clientWidth, h = view.clientHeight; if (!w || !h) return;
  r.setPixelRatio(Math.min(devicePixelRatio, px)); r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
  const old = dist; dist = 24 * Math.max(1, .74 / cam.aspect); cam.position.sub(ctl.target).multiplyScalar(dist / old).add(ctl.target);
}
// Models are stored as base64 in JSON, because the host does not serve .glb files to a page.
async function bytes(url) {
  const q = await fetch(url); if (!q.ok) throw Error(`${url}: ${q.status}`);
  return Uint8Array.from(atob((await q.json()).b64), c => c.charCodeAt(0)).buffer;
}
async function load(h) {
  if (cache.has(h.id)) { const v = cache.get(h.id); cache.delete(h.id); cache.set(h.id, v); return v; }
  let v;
  if (h.kind === 'js') {
    const base = new URL(`heads/${h.id}/`, location.href).href, o = await (await import(base + 'scene.js')).build(THREE, { base, renderer: r, scene });
    v = o.object ? o : { object: o };
  } else v = { object: (await new GLTFLoader().parseAsync(await bytes(`heads/${h.id}/model.json`), '')).scene };
  v.object.traverse(m => { if (m.isMesh) m.castShadow = m.receiveShadow = true; });
  cache.set(h.id, v);
  if (cache.size > 3) {
    const [id, o] = cache.entries().next().value; cache.delete(id);
    o.object.traverse(m => { m.geometry?.dispose(); for (const t of [m.material].flat()) if (t) { for (const x of Object.values(t)) if (x?.isTexture) x.dispose(); t.dispose(); } });
  }
  return v;
}
async function pick(id, scroll) {
  const h = heads.find(x => x.id === id) || heads[0]; want = h.id;
  for (const b of $('strip').children) b.setAttribute('aria-pressed', b.dataset.id === h.id);
  $('cap').textContent = h.rank ? `${h.n}. ${h.short}` : h.short; $('name').textContent = h.rank ? `${h.n}. ${h.name}` : h.name; $('good').textContent = h.good; $('bad').textContent = h.bad; $('facts').textContent = h.facts;
  $('b-old').textContent = h.id === 'b1' ? 'Show old beard' : 'Show new beard';
  $('msg').textContent = 'Loading this head'; if (scroll) $('stage').scrollIntoView({ block: 'center' });
  try {
    const v = await load(h); if (want !== h.id) return;
    if (cur) scene.remove(cur.object); cur = v; px = h.px || 2; resize(); scene.add(v.object); $('msg').textContent = '';
  } catch (e) { console.error(e); if (want === h.id) $('msg').textContent = 'This head did not load. Try reloading the page.'; }
}
const A = { Front: [0, 0, 'front'], Side: [90, 0, 'side'], Back: [180, 0, 'back'], 'Three-quarter': [35, 8, 'front'], 'From above': [25, 50, 'front'], 'Beard close-up': [35, 8, 'front', .46, 2.5, 1] };
function angle(name) {
  const [a, e, ref, ...near] = A[name]; spin = false; $('b-spin').setAttribute('aria-pressed', false); look(a, e, ...near);
  $('ref').src = `ref/${ref}.webp`; $('refcap').textContent = `Your picture, ${ref}`;
}
const add = (box, label, fn, id) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; if (id) b.id = id; b.onclick = () => fn(b); box.append(b); return b; };
add($('angles'), 'Show old beard', () => pick(want === 'b1' ? 'a01' : 'b1'), 'b-old');
for (const n in A) add($('angles'), n, () => angle(n));
add($('angles'), 'Spin', b => { spin = !spin; b.setAttribute('aria-pressed', spin); }, 'b-spin').setAttribute('aria-pressed', false);
add($('angles'), 'Night light', b => { night = !night; b.setAttribute('aria-pressed', night); light(); }, 'b-night').setAttribute('aria-pressed', false);
for (const h of heads) {
  const b = add($('strip'), '', () => pick(h.id)); b.dataset.id = h.id;
  const i = new Image(); i.src = `heads/${h.id}/thumb.webp`; i.alt = ''; b.append(i, h.rank ? `${h.n}. ${h.short}` : h.short);
}
for (const h of heads.filter(h => h.rank).sort((a, b) => a.rank - b.rank)) {
  const li = document.createElement('li'), d = document.createElement('div'), t = document.createElement('h3'), p = document.createElement('p');
  t.textContent = `${h.n}. ${h.name}`; p.textContent = h.why; d.append(t, p); li.append(d); if (h.rank === 1) li.className = 'top';
  add(li, 'View it', () => pick(h.id, true)).setAttribute('aria-label', `View ${h.name}`); $('rank').append(li);
}
const right = new THREE.Vector3(), dir = new THREE.Vector3();
new ResizeObserver(resize).observe(view); resize(); light(); look(35, 8);
r.setAnimationLoop(() => {
  ctl.autoRotate = spin; ctl.autoRotateSpeed = 3; ctl.update();
  dir.copy(cam.position).sub(C).normalize(); right.set(dir.z, 0, -dir.x).normalize();
  key.position.copy(C).addScaledVector(dir, 9).addScaledVector(right, -4); key.position.y += 11; // light stays at the upper left, as in the pictures
  if (cur) { cam.updateMatrixWorld(); cur.update?.(cam); } r.render(scene, cam);
});
pick(heads[0].id);
