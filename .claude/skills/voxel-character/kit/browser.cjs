// Opens a headless browser: this machine's Chrome or Edge, or the one named in VOXEL_BROWSER.
const { chromium } = require('playwright-core'), fs = require('fs'), http = require('http'), path = require('path');
const args = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
exports.open = async () => {
  const tries = [process.env.VOXEL_BROWSER && { executablePath: process.env.VOXEL_BROWSER }, fs.existsSync('/opt/pw-browsers/chromium') && { executablePath: '/opt/pw-browsers/chromium' }, { channel: 'chrome' }, { channel: 'msedge' }, {}].filter(Boolean); let last;
  for (const t of tries) try { return await chromium.launch({ args, ...t }); } catch (e) { last = e; }
  throw Error('No Chrome or Edge found. Install one, or run "npx playwright-core install chromium" in the kit folder.\n' + last.message.split('\n')[0]);
};
const TYPE = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
// roots: {'/kit': folder, '/file': folder}. Serves files to the headless page only, on this machine only.
exports.serve = roots => new Promise(ok => { const s = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), k = Object.keys(roots).find(k => u.startsWith(k + '/')); const f = k && path.join(roots[k], path.normalize(u.slice(k.length)).replace(/^(\.\.[/\\])+/, '')); if (!f) { r.writeHead(404); return r.end(); } fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); }).listen(0, '127.0.0.1', () => ok({ url: `http://127.0.0.1:${s.address().port}`, close: () => s.close() })); });
