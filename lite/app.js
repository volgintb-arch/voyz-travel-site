{
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const D = JSON.parse($('#data').textContent), T = D.tours;
let cur = (T.find(t => t.slug === new URLSearchParams(location.search).get('tour')) || T[0]).slug;
const list = () => $(`.days[data-t="${cur}"]`);

/* Программы туров разной высоты и стоят выше переключателя цены: возвращаем нажатую кнопку на то же место экрана.
   Встроенное удержание прокрутки на это время выключаем: в Safari его нет, а в остальных браузерах сдвиг сложился бы дважды. */
function pick(slug, btn) {
  const root = document.documentElement, toProgram = btn?.classList.contains('pc'), y = btn?.getBoundingClientRect().top;
  root.style.overflowAnchor = 'none';
  cur = slug;
  $$('[data-t]').forEach(e => { e.hidden = e.dataset.t !== slug; });
  $$('[data-pick]').forEach(b => b.setAttribute('aria-pressed', b.dataset.pick === slug));
  draw();
  if (toProgram) $('#program').scrollIntoView();
  else if (btn) scrollBy({ top: btn.getBoundingClientRect().top - y, behavior: 'instant' });
  requestAnimationFrame(() => requestAnimationFrame(() => { root.style.overflowAnchor = ''; }));
}
/* Пунктир дороги змейкой между днями и две машинки, которые едут по нему вслед за прокруткой. */
const STEP = 8, GAP = 62, still = matchMedia('(prefers-reduced-motion:reduce)');
let pts = [], knots = [], cars = [], pos = 0, last = 0, raf = 0, size = '';
function draw() {
  const box = list(), svg = $('svg', box), W = box.clientWidth, H = box.clientHeight, e = W < 800 ? 14 : 34, path = $('path', svg);
  size = W + 'x' + H;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const days = $$('.day', box), at = [];
  let d = `M${W / 2} 0`, side = 0;
  const mark = () => { path.setAttribute('d', d); at.push(path.getTotalLength()); };
  days.forEach(x => {
    const t = x.offsetTop + 18, b = x.offsetTop + x.offsetHeight - 18, X = side ? W - e : e, r = Math.min(130, W / 5);
    d += ` L${side ? X - r : X + r} ${t} Q${X} ${t} ${X} ${t + r}`; mark();
    d += ` L${X} ${b - r}`; mark();
    d += ` Q${X} ${b + 18} ${side ? X - r : X + r} ${b + 18}`;
    side ^= 1;
  });
  path.setAttribute('d', d + ` L${W / 2} ${H}`);
  const len = path.getTotalLength();
  pts = [];
  for (let i = 0; i <= len + STEP; i += STEP) pts.push(path.getPointAtLength(Math.min(i, len)));
  /* поворот между днями занимает заметный кусок прокрутки, иначе машинки перескакивают с края на край */
  knots = [[0, 0]];
  days.forEach((x, i) => {
    const t = x.offsetTop, h = x.offsetHeight, c = Math.min(270, h * .33);
    knots.push([t + (i ? c : 90), at[i * 2]], [t + h - c, at[i * 2 + 1]]);
  });
  knots.push([H, len]);
  cars = $$('.car', box); pos = goal(); place(); marks();
}
function goal() {
  const y = innerHeight * .5 - list().getBoundingClientRect().top;
  if (y <= 0) return 0;
  for (let i = 1; i < knots.length; i++) {
    const [y0, s0] = knots[i - 1], [y1, s1] = knots[i];
    if (y <= y1) return s0 + (s1 - s0) * (y - y0) / (y1 - y0);
  }
  return knots.at(-1)[1];
}
function point(s) {
  const k = Math.max(0, Math.min(s / STEP, pts.length - 1.001)), i = Math.floor(k), a = pts[i], b = pts[i + 1], t = k - i;
  return [a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t];
}
function place() {
  cars.forEach((c, i) => {
    const s = 36 + pos + GAP * (1 - i), [x, y] = point(s), [x0, y0] = point(s - 34), [x1, y1] = point(s + 34);
    c.style.transform = `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,0) rotate(${Math.atan2(y1 - y0, x1 - x0).toFixed(4)}rad)`;
  });
}
function frame(now) {
  const g = goal(), dt = last ? Math.min(50, now - last) : 16;
  last = now;
  pos = still.matches ? g : pos + (g - pos) * (1 - Math.exp(-dt / 300));
  if (Math.abs(g - pos) < .3) { pos = g; raf = 0; last = 0; } else raf = requestAnimationFrame(frame);
  place();
}
function marks() {
  let on = 0;
  $$('.day', list()).forEach((x, i) => { if (x.getBoundingClientRect().top < innerHeight * .5) on = i; });
  $$(`.tabs[data-t="${cur}"] a`).forEach((x, i) => { x.classList.toggle('on', i === on); });
}
addEventListener('scroll', () => { marks(); if (!raf) raf = requestAnimationFrame(frame); }, { passive: true });
new ResizeObserver(() => { const b = list(); if (b.clientWidth + 'x' + b.clientHeight !== size) draw(); }).observe(document.body);

/* маленькие фото дня выезжают, когда до них долистали */
const seen = new IntersectionObserver(es => es.forEach(e => {
  if (e.isIntersecting) { e.target.classList.remove('wait'); seen.unobserve(e.target); }
}), { threshold: .55 });
$$('.ph').forEach(x => { x.classList.add('wait'); seen.observe(x); });

/* лента видео: стрелки листают почти на всю видимую ширину и гаснут на краях */
$$('.ars').forEach(a => {
  const r = a.nextElementSibling, [back, next] = a.children;
  const edges = () => { back.disabled = r.scrollLeft < 30; next.disabled = r.scrollLeft > r.scrollWidth - r.clientWidth - 30; };
  r.addEventListener('scroll', edges, { passive: true }); addEventListener('resize', edges); edges();
});
/* отзывы: кнопка «Читать полностью» есть только там, где текст не поместился */
const cut = () => $$('.rev:not(.open)').forEach(r => { const t = $('.tx', r); $('.more', r).hidden = t.scrollHeight <= t.clientHeight + 4; });
addEventListener('resize', cut); document.fonts.ready.then(cut); cut();

const f = $('#form'), v = $('#vid');
function dates() {
  const t = T.find(t => t.name === f.querySelector('[name=tour]').value);
  $('[name=month]', f).replaceChildren(...[D.any, ...t.when].map(x => new Option(x, x)));
}
function openForm(date) {
  $('[name=tour]', f).value = T.find(t => t.slug === cur).name; dates();
  if (date) $('[name=month]', f).value = date;
  $('form', f).classList.remove('sent'); $('.ok', f).hidden = $('.bad', f).hidden = true;
  f.showModal();
}
document.addEventListener('click', e => {
  const b = e.target.closest('button,a'); if (!b) { if (e.target.tagName === 'DIALOG') e.target.close(); return; }
  if (b.dataset.pick) pick(b.dataset.pick, b);
  else if ('form' in b.dataset) { e.preventDefault(); openForm(b.dataset.date); }
  else if (b.dataset.go) {
    const reels = b.parentElement.nextElementSibling, w = reels.children[0].offsetWidth + 16, n = Math.max(1, Math.floor(reels.clientWidth / w) - 1);
    reels.scrollBy({ left: b.dataset.go * w * n, behavior: still.matches ? 'auto' : 'smooth' });
  }
  else if ('more' in b.dataset) { const r = b.closest('.rev'), on = r.classList.toggle('open'); b.textContent = on ? D.less : D.more; if (!on) r.scrollIntoView({ block: 'nearest', behavior: still.matches ? 'auto' : 'smooth' }); }
  else if (b.dataset.video) { const m = $('video', v); m.src = b.dataset.video; v.classList.toggle('wide', 'wide' in b.dataset); v.showModal(); m.play().catch(() => {}); }
  else if (b.classList.contains('x')) b.closest('dialog').close();
});
v.addEventListener('close', () => { if (v.open) return; const m = $('video', v); m.pause(); m.removeAttribute('src'); m.load(); });
$('[name=tour]', f).addEventListener('change', dates);
$('form', f).addEventListener('submit', async e => {
  e.preventDefault();
  const form = e.target, b = $('[type=submit]', form), ok = $('.ok', f), bad = $('.bad', f);
  b.disabled = true; ok.hidden = bad.hidden = true;
  try {
    /* text/plain, чтобы заявка уходила и с копии сайта на другом адресе без предварительного запроса */
    const r = await fetch('https://tours.voyz.travel/api/request', { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify({ ...Object.fromEntries(new FormData(form)), page: location.href }) });
    if (!r.ok || !(await r.json()).ok) throw 0;
    ok.hidden = false; form.classList.add('sent');
  } catch { bad.hidden = false; }
  b.disabled = false;
});
pick(cur);
document.fonts.ready.then(draw);
}
