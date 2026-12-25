{
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const T = JSON.parse($('#data').textContent), NS = 'http://www.w3.org/2000/svg';
let cur = T[0].slug, len = 0, path, car, stops = [];
const list = () => $(`.days[data-t="${cur}"]`);

function pick(slug, scroll) {
  cur = slug;
  $$('[data-t]').forEach(e => { e.hidden = e.dataset.t !== slug; });
  $$('[data-pick]').forEach(b => b.setAttribute('aria-pressed', b.dataset.pick === slug));
  draw();
  if (scroll) $('#program').scrollIntoView();
}
/* пунктир дороги змейкой между днями и машинка, которая едет по нему вместе с прокруткой */
function draw() {
  const box = list(), svg = $('svg', box), W = box.clientWidth, days = $$('.day', box), H = box.clientHeight, e = W < 800 ? 14 : 34;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  let d = `M${W / 2} 0`, side = 0;
  days.forEach((x, i) => {
    const t = x.offsetTop + 18, b = x.offsetTop + x.offsetHeight - 18, X = side ? W - e : e, r = Math.min(60, W / 6);
    d += ` L${side ? X - r : X + r} ${t} Q${X} ${t} ${X} ${t + r} L${X} ${b - r} Q${X} ${b + 18} ${side ? X - r : X + r} ${b + 18}`;
    side ^= 1;
  });
  d += ` L${W / 2} ${H}`;
  path = $('path.r', svg); path.setAttribute('d', d); car = $('g', svg); len = path.getTotalLength();
  move();
}
function move() {
  if (!path) return;
  const box = list(), r = box.getBoundingClientRect(), y = innerHeight * .45 - r.top;
  let a = 0, b = len;
  for (let i = 0; i < 18; i++) { const m = (a + b) / 2; if (path.getPointAtLength(m).y < y) a = m; else b = m; }
  const p = path.getPointAtLength(a), q = path.getPointAtLength(Math.min(len, a + 4)), an = Math.atan2(q.y - p.y, q.x - p.x) * 180 / Math.PI;
  car.setAttribute('transform', `translate(${p.x} ${p.y}) rotate(${an})`);
  car.style.display = y < 0 || y > box.clientHeight ? 'none' : '';
  const days = $$('.day', box); let on = 0;
  days.forEach((x, i) => { if (x.getBoundingClientRect().top < innerHeight * .5) on = i; });
  $$(`.tabs[data-t="${cur}"] a`).forEach((x, i) => { x.classList.toggle('on', i === on); });
}
let tick;
addEventListener('scroll', () => { if (!tick) tick = requestAnimationFrame(() => { tick = 0; move(); }); }, { passive: true });
new ResizeObserver(draw).observe(document.body);

const f = $('#form'), v = $('#vid');
function dates() {
  const t = T.find(t => t.name === f.querySelector('[name=tour]').value);
  $('[name=month]', f).replaceChildren(...['Пока не знаю', ...t.when].map(x => new Option(x, x)));
}
function openForm(date) {
  $('[name=tour]', f).value = T.find(t => t.slug === cur).name; dates();
  if (date) $('[name=month]', f).value = date;
  f.showModal();
}
document.addEventListener('click', e => {
  const b = e.target.closest('button,a'); if (!b) { if (e.target.tagName === 'DIALOG') e.target.close(); return; }
  if (b.dataset.pick) pick(b.dataset.pick, b.classList.contains('pc'));
  else if ('form' in b.dataset) { e.preventDefault(); openForm(b.dataset.date); }
  else if (b.dataset.video) { const m = $('video', v); m.src = b.dataset.video; v.showModal(); m.play().catch(() => {}); }
  else if (b.classList.contains('x')) b.closest('dialog').close();
});
v.addEventListener('close', () => { const m = $('video', v); m.pause(); m.removeAttribute('src'); });
$('[name=tour]', f).addEventListener('change', dates);
$('form', f).addEventListener('submit', e => { e.preventDefault(); $('.ok', f).hidden = false; });
pick(cur);
document.fonts.ready.then(draw);
}
