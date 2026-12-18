// Cross Cleanse front end (M3, Dec 2026)

// ── State ──
const profile = { skin_type: null, skin_types: [], concerns: [], budget: null, sensitivities: ['none'], experience: null, existing_actives: [] };
let allProducts = [];
let activeFilters = { skin: [], type: [], price: [], concern: [], pref: [] };
let currentStep = 1;
let lastRoutine = null;

// A/B test: half of visitors see the starter routine first, half the full routine.
const ROUTINE_VARIANT = (() => {
  try {
    let v = localStorage.getItem('cc_variant');
    if (v !== 'starter' && v !== 'full') { v = Math.random() < 0.5 ? 'starter' : 'full'; localStorage.setItem('cc_variant', v); }
    return v;
  } catch (e) { return Math.random() < 0.5 ? 'starter' : 'full'; }
})();
let routineView = ROUTINE_VARIANT;

const STEP_LABELS = { 1: 'Cleanse', 2: 'Tone', 3: 'Treat', 4: 'Eyes', 5: 'Moisturize', 6: 'Protect' };
const TYPE_LABELS = { Cleanser: 'Cleansers', Toner: 'Toners', Serum: 'Serums', Moisturiser: 'Moisturizers', SPF: 'Sunscreens', 'Eye Care': 'Eye care', Mask: 'Masks', Exfoliator: 'Exfoliators', Oil: 'Oils' };
const LIBRARY = ['hyaluronic acid', 'ceramides', 'niacinamide', 'centella asiatica', 'vitamin c', 'retinol', 'salicylic acid', 'glycolic acid'];

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// ── Anonymous usage tracking (no names or quiz answers; a random id per visit) ──
const SESSION_ID = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Math.random()).slice(2);
function track(event, value) {
  try {
    const body = JSON.stringify({ event, session: SESSION_ID, value: value ?? null });
    if (navigator.sendBeacon) navigator.sendBeacon('/api/event', new Blob([body], { type: 'application/json' }));
    else fetch('/api/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true });
  } catch (e) { /* tracking must never break the site */ }
}

// ── Navigation ──
function showSection(name) {
  if (name === 'quiz') track('quiz_start');
  document.querySelectorAll('.section').forEach(s => s.classList.toggle('active', s.id === 'section-' + name));
  document.querySelectorAll('[data-nav]').forEach(b => b.classList.toggle('current', b.dataset.nav === name));
  window.scrollTo({ top: 0 });
  if (name === 'catalog') renderCatalog();
  if (name === 'home') initHeroTypewriter();
  if (name === 'checker') loadProducts();
}

// ── Quiz ──
function updateProgress(step) {
  document.getElementById('progressFill').style.width = (step / 6 * 100) + '%';
  document.getElementById('progressLabel').textContent = step + ' of 6';
  document.getElementById('progress').setAttribute('aria-valuenow', step);
}
function showStep(n) {
  if (n > 1) track('quiz_step', n);
  currentStep = n;
  document.querySelectorAll('.quiz-step').forEach(s => s.classList.toggle('active', s.id === 'step-' + n));
  updateProgress(n);
  window.scrollTo({ top: 0 });
}
function quizBack() { if (currentStep > 1) showStep(currentStep - 1); else showSection('home'); }

function selectOption(el) {
  const field = el.dataset.field;
  document.querySelectorAll(`[data-field="${field}"]`).forEach(b => b.classList.remove('selected'));
  el.classList.add('selected');
  profile[field] = el.dataset.value;
}

function toggleSkinType(el) {
  const value = el.dataset.value;
  if (el.classList.contains('selected')) {
    el.classList.remove('selected');
    profile.skin_types = profile.skin_types.filter(v => v !== value);
  } else {
    if (profile.skin_types.length >= 3) { showToast('You can pick up to 3 skin types'); return; }
    el.classList.add('selected');
    profile.skin_types.push(value);
  }
  profile.skin_type = profile.skin_types[0] || null;
}

// Exclusive options ("Nothing to avoid", "None of these", "I'm not sure") can't be combined with others.
function toggleOption(el) {
  const field = el.dataset.field;
  const value = el.dataset.value;
  const exclusive = el.dataset.exclusive === 'true';
  if (!Array.isArray(profile[field])) profile[field] = [];
  if (el.classList.contains('selected')) {
    el.classList.remove('selected');
    profile[field] = profile[field].filter(v => v !== value);
    return;
  }
  if (field === 'concerns' && profile[field].length >= 3) { showToast('You can pick up to 3'); return; }
  document.querySelectorAll(`[data-field="${field}"]`).forEach(b => {
    if (exclusive || b.dataset.exclusive === 'true') {
      b.classList.remove('selected');
      profile[field] = profile[field].filter(v => v !== b.dataset.value);
    }
  });
  el.classList.add('selected');
  profile[field].push(value);
}

function nextStep(current) {
  const checks = {
    1: [() => profile.skin_types.length > 0, 'Pick at least one skin type'],
    2: [() => profile.concerns.length > 0, 'Pick at least one thing to improve'],
    3: [() => profile.budget, 'Pick a price range'],
    4: [() => profile.sensitivities.length > 0, 'Pick an option, or "Nothing to avoid"'],
    5: [() => profile.experience, 'Pick how familiar you are'],
  };
  const [ok, msg] = checks[current] || [() => true];
  if (!ok()) { showToast(msg); return; }
  showStep(current + 1);
}

function restartQuiz() {
  Object.assign(profile, { skin_type: null, skin_types: [], concerns: [], budget: null, sensitivities: ['none'], experience: null, existing_actives: [] });
  document.querySelectorAll('.option').forEach(b => b.classList.toggle('selected', b.id === 'sensitivityNone'));
  showStep(1);
  showSection('quiz');
}

async function submitQuiz() {
  if (profile.existing_actives.length === 0) { showToast('Pick one, or choose "I\'m not sure"'); return; }
  showLoading(true);
  try {
    const res = await fetch('/api/routine', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(profile) });
    if (!res.ok) throw new Error(res.status);
    const data = await res.json();
    renderResults(data);
    showSection('results');
    track('quiz_complete');
  } catch (e) {
    showToast('Your routine didn\'t load. Check your connection and try again.');
  } finally { showLoading(false); }
}

// ── Results ──
function renderResults(data) {
  lastRoutine = data;
  const skin = profile.skin_types.join(' and ');
  const budget = { budget: 'under $20', mid: '$20 to $60', luxury: 'over $60' }[profile.budget];
  document.getElementById('results-sub').textContent =
    `For ${skin} skin, with products ${budget} where possible.`;
  renderCoverage(data.coverage || []);
  renderConflicts('conflicts-section', data.conflicts || []);
  track('variant', ROUTINE_VARIANT);
  setRoutineView(routineView, false);
  renderWeekly(data.weekly_mask);
  showTab('am');
  document.querySelectorAll('.star').forEach(s => s.classList.remove('lit'));
}

// Starter vs full routine. The default is the visitor's A/B variant.
function setRoutineView(view, userChose = true) {
  routineView = view;
  document.querySelectorAll('.view-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.view === view);
    b.setAttribute('aria-pressed', b.dataset.view === view);
  });
  if (userChose) track('routine_view', view);
  if (!lastRoutine) return;
  const pick = list => view === 'starter' ? list.filter(p => p.starter) : list;
  renderRoutineList('am-list', pick(lastRoutine.am || []));
  renderRoutineList('pm-list', pick(lastRoutine.pm || []));
  document.getElementById('view-note').textContent = view === 'starter'
    ? 'Just the essentials. Use these for two or three weeks, then switch to the full routine if you want more.'
    : 'Everything we matched for you. You don\'t need all of it on day one.';
}

function renderCoverage(coverage) {
  const el = document.getElementById('coverage');
  if (!coverage.length) { el.innerHTML = ''; return; }
  const missing = coverage.filter(c => !c.covered).map(c => c.concern);
  el.innerHTML = '<span class="coverage-label">Covers</span>' + coverage.map(c =>
    `<span class="coverage-chip ${c.covered ? 'ok' : 'miss'}">${c.covered ? '' : 'Not yet: '}${esc(c.concern)}</span>`).join('')
    + (missing.length ? `<p class="coverage-miss">We couldn't find a good match for ${esc(missing.join(' or '))} in your price range. Try widening your budget, or browse the products page.</p>` : '');
}

function renderConflicts(id, conflicts) {
  const el = document.getElementById(id);
  if (!conflicts.length) { el.classList.add('hidden'); el.innerHTML = ''; return; }
  el.classList.remove('hidden');
  el.innerHTML = conflicts.map(conflictCard).join('');
}

function conflictCard(c) {
  const title = c.severity === 'high' ? 'Don\'t use these together' : c.severity === 'medium' ? 'Better at different times' : 'Good to know';
  return `
    <article class="conflict ${esc(c.severity)}">
      <h3>${title}</h3>
      <div class="conflict-pair">
        <div><span class="conflict-ing">${esc(c.name_a)}</span><span class="conflict-products">${(c.products_a || []).map(esc).join(', ')}</span></div>
        <span class="conflict-plus" aria-hidden="true">+</span>
        <div><span class="conflict-ing">${esc(c.name_b)}</span><span class="conflict-products">${(c.products_b || []).map(esc).join(', ')}</span></div>
      </div>
      <p>${esc(c.message)}</p>
      <p class="conflict-tip"><strong>What to do:</strong> ${esc(c.tip)}</p>
    </article>`;
}

function productCard(p, badge, stepLabel, extra = '') {
  const notes = (p.ingredient_notes || []).map(n => `<li><strong>${esc(n.name)}</strong> ${esc(n.note)}</li>`).join('');
  return `
    <article class="product">
      <div class="product-step"><span class="product-num">${badge}</span>${esc(stepLabel)}</div>
      <div class="product-thumb">${productIcon(p.type)}</div>
      <div class="product-body">
        <h3 class="product-name">${esc(p.name)}</h3>
        <p class="product-brand">${esc(p.brand)}, $${Number(p.price).toFixed(2)}</p>
        <p class="product-why">${esc(p.why || '')}</p>
        ${notes ? `<details class="product-notes"><summary>What's in it</summary><ul>${notes}</ul></details>` : ''}
        ${extra}
      </div>
      <div class="product-action">${shopLink(p)}</div>
    </article>`;
}

function renderRoutineList(listId, products) {
  const el = document.getElementById(listId);
  el.innerHTML = products.length
    ? products.map((p, i) => productCard(p, i + 1, STEP_LABELS[p.step] || p.type)).join('')
    : '<p class="empty">Nothing for this part of the day in the starter routine. Switch to the full routine to see more.</p>';
}

function renderWeekly(mask) {
  const el = document.getElementById('weekly-list');
  el.innerHTML = mask
    ? productCard({ ...mask, why: 'An optional extra. Use it on a night without retinol or exfoliating acids.' }, '1', 'Mask')
    : '<p class="empty">We didn\'t find a mask that fits your answers. The products page has more options.</p>';
}

function showTab(name) {
  document.querySelectorAll('.tab').forEach(t => {
    const on = t.dataset.tab === name;
    t.classList.toggle('active', on);
    t.setAttribute('aria-selected', on);
  });
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
}

function rateStar(n) {
  track('confidence_rating', n);
  document.querySelectorAll('.star').forEach((s, i) => s.classList.toggle('lit', i < n));
  document.getElementById('star-label').textContent = 'Thanks. Your answer helps us improve the matches.';
}

// Cross Cleanse doesn't sell products: each product links to an Amazon search for it.
function shopLink(p) {
  if (!p.shop_url) return '';
  return `<a class="shop-link" href="${esc(p.shop_url)}" target="_blank" rel="noopener noreferrer"
            onclick="track('product_click', ${Number(p.id)})">${esc(p.shop_label || 'Shop')}<span class="visually-hidden"> (opens in a new tab)</span></a>`;
}

// Drawn product shapes in brand colors (no real product photos)
function productIcon(type) {
  const kind = { Cleanser: 'pump', Toner: 'bottle', Serum: 'dropper', Oil: 'dropper', Moisturiser: 'jar', Mask: 'pot', 'Eye Care': 'tube', SPF: 'tube', Exfoliator: 'bottle' }[type] || 'bottle';
  const shapes = {
    pump: '<rect x="22" y="30" width="36" height="52" rx="7" fill="#23407A"/><rect x="34" y="18" width="12" height="13" fill="#152A54"/><path d="M34 18h22v5h-6" fill="none" stroke="#152A54" stroke-width="4"/><rect x="28" y="48" width="24" height="20" rx="2" fill="#F5F7FA"/>',
    bottle: '<rect x="22" y="32" width="36" height="50" rx="9" fill="#C9DCF0"/><rect x="31" y="18" width="18" height="15" rx="3" fill="#4F7DB8"/><rect x="28" y="50" width="24" height="18" rx="2" fill="#FFFFFF"/>',
    dropper: '<rect x="24" y="40" width="32" height="42" rx="7" fill="#E3EBF5" stroke="#C3D1E3"/><rect x="32" y="27" width="16" height="14" fill="#6F9BD1"/><ellipse cx="40" cy="22" rx="7" ry="6" fill="#4F7DB8"/><rect x="29" y="56" width="22" height="16" rx="2" fill="#C9DCF0"/>',
    jar: '<rect x="16" y="50" width="48" height="32" rx="7" fill="#FFFFFF" stroke="#DCE4EE"/><rect x="18" y="38" width="44" height="13" rx="4" fill="#9DBEE3"/>',
    pot: '<ellipse cx="40" cy="74" rx="26" ry="8" fill="#DCE4EE"/><path d="M14 50h52l-4 24H18z" fill="#4F7DB8"/><ellipse cx="40" cy="50" rx="26" ry="8" fill="#9DBEE3"/><path d="M50 30c6 6 6 14 0 20" stroke="#6F9BD1" stroke-width="3" fill="none"/><rect x="47" y="20" width="6" height="14" rx="3" fill="#C9DCF0"/>',
    tube: '<path d="M26 16h28l-4 52H30z" fill="#6F9BD1"/><rect x="32" y="68" width="16" height="14" rx="2" fill="#1F3A6E"/><rect x="31" y="30" width="18" height="22" rx="1" fill="#F5F7FA"/>',
  };
  return `<svg viewBox="0 0 80 90" aria-hidden="true">${shapes[kind]}</svg>`;
}

// ── Conflict checker ──
const checker = { actives: new Set(), picked: [] };

function toggleChip(el) {
  const a = el.dataset.active;
  if (checker.actives.has(a)) checker.actives.delete(a); else checker.actives.add(a);
  el.classList.toggle('selected', checker.actives.has(a));
  el.setAttribute('aria-pressed', checker.actives.has(a));
}

function checkerSearch(q) {
  const list = document.getElementById('checker-results');
  q = q.trim().toLowerCase();
  if (q.length < 2) { list.innerHTML = ''; return; }
  const hits = allProducts.filter(p => (p.name + ' ' + p.brand).toLowerCase().includes(q) && !checker.picked.includes(p.id)).slice(0, 6);
  list.innerHTML = hits.length
    ? hits.map(p => `<li><button onclick="checkerAdd(${p.id})">${esc(p.name)} <span>${esc(p.brand)}</span></button></li>`).join('')
    : '<li class="search-empty">No products match. Try a brand name, or pick an ingredient above instead.</li>';
}

function checkerAdd(id) {
  if (!checker.picked.includes(id)) checker.picked.push(id);
  document.getElementById('checker-search').value = '';
  document.getElementById('checker-results').innerHTML = '';
  renderPicked();
}
function checkerRemove(id) { checker.picked = checker.picked.filter(x => x !== id); renderPicked(); }
function renderPicked() {
  document.getElementById('checker-picked').innerHTML = checker.picked.map(id => {
    const p = allProducts.find(x => x.id === id);
    return p ? `<li>${esc(p.name)} <button class="link" onclick="checkerRemove(${id})" aria-label="Remove ${esc(p.name)}">Remove</button></li>` : '';
  }).join('');
}

async function runChecker() {
  const out = document.getElementById('checker-output');
  const total = checker.actives.size + checker.picked.length;
  if (total < 2) { out.innerHTML = '<p class="empty">Add at least two things to compare: ingredients you use, products from the list, or both.</p>'; return; }
  track('checker_run', total);
  try {
    const res = await fetch('/api/conflicts', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ product_ids: checker.picked, existing_actives: [...checker.actives] }) });
    const { conflicts } = await res.json();
    out.innerHTML = conflicts.length
      ? conflicts.map(conflictCard).join('')
      : '<div class="all-clear"><h3>No clashes found</h3><p>None of these are in the combinations we check: retinol with acids, retinol with vitamin C, benzoyl peroxide with retinol or vitamin C, and pure vitamin C with niacinamide. If your skin stings or turns red, stop using the newest product.</p></div>';
  } catch (e) { out.innerHTML = '<p class="empty">The check didn\'t run. Check your connection and try again.</p>'; }
}

// ── Products page ──
async function loadProducts() {
  if (allProducts.length) return allProducts;
  try { allProducts = await (await fetch('/api/products')).json(); } catch (e) { allProducts = []; }
  return allProducts;
}
async function renderCatalog() { await loadProducts(); applyCatalogFilters(); }

function applyCatalogFilters() {
  const sort = document.getElementById('sortSelect')?.value || 'default';
  let products = [...allProducts];
  const f = activeFilters;
  if (f.skin.length) products = products.filter(p => f.skin.some(s => p.skin_types.includes(s) || p.skin_types.includes('all')));
  if (f.type.length) products = products.filter(p => f.type.includes(p.type));
  if (f.price.length) products = products.filter(p => f.price.includes(p.price_tier));
  if (f.concern.length) products = products.filter(p => f.concern.some(c => p.concerns.includes(c)));
  if (f.pref.includes('fragrance_free')) products = products.filter(p => p.fragrance_free);
  if (f.pref.includes('alcohol_free')) products = products.filter(p => p.alcohol_free);
  if (sort === 'price-asc') products.sort((a, b) => a.price - b.price);
  else if (sort === 'price-desc') products.sort((a, b) => b.price - a.price);
  else if (sort === 'name') products.sort((a, b) => a.name.localeCompare(b.name));

  document.getElementById('resultsCount').textContent = `${products.length} product${products.length !== 1 ? 's' : ''}`;
  document.getElementById('catalog-grid').innerHTML = products.length === 0
    ? '<p class="empty">No products match all of these filters. <button class="link" onclick="clearFilters()">Clear filters</button></p>'
    : products.map(p => `
      <article class="card">
        <div class="card-thumb">${productIcon(p.type)}</div>
        <p class="card-type">${esc(TYPE_LABELS[p.type] || p.type).replace(/s$/, '')}</p>
        <h3 class="card-name">${esc(p.name)}</h3>
        <p class="card-brand">${esc(p.brand)}</p>
        ${p.review_count > 0 ? `<p class="card-reviews">${Number(p.review_count).toLocaleString()} reviews at Soko Glam</p>` : ''}
        <div class="card-foot"><span class="card-price">$${Number(p.price).toFixed(2)}</span>${shopLink(p)}</div>
      </article>`).join('');
}

function toggleFilter(el) {
  const { filter, value } = el.dataset;
  const list = activeFilters[filter];
  const i = list.indexOf(value);
  if (i >= 0) list.splice(i, 1); else list.push(value);
  el.classList.toggle('selected', i < 0);
  el.setAttribute('aria-pressed', i < 0);
  applyCatalogFilters();
}
function clearFilters() {
  activeFilters = { skin: [], type: [], price: [], concern: [], pref: [] };
  document.querySelectorAll('.filters .chip').forEach(c => { c.classList.remove('selected'); c.setAttribute('aria-pressed', false); });
  applyCatalogFilters();
}
function browseType(type) {
  clearFilters();
  activeFilters.type = [type];
  document.querySelectorAll(`.filters [data-filter="type"][data-value="${type}"]`).forEach(c => c.classList.add('selected'));
  showSection('catalog');
}

// ── Home page content from the data ──
async function renderHome() {
  await loadProducts();
  const counts = {};
  allProducts.forEach(p => { counts[p.type] = (counts[p.type] || 0) + 1; });
  document.getElementById('category-row').innerHTML = ['Cleanser', 'Toner', 'Serum', 'Moisturiser', 'SPF', 'Mask']
    .map(t => `<button class="category" onclick="browseType('${t}')">
        <span class="category-arch">${productIcon(t)}</span>
        <span class="category-name">${TYPE_LABELS[t]}</span>
        <span class="category-count">${counts[t] || 0} products</span>
      </button>`).join('');
  try {
    const info = await (await fetch('/api/ingredients')).json();
    document.getElementById('library-list').innerHTML = LIBRARY.filter(k => info[k])
      .map(k => `<div><dt>${esc(k.replace(/\b\w/g, c => c.toUpperCase()))}</dt><dd>${esc(info[k].charAt(0).toUpperCase() + info[k].slice(1))}.</dd></div>`).join('');
  } catch (e) { /* section stays empty */ }
}

// ── Feedback ──
let toastTimer;
function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2800);
}
function showLoading(show) { document.getElementById('loading').classList.toggle('hidden', !show); }

// ── Hero typewriter ──
// Bug fix (Dec 2026): it used to start on page load AND every time Home was
// shown, so several loops typed into the headline at once and garbled it.
// Now a single loop runs, and the line keeps its height while the word changes.
let typewriterTimer = null;
function initHeroTypewriter() {
  const target = document.querySelector('.hero-title em');
  if (!target) return;
  const words = ['your skin.', 'your concerns.', 'your budget.', 'your routine.'];
  clearTimeout(typewriterTimer);
  target.textContent = words[0];
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  let wi = 0, ci = words[0].length, deleting = true;
  function tick() {
    const word = words[wi];
    if (!deleting) {
      target.textContent = word.slice(0, ++ci);
      if (ci >= word.length) { deleting = true; typewriterTimer = setTimeout(tick, 2600); return; }
    } else {
      ci -= 1;
      target.textContent = ci > 0 ? word.slice(0, ci) : '\u00a0';
      if (ci <= 0) { deleting = false; wi = (wi + 1) % words.length; typewriterTimer = setTimeout(tick, 400); return; }
    }
    typewriterTimer = setTimeout(tick, deleting ? 55 : 95);
  }
  typewriterTimer = setTimeout(tick, 2600);
}

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
  updateProgress(1);
  renderHome();
  initHeroTypewriter();
});
