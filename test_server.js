// Проверка server/server.js на поддельном Telegram: node test_server.js
'use strict';
const http = require('http'), net = require('net'), { spawn } = require('child_process'), assert = require('assert');
const sent = []; let tgOk = true;
const tg = http.createServer((q, s) => { let b = ''; q.on('data', (c) => b += c).on('end', () => {
  sent.push([q.url, JSON.parse(b)]);
  const result = q.url.endsWith('getUpdates') ? [{ message: { chat: { id: -5, title: 'Группа' } } }] : {};
  s.writeHead(tgOk ? 200 : 400).end(JSON.stringify(tgOk ? { ok: true, result } : { ok: false, description: 'chat not found' }));
}); });
const good = { name: 'Анна', contact: '@anna', tour: 'Grand Expedition', month: 'Май', people: '2', comment: 'один\nдва', consent: 'on' };
(async () => {
  await new Promise((r) => tg.listen(0, r));
  const port = 20000 + Math.floor(Math.random() * 20000), base = 'http://127.0.0.1:' + port;
  const env = { ...process.env, BOT_TOKEN: 'secret-token', CHAT_ID: '-5', PORT: port, SITE_DIR: __dirname + '/new', TELEGRAM_API: 'http://127.0.0.1:' + tg.address().port };
  const srv = spawn('node', ['server/server.js'], { cwd: __dirname, env }); let log = '';
  srv.stdout.on('data', (c) => log += c); srv.stderr.on('data', (c) => log += c);
  try {
    while (!log.includes('порт')) await new Promise((r) => setTimeout(r, 50));
    const get = (p, h) => fetch(base + p, { headers: h, redirect: 'manual' });
    const post = (b, ip = '1.1.1.1') => fetch(base + '/api/request', { method: 'POST', headers: { 'X-Forwarded-For': 'spoof, ' + ip }, body: typeof b === 'string' ? b : JSON.stringify(b) });
    let r = await get('/'); assert.equal(r.status, 200); assert.match(await r.text(), /VOYZ/); const etag = r.headers.get('etag');
    assert.equal((await get('/', { 'If-None-Match': etag })).status, 304);
    assert.equal((await get('/en/privacy/')).status, 200);
    r = await get('/privacy'); assert.equal(r.status, 301); assert.equal(r.headers.get('location'), '/privacy/');
    for (const [from, to] of [['/tours/', '/#tours'], ['/en/tours/grand-expedition/', '/en/?tour=grand-expedition#program'], ['/tours/svoim-putyom', '/?tour=svoim-putyom#program'], ['/app/', '/#tours']]) { r = await get(from); assert.equal(r.status, 302); assert.equal(r.headers.get('location'), to); }
    assert.equal((await get('/no-such-page/')).status, 404);
    assert.equal((await get('/.git/config')).status, 404);
    assert.equal((await get('/%2e%2e/%2e%2e/etc/passwd')).status, 404); assert.equal((await get('/%E0%A4%A')).status, 404);
    const raw = await new Promise((ok) => { const s = net.connect(port, '127.0.0.1', () => s.write('GET /../../etc/passwd HTTP/1.0\r\n\r\n')); let d = ''; s.on('data', (c) => d += c).on('end', () => ok(d)); });
    assert.doesNotMatch(raw, /root:/);
    r = await get('/style.css', { Range: 'bytes=2-5' }); assert.equal(r.status, 206); assert.equal((await r.arrayBuffer()).byteLength, 4);
    assert.equal((await get('/style.css', { Range: 'bytes=999999999-' })).status, 416);
    assert.match((await get('/style.css?v=1')).headers.get('cache-control'), /immutable/);
    r = await fetch(base + '/api/request', { method: 'POST', headers: { Origin: 'https://volgintb-arch.github.io' }, body: 'bad' }); assert.equal(r.headers.get('access-control-allow-origin'), 'https://volgintb-arch.github.io');
    r = await post(good); assert.equal(r.headers.get('access-control-allow-origin'), null); assert.equal(r.status, 200); assert.deepEqual(await r.json(), { ok: true });
    const [url, msg] = sent.pop(); assert.equal(url, '/botsecret-token/sendMessage'); assert.equal(msg.chat_id, '-5');
    assert.match(msg.text, /Имя: Анна\nКонтакт: @anna\nВыезд: Май\nЧеловек: 2\nПожелания: один\nдва/);
    for (const bad of ['bad', 'null', '[]', { name: 'x' }, { ...good, consent: '' }, { ...good, comment: 'x'.repeat(20000) }]) assert.equal((await post(bad)).status, 400);
    tgOk = false; assert.equal((await post(good, '2.2.2.2')).status, 502); tgOk = true;
    assert.match(log, /chat not found/); assert.doesNotMatch(log, /secret-token|Анна/);
    let limited = 0; for (let i = 0; i < 8; i++) if ((await post(good, '3.3.3.3')).status === 429) limited++;
    assert.equal(limited, 3);
    assert.equal((await get('/api/request')).status, 405);
    const id = await new Promise((ok) => { let o = ''; const p = spawn('node', ['server/server.js', 'find-chat'], { cwd: __dirname, env }); p.stdout.on('data', (c) => o += c); p.on('close', () => ok(o.trim())); });
    assert.equal(id, '-5');
    console.log('PASS: сервер, заявки, ограничения');
  } finally { srv.kill(); tg.close(); }
})().catch((e) => { console.error(e); process.exitCode = 1; });
