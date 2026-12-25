// Сайт туров VOYZ: раздаёт готовые страницы и передаёт заявки из формы в Telegram-бот.
// Без зависимостей. Настройки: BOT_TOKEN, CHAT_ID, PORT, SITE_DIR.
'use strict';
const http = require('http'), https = require('https'), fs = require('fs'), path = require('path'), zlib = require('zlib');

const ROOT = path.resolve(process.env.SITE_DIR || path.join(__dirname, 'public'));
const PORT = Number(process.env.PORT || 3000);
const API = process.env.TELEGRAM_API || 'https://api.telegram.org';
// прежний адрес сайта: его форма тоже шлёт заявки сюда
const OLD_SITE = 'https://volgintb-arch.github.io';
const { BOT_TOKEN = '', CHAT_ID = '' } = process.env;
const MAX_BODY = 16 * 1024, PER_IP = 5, IP_WINDOW = 10 * 60e3, PER_HOUR = 60;

const TYPES = {
  html: 'text/html; charset=utf-8', css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8',
  json: 'application/json; charset=utf-8', webmanifest: 'application/manifest+json', xml: 'application/xml; charset=utf-8',
  txt: 'text/plain; charset=utf-8', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg',
  webp: 'image/webp', avif: 'image/avif', ico: 'image/x-icon', mp4: 'video/mp4', webm: 'video/webm',
  woff: 'font/woff', woff2: 'font/woff2', ttf: 'font/ttf', otf: 'font/otf'
};
const TEXT = new Set(['html', 'css', 'js', 'json', 'webmanifest', 'xml', 'txt', 'svg']);
const HEADERS = { 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'strict-origin-when-cross-origin' };

function send(res, code, body, headers) {
  res.writeHead(code, { ...HEADERS, 'Content-Type': 'text/plain; charset=utf-8', ...headers });
  res.end(body);
}
const json = (res, code, ok) => send(res, code, JSON.stringify({ ok }), { 'Content-Type': TYPES.json, 'Cache-Control': 'no-store' });

// ---- статика ----
function resolveFile(urlPath) {
  let p;
  try { p = decodeURIComponent(urlPath); } catch { return null; }
  if (p.includes('\0') || p.split('/').some((s) => s.startsWith('.'))) return null;
  const file = path.join(ROOT, p);
  if (file !== ROOT && !file.startsWith(ROOT + path.sep)) return null;
  const st = fs.statSync(file, { throwIfNoEntry: false });
  if (!st) return null;
  if (st.isDirectory()) {
    if (!p.endsWith('/')) return { redirect: true };
    const index = path.join(file, 'index.html'), ist = fs.statSync(index, { throwIfNoEntry: false });
    return ist ? { file: index, st: ist } : null;
  }
  return p.endsWith('/') ? null : { file, st };
}

function serve(req, res, url) {
  const hit = resolveFile(url.pathname);
  if (hit && hit.redirect) return send(res, 301, '', { Location: url.pathname.replace(/^\/+/, '/') + '/' + url.search });
  if (!hit) {
    // страницы прежнего сайта: отдельных страниц туров больше нет, открываем нужный тур на главной
    const old = /^\/(en\/)?(?:tours|app)(?:\/([a-z-]+))?(?:\/(?:index\.html)?)?$/.exec(url.pathname);
    if (old) return send(res, 302, '', { Location: '/' + (old[1] || '') + (old[2] ? '?tour=' + old[2] + '#program' : '#tours') });
    const page = path.join(ROOT, '404.html');
    const body = fs.existsSync(page) ? fs.readFileSync(page) : 'Not found';
    return send(res, 404, req.method === 'HEAD' ? '' : body, { 'Content-Type': TYPES.html });
  }
  const { file, st } = hit, ext = path.extname(file).slice(1).toLowerCase();
  const etag = `"${st.size.toString(16)}-${Math.floor(st.mtimeMs).toString(16)}"`;
  const headers = {
    ...HEADERS, 'Content-Type': TYPES[ext] || 'application/octet-stream', ETag: etag, 'Accept-Ranges': 'bytes', Vary: 'Accept-Encoding',
    'Cache-Control': url.searchParams.has('v') ? 'public, max-age=31536000, immutable' : ext === 'html' ? 'no-cache' : 'public, max-age=3600'
  };
  if (req.headers['if-none-match'] === etag) { res.writeHead(304, headers); return res.end(); }

  // iPhone проигрывает видео только при поддержке Range
  const range = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
  let start = 0, end = st.size - 1, code = 200;
  if (range && (range[1] || range[2])) {
    start = range[1] ? Number(range[1]) : Math.max(0, st.size - Number(range[2]));
    if (range[1] && range[2]) end = Math.min(end, Number(range[2]));
    if (start > end) { res.writeHead(416, { ...HEADERS, 'Content-Range': `bytes */${st.size}` }); return res.end(); }
    code = 206; headers['Content-Range'] = `bytes ${start}-${end}/${st.size}`;
  }
  const gzip = code === 200 && TEXT.has(ext) && /\bgzip\b/.test(req.headers['accept-encoding'] || '');
  if (gzip) headers['Content-Encoding'] = 'gzip'; else headers['Content-Length'] = Math.max(0, end - start + 1);
  res.writeHead(code, headers);
  if (req.method === 'HEAD' || !st.size) return res.end();
  const stream = fs.createReadStream(file, { start, end });
  stream.on('error', () => res.destroy());
  res.on('close', () => stream.destroy());
  if (gzip) stream.pipe(zlib.createGzip()).pipe(res); else stream.pipe(res);
}

// ---- заявки ----
const hits = new Map(); let hour = [];
function allowed(ip) {
  const now = Date.now();
  hour = hour.filter((t) => now - t < 3600e3);
  for (const [k, v] of hits) if (now - v[v.length - 1] > IP_WINDOW) hits.delete(k);
  const mine = (hits.get(ip) || []).filter((t) => now - t < IP_WINDOW);
  if (mine.length >= PER_IP || hour.length >= PER_HOUR) return false;
  mine.push(now); hits.set(ip, mine); hour.push(now);
  return true;
}
const clean = (v, max) => (typeof v === 'string' ? v : '').replace(/[\u0000-\u0009\u000b-\u001f]/g, ' ').trim().slice(0, max);
const line = (v, max) => clean(v, max).replace(/\s+/g, ' ');

function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0; const parts = [];
    req.on('data', (c) => { size += c.length; if (size <= MAX_BODY) parts.push(c); });
    req.on('end', () => (size > MAX_BODY ? reject(new Error('too large')) : resolve(Buffer.concat(parts).toString('utf8'))));
    req.on('error', reject);
  });
}

// Только IPv4 и 7 секунд на соединение: встроенный fetch даёт адресу 250 мс, и с этого сервера Telegram не успевает ответить.
function post(url, payload) {
  return new Promise((resolve, reject) => {
    const data = Buffer.from(JSON.stringify(payload));
    const req = (url.protocol === 'http:' ? http : https).request(url, {
      method: 'POST', family: 4, agent: false, headers: { 'Content-Type': 'application/json', 'Content-Length': data.length }
    });
    let connected = false;
    const fail = (message) => { req.destroy(); reject(Object.assign(new Error(message), { connected })); };
    let timer = setTimeout(() => fail('нет соединения с Telegram'), 7e3);
    req.on('socket', (s) => s.once(url.protocol === 'http:' ? 'connect' : 'secureConnect', () => {
      connected = true;
      clearTimeout(timer);
      timer = setTimeout(() => fail('Telegram не ответил'), 10e3);
    }));
    req.on('error', (e) => { clearTimeout(timer); fail(`нет связи с Telegram (${e.code || e.message})`); });
    req.on('response', (res) => {
      const parts = [];
      res.on('data', (c) => parts.push(c));
      res.on('error', (e) => { clearTimeout(timer); fail(e.message); });
      res.on('end', () => { clearTimeout(timer); resolve({ status: res.statusCode, text: Buffer.concat(parts).toString('utf8') }); });
    });
    req.end(data);
  });
}

async function telegram(method, payload) {
  const url = new URL(`${API}/bot${BOT_TOKEN}/${method}`);
  for (let attempt = 1; ; attempt++) {
    let r;
    try { r = await post(url, payload); } catch (e) {
      // повторяем, только если запрос точно не ушёл: иначе заявка могла бы прийти дважды
      if (e.connected || attempt === 3) throw e;
      continue;
    }
    let body;
    try { body = JSON.parse(r.text); } catch { throw new Error(`Telegram ${r.status}: ответ не разобран`); }
    if (!body.ok) throw new Error(`Telegram ${r.status}: ${body.description}`);
    return body.result;
  }
}

async function request(req, res) {
  if (req.headers.origin === OLD_SITE) res.setHeader('Access-Control-Allow-Origin', OLD_SITE);
  let d;
  try { d = JSON.parse(await readBody(req)); } catch { return json(res, 400, false); }
  const name = line(d && d.name, 100), contact = line(d && d.contact, 200);
  if (!name || !contact || !d.consent) return json(res, 400, false);
  // адрес посетителя дописывает прокси, поэтому берём последний
  const ip = String(req.headers['x-forwarded-for'] || req.socket.remoteAddress).split(',').pop().trim();
  if (!allowed(ip)) return json(res, 429, false);
  const text = [
    'Новая заявка с сайта туров',
    'Тур: ' + (line(d.tour, 150) || 'не выбран'),
    'Имя: ' + name,
    'Контакт: ' + contact,
    'Выезд: ' + (line(d.month, 150) || 'не указан'),
    'Человек: ' + (line(d.people, 50) || 'не указано'),
    d.comment && 'Пожелания: ' + clean(d.comment, 1500),
    d.page && 'Страница: ' + line(d.page, 300)
  ].filter(Boolean).join('\n');
  try {
    await telegram('sendMessage', { chat_id: CHAT_ID, text, link_preview_options: { is_disabled: true } });
    json(res, 200, true);
  } catch (e) {
    // в журнал попадает только причина, без данных посетителя
    console.error('Заявка не доставлена:', String(e.message).split(BOT_TOKEN || '\0').join('***'));
    json(res, 502, false);
  }
}

// `node server.js find-chat` печатает id чата, где боту последним написали /start
async function findChat() {
  const chats = (await telegram('getUpdates', {})).filter((u) => u.message).map((u) => u.message.chat);
  const chat = chats.pop();
  if (!chat) throw new Error('боту ещё никто не написал: откройте его в Telegram и нажмите «Старт»');
  console.error('Чат: ' + (chat.title || [chat.first_name, chat.last_name].filter(Boolean).join(' ')));
  console.log(chat.id);
}

if (process.argv[2] === 'find-chat') {
  findChat().catch((e) => { console.error('ОШИБКА: ' + String(e.message).split(BOT_TOKEN || '\0').join('***')); process.exit(1); });
} else {
  if (!BOT_TOKEN || !CHAT_ID) console.error('BOT_TOKEN или CHAT_ID не заданы: заявки не будут доставляться');
  const server = http.createServer((req, res) => {
    let url;
    try { url = new URL(req.url, 'http://site'); } catch { return send(res, 400, ''); }
    if (url.pathname === '/api/request') {
      if (req.method !== 'POST') return send(res, 405, '', { Allow: 'POST' });
      return request(req, res).catch(() => res.destroy());
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, '', { Allow: 'GET, HEAD' });
    serve(req, res, url);
  });
  server.requestTimeout = 20e3;
  server.listen(PORT, () => console.log('Сайт туров VOYZ: порт ' + PORT));
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}
