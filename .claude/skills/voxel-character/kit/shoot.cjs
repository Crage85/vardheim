// node shoot.cjs jobs.json   {glb, plain, eval:[js...], shots:[{file,...}]}  ->  pictures, and one line of JSON with the answers
const fs = require('fs'), path = require('path'), { open, serve } = require('./browser.cjs');
(async () => {
  const J = JSON.parse(fs.readFileSync(process.argv[2])), glb = path.resolve(J.glb), sv = await serve({ '/kit': __dirname, '/file': path.dirname(glb) }), b = await open();
  try {
    const p = await b.newPage({ viewport: { width: 900, height: 900 } }); p.on('console', m => m.type() === 'error' && console.error('page:', m.text())); p.on('pageerror', e => console.error('page:', e.message));
    await p.goto(sv.url + '/kit/stage.html'); await p.waitForFunction('window.ready', null, { timeout: 30000 });
    const info = await p.evaluate(([u, k]) => load(u, k), ['/file/' + path.basename(glb), !!J.plain]), answers = []; for (const e of J.eval || []) answers.push(await p.evaluate(e));
    for (const o of J.shots || []) fs.writeFileSync(o.file, Buffer.from((await p.evaluate(o => shot(o), o)).split(',')[1], 'base64'));
    console.log(JSON.stringify({ info, answers }));
  } finally { await b.close(); sv.close(); }
})().catch(e => { console.error(String(e.message || e)); process.exit(1); });
