// Cross Cleanse front end (M3, Dec 2026)

// ── State ──
const REDUCED = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const profile = { skin_type: null, skin_types: [], concerns: [], budget: null, sensitivities: [], experience: null, existing_actives: [] };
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
  document.body.dataset.page = name;
  if (name === 'quiz') track('quiz_start');
  document.querySelectorAll('.section').forEach(s => s.classList.toggle('active', s.id === 'section-' + name));
  document.querySelectorAll('[data-nav]').forEach(b => b.classList.toggle('current', b.dataset.nav === name));
  window.scrollTo({ top: 0 });
  if (name === 'catalog') renderCatalog();
  if (name === 'ingredients') renderIngredients();
  replayReveal(document.getElementById('section-' + name));
  if (name === 'home') { initHeroTypewriter(); requestAnimationFrame(updateScroll); }
  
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
  replayReveal(document.getElementById('step-' + n));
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
  Object.assign(profile, { skin_type: null, skin_types: [], concerns: [], budget: null, sensitivities: [], experience: null, existing_actives: [] });
  document.querySelectorAll('.option').forEach(b => b.classList.remove('selected'));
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
        ${p.rating ? `<p class="product-rating">${Number(p.rating).toFixed(1)} out of 5 from ${Number(p.reviews || 0).toLocaleString()} Sephora reviews</p>` : ''}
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
  const ext = (href, text, extra = '') => `<a class="${extra}" href="${esc(href)}" target="_blank" rel="noopener noreferrer"
            onclick="track('product_click', ${Number(p.id)})">${text}<span class="visually-hidden"> (opens in a new tab)</span></a>`;
  const main = ext(p.shop_url, esc(p.shop_label || 'Shop') + `<span class="visually-hidden"> for ${esc(p.name)}</span>`, 'shop-link');
  // Sephora pages can disappear when a product is discontinued: offer Sephora's own search and Amazon
  const alt = p.sephora_search
    ? `<span class="shop-alt">Not there? ${ext(p.sephora_search, 'Search Sephora')} or ${ext(p.amazon_url, 'Amazon')}</span>`
    : (p.amazon_url ? `<span class="shop-alt">${ext(p.amazon_url, 'or find it on Amazon')}</span>` : '');
  return `<span class="shop-links">${main}${alt}</span>`;
}

// Drawn product shapes in brand colors (no real product photos)
function productIcon(type) {
  const kind = { Cleanser: 'pump', Toner: 'bottle', Serum: 'dropper', Oil: 'dropper', Moisturiser: 'jar', Mask: 'pot', 'Eye Care': 'tube', SPF: 'tube', Exfoliator: 'bottle' }[type] || 'bottle';
  const shapes = {
    pump: '<rect x="22" y="30" width="36" height="52" rx="7" fill="#23407A"/><rect x="34" y="18" width="12" height="13" fill="#152A54"/><path d="M34 18h22v5h-6" fill="none" stroke="#152A54" stroke-width="4"/><rect x="28" y="48" width="24" height="20" rx="2" fill="#F5F7FA"/>',
    bottle: '<rect x="22" y="32" width="36" height="50" rx="9" fill="#C9DCF0"/><rect x="31" y="18" width="18" height="15" rx="3" fill="#4F7DB8"/><rect x="28" y="50" width="24" height="18" rx="2" fill="#FFFFFF"/>',
    dropper: '<rect x="24" y="40" width="32" height="42" rx="7" fill="#E3EBF5" stroke="#C3D1E3"/><rect x="31" y="22" width="18" height="19" rx="3" fill="#6F9BD1"/><rect x="29" y="56" width="22" height="16" rx="2" fill="#C9DCF0"/>',
    jar: '<rect x="16" y="50" width="48" height="32" rx="7" fill="#FFFFFF" stroke="#DCE4EE"/><rect x="18" y="38" width="44" height="13" rx="4" fill="#9DBEE3"/>',
    pot: '<rect x="12" y="56" width="56" height="26" rx="8" fill="#FFFFFF" stroke="#DCE4EE"/><rect x="14" y="45" width="52" height="12" rx="4" fill="#B7B3EC"/><rect x="26" y="63" width="28" height="11" rx="2" fill="#EEF0FB"/>',
    tube: '<path d="M26 16h28l-4 52H30z" fill="#6F9BD1"/><rect x="32" y="68" width="16" height="14" rx="2" fill="#1F3A6E"/><rect x="31" y="30" width="18" height="22" rx="1" fill="#F5F7FA"/>',
  };
  return `<svg viewBox="0 0 80 90" aria-hidden="true">${shapes[kind]}</svg>`;
}

// ── Check my routine ──
const checker = { actives: new Set(), skin: new Set(), picked: [] };   // picked: {id,name,brand} or {custom:true,name,ingredients}

function toggleChip(el) {
  const a = el.dataset.active;
  if (checker.actives.has(a)) checker.actives.delete(a); else checker.actives.add(a);
  el.classList.toggle('selected', checker.actives.has(a));
  el.setAttribute('aria-pressed', checker.actives.has(a));
}
function toggleSkinChip(el) {
  const s = el.dataset.skin;
  if (checker.skin.has(s)) checker.skin.delete(s); else checker.skin.add(s);
  el.classList.toggle('selected', checker.skin.has(s));
  el.setAttribute('aria-pressed', checker.skin.has(s));
}

let searchTimer, searchSeq = 0, checkerHits = [];
function checkerSearch(q) {
  clearTimeout(searchTimer);
  const list = document.getElementById('checker-results');
  q = q.trim();
  if (q.length < 2) { list.innerHTML = ''; return; }
  searchTimer = setTimeout(async () => {
    const seq = ++searchSeq;
    try {
      const hits = await (await fetch('/api/search?ext=1&q=' + encodeURIComponent(q))).json();
      if (seq !== searchSeq) return;                       // a newer search already ran
      const fresh = hits.filter(h => !checker.picked.some(p => (h.id && p.id === h.id) || (h.ext && p.name === h.name)));
      checkerHits = fresh;
      list.innerHTML = fresh.length
        ? fresh.map((p, i) => `<li><button onclick="checkerAdd(checkerHits[${i}])">${esc(p.name)} <span>${esc(p.brand)}</span>${p.ext ? '<span class="ext-tag">Open Beauty Facts</span>' : ''}</button></li>`).join('')
          + (fresh.some(p => p.ext) ? '<li class="search-credit">Some results come from Open Beauty Facts, an open product database.</li>' : '')
        : '<li class="search-empty">Not found. Use "Paste its ingredient list" below: copy it from the product page on Amazon or the box.</li>';
    } catch (e) { list.innerHTML = '<li class="search-empty">Search didn\'t load. Check your connection and try again.</li>'; }
  }, 150);
}

function checkerAdd(p) {
  if (!p) return;
  if (p.ext) {     // from Open Beauty Facts: send its ingredient list like a pasted product
    if (!checker.picked.some(x => x.custom && x.name === p.name))
      checker.picked.push({ custom: true, ext: true, name: p.name, brand: p.brand, ingredients: p.ingredients, key: Date.now() });
  } else if (!checker.picked.some(x => x.id === p.id)) checker.picked.push(p);
  document.getElementById('checker-search').value = '';
  document.getElementById('checker-results').innerHTML = '';
  renderPicked();
}
function togglePaste() {
  const box = document.getElementById('paste-box');
  box.hidden = !box.hidden;
  document.getElementById('paste-toggle').setAttribute('aria-expanded', !box.hidden);
  if (!box.hidden) document.getElementById('paste-name').focus();
}
function addPasted() {
  const name = document.getElementById('paste-name').value.trim() || 'My product';
  const ingredients = document.getElementById('paste-ings').value.trim();
  if (ingredients.split(',').length < 3) { showToast('Paste the full ingredient list, with ingredients separated by commas'); return; }
  checker.picked.push({ custom: true, name, ingredients, key: Date.now() });
  document.getElementById('paste-name').value = '';
  document.getElementById('paste-ings').value = '';
  togglePaste();
  renderPicked();
}
function checkerRemove(i) { checker.picked.splice(i, 1); renderPicked(); }
function renderPicked() {
  document.getElementById('checker-picked').innerHTML = checker.picked.map((p, i) =>
    `<li><span>${esc(p.name)}${p.brand ? ` <em>${esc(p.brand)}</em>` : ''}${p.custom ? (p.ext ? ' <em>ingredients from Open Beauty Facts</em>' : ' <em>pasted ingredients</em>') : ''}</span>
     <button class="link" onclick="checkerRemove(${i})" aria-label="Remove ${esc(p.name)}">Remove</button></li>`).join('');
}

async function runChecker() {
  const out = document.getElementById('checker-output');
  const total = checker.actives.size + checker.picked.length;
  if (total < 1) { out.innerHTML = '<p class="empty">Add at least one product, or pick an ingredient you use.</p>'; return; }
  track('checker_run', total);
  try {
    const res = await fetch('/api/check-routine', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        product_ids: checker.picked.filter(p => !p.custom).map(p => p.id),
        custom: checker.picked.filter(p => p.custom).map(p => ({ name: p.name, ingredients: p.ingredients })),
        existing_actives: [...checker.actives],
        skin_types: [...checker.skin],
        breakout_prone: document.getElementById('breakout-prone').checked,
      }) });
    if (!res.ok) throw new Error(res.status);
    renderCheck(await res.json());
    out.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'start' });
  } catch (e) { out.innerHTML = '<p class="empty">The check didn\'t run. Check your connection and try again.</p>'; }
}

function renderCheck(r) {
  const s = r.summary;
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const lines = [
    [s.clashes, plural(s.clashes, 'clash between products', 'clashes between products'), 'No clashes between products'],
    [s.breakout_flags, plural(s.breakout_flags, 'product may clog pores', 'products may clog pores'), 'Nothing we flag for clogged pores'],
    [s.fit_issues, plural(s.fit_issues, 'note about your skin type', 'notes about your skin type'), 'No skin-type concerns'],
  ];
  const summary = `<ul class="check-summary">${lines.map(([n, bad, good]) =>
    `<li class="${n ? 'bad' : 'good'}"><span aria-hidden="true">${n ? '!' : '✓'}</span>${n ? bad : good}</li>`).join('')}</ul>`;
  const conflicts = r.conflicts.length ? `<h2 class="h3">Clashes</h2>` + r.conflicts.map(conflictCard).join('') : '';
  const icon = { ok: '✓', warn: '!', info: 'i' };
  const products = r.products.length ? `<h2 class="h3">Product by product</h2>` + r.products.map(p => `
    <article class="report">
      <h3>${esc(p.name)}${p.brand ? ` <span>${esc(p.brand)}</span>` : ''}</h3>
      ${p.actives.length ? `<p class="report-actives">Strong ingredients: ${p.actives.map(esc).join(', ')}</p>` : ''}
      <ul class="flags">${p.flags.map(f => `<li class="flag ${f.level}"><span class="flag-icon" aria-hidden="true">${icon[f.level]}</span>${esc(f.text)}</li>`).join('')
        || '<li class="flag ok"><span class="flag-icon" aria-hidden="true">✓</span>Nothing to flag.</li>'}</ul>
    </article>`).join('') : '';
  document.getElementById('checker-output').innerHTML = summary + conflicts + products +
    `<p class="check-note">Pore-clogging ratings come mostly from older lab tests and depend on how much is in the product, so treat a flag as "watch for breakouts", not a verdict. Skin-type labels come from the seller. This isn't medical advice; if your skin reacts, stop the newest product.</p>`;
}

// ── Products page ──
async function loadProducts() {
  if (allProducts.length) return allProducts;
  try { allProducts = await (await fetch('/api/products')).json(); } catch (e) { allProducts = []; }
  return allProducts;
}
async function renderCatalog() { await loadProducts(); applyCatalogFilters(); }

let catalogLimit = 48;
function applyCatalogFilters(resetLimit = true) {
  if (resetLimit) catalogLimit = 48;
  const sort = document.getElementById('sortSelect')?.value || 'default';
  const q = (document.getElementById('catalog-search')?.value || '').trim().toLowerCase();
  let products = [...allProducts];
  const f = activeFilters;
  if (q) products = products.filter(p => (p.brand + ' ' + p.name).toLowerCase().includes(q));
  if (f.skin.length) products = products.filter(p => f.skin.some(s => p.skin_types.includes(s) || p.skin_types.includes('all')));
  if (f.type.length) products = products.filter(p => f.type.includes(p.type));
  if (f.price.length) products = products.filter(p => f.price.includes(p.price_tier));
  if (f.concern.length) products = products.filter(p => f.concern.some(c => p.concerns.includes(c)));
  if (f.pref.includes('fragrance_free')) products = products.filter(p => p.fragrance_free);
  if (f.pref.includes('alcohol_free')) products = products.filter(p => p.alcohol_free);
  const popularity = p => (p.rating || 4) * Math.log10(10 + (p.reviews || 0));
  if (sort === 'price-asc') products.sort((a, b) => a.price - b.price);
  else if (sort === 'price-desc') products.sort((a, b) => b.price - a.price);
  else if (sort === 'name') products.sort((a, b) => a.name.localeCompare(b.name));
  else if (sort === 'rating') products.sort((a, b) => (b.rating || 0) - (a.rating || 0) || (b.reviews || 0) - (a.reviews || 0));
  else products.sort((a, b) => popularity(b) - popularity(a));

  const shown = products.slice(0, catalogLimit);
  document.getElementById('resultsCount').textContent =
    `${products.length.toLocaleString()} product${products.length !== 1 ? 's' : ''}`;
  const reviewLine = p => p.rating
    ? `<p class="card-reviews">${Number(p.rating).toFixed(1)} out of 5 from ${Number(p.reviews || 0).toLocaleString()} Sephora reviews</p>`
    : (p.review_count > 0 ? `<p class="card-reviews">${Number(p.review_count).toLocaleString()} reviews at Soko Glam</p>` : '');
  document.getElementById('catalog-grid').innerHTML = products.length === 0
    ? '<p class="empty">No products match all of these filters. <button class="link" onclick="clearFilters()">Clear filters</button></p>'
    : shown.map(p => `
      <article class="card">
        <div class="card-thumb">${productIcon(p.type)}</div>
        <p class="card-type">${esc(TYPE_LABELS[p.type] || p.type).replace(/s$/, '')}</p>
        <h3 class="card-name">${esc(p.name)}</h3>
        <p class="card-brand">${esc(p.brand)}</p>
        ${reviewLine(p)}
        <div class="card-foot"><span class="card-price">$${Number(p.price).toFixed(2)}</span>${shopLink(p)}</div>
      </article>`).join('');
  const more = document.getElementById('catalog-more');
  more.hidden = products.length <= catalogLimit;
  more.textContent = `Show more (${(products.length - catalogLimit).toLocaleString()} left)`;
}
function showMoreProducts() { catalogLimit += 48; applyCatalogFilters(false); }

let catalogSearchTimer;
function catalogSearch() { clearTimeout(catalogSearchTimer); catalogSearchTimer = setTimeout(() => applyCatalogFilters(), 150); }

function toggleFilter(el) {
  const { filter, value } = el.dataset;
  const list = activeFilters[filter];
  const i = list.indexOf(value);
  if (i >= 0) list.splice(i, 1); else list.push(value);
  el.classList.toggle('selected', i < 0);
  el.setAttribute('aria-pressed', i < 0);
  if (!REDUCED && el.animate) el.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.1)' }, { transform: 'scale(1)' }], { duration: 260, easing: 'ease-out' });
  updateFilterCounts();
  applyCatalogFilters();
}
// Show how many options are picked on each dropdown, and the Clear button when any are
function updateFilterCounts() {
  let total = 0;
  document.querySelectorAll('.fdrop').forEach(d => {
    const n = d.querySelectorAll('.chip.selected').length; total += n;
    d.querySelector('.fcount').textContent = n ? n : '';
    d.classList.toggle('has-picks', n > 0);
    d.querySelector('summary').setAttribute('aria-label', d.querySelector('summary span').textContent + (n ? `, ${n} selected` : ''));
  });
  const clear = document.querySelector('.fclear'); if (clear) clear.hidden = total === 0;
  const all = document.querySelector('.fcount-all');
  if (all) {
    const changed = all.textContent !== String(total || '');
    all.textContent = total || ''; all.parentElement.classList.toggle('has-picks', total > 0);
    if (changed && total && !REDUCED && all.animate) all.animate([{ transform: 'scale(.6)' }, { transform: 'scale(1.15)' }, { transform: 'scale(1)' }], { duration: 320, easing: 'ease-out' });
  }
  const btn = document.getElementById('filter-toggle'); if (btn) btn.setAttribute('aria-label', 'Filters' + (total ? `, ${total} selected` : ''));
}
// Filters open as a panel in the page (it pushes the products down instead of covering them)
function toggleFilterPanel(force) {
  const panel = document.getElementById('filter-panel'), btn = document.getElementById('filter-toggle');
  const open = force === undefined ? panel.hidden : force;
  if (open === !panel.hidden) return;
  btn.setAttribute('aria-expanded', open);
  btn.classList.toggle('open', open);
  slide(panel, open, () => { if (!open) btn.focus(); });
}

// Smoothly grow or shrink an element's height (and fade it), then leave it in its natural state
function slide(el, open, done) {
  const isPanel = el.id === 'filter-panel';
  const owner = isPanel ? el : el.parentElement;
  const show = () => isPanel ? (el.hidden = false) : (owner.open = true);
  const hide = () => { if (isPanel) el.hidden = true; else owner.open = false; owner.classList.remove('closing'); };
  if (REDUCED || !el.animate) { open ? show() : hide(); done && done(); return; }
  if (el._anim) { el._anim.cancel(); el._anim = null; }
  owner.classList.toggle('closing', !open);           // arrow turns the moment you click, not when the motion ends
  if (open) show();
  const full = el.getBoundingClientRect().height || el.scrollHeight;
  el.style.overflow = 'hidden';
  el._anim = open
    // opening: quick start, gentle landing
    ? el.animate([{ height: '0px', opacity: 0 }, { height: full + 'px', opacity: 1 }],
                 { duration: 300, easing: 'cubic-bezier(.22, 1, .36, 1)' })
    // closing: short and accelerating, so it feels snappy instead of lingering
    : el.animate([{ height: full + 'px', opacity: 1 }, { height: '0px', opacity: 0 }],
                 { duration: 170, easing: 'cubic-bezier(.55, 0, .9, .45)' });
  el._anim.onfinish = () => { el.style.overflow = ''; el._anim = null; if (!open) hide(); done && done(); };
}

// Each filter group expands and collapses with the same motion
document.addEventListener('click', e => {
  const sum = e.target.closest('.filter-panel .fdrop > summary');
  if (!sum) return;
  e.preventDefault();
  const d = sum.parentElement;
  slide(d.querySelector('.fpanel'), !d.open);
});
function clearFilters() {
  activeFilters = { skin: [], type: [], price: [], concern: [], pref: [] };
  document.querySelectorAll('.filters .chip').forEach(c => { c.classList.remove('selected'); c.setAttribute('aria-pressed', false); });
  updateFilterCounts();
  applyCatalogFilters();
}
function browseType(type) {
  clearFilters();
  activeFilters.type = [type];
  document.querySelectorAll(`.filters [data-filter="type"][data-value="${type}"]`).forEach(c => c.classList.add('selected'));
  updateFilterCounts();
  showSection('catalog');
}

// Hero search: jump to the products page with the query filled in
function heroSearch(e) {
  e.preventDefault();
  const q = document.getElementById('hero-q').value.trim();
  showSection('catalog');
  const box = document.getElementById('catalog-search');
  if (box) { box.value = q; loadProducts().then(() => applyCatalogFilters()); }
}

// ── Ingredients page ──
let ingredientGuide = null;
async function renderIngredients() {
  if (!ingredientGuide) {
    try { ingredientGuide = await (await fetch('/api/ingredient-guide')).json(); } catch (e) { return; }
  }
  const g = ingredientGuide;
  const ext = (href, label) => `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)}<span class="visually-hidden"> (opens in a new tab)</span> <span aria-hidden="true">&#8599;</span></a>`;
  document.getElementById('ing-intro').textContent =
    `We read the full ingredient labels of ${g.total.toLocaleString()} products. Here's what shows up most, what each ingredient is for, and where dermatologists explain more.`;
  document.getElementById('ing-actives').innerHTML = g.actives.map(a => `
    <article class="ing-card">
      <h3>${esc(a.name)}</h3>
      <p class="ing-pct"><strong>${a.pct}%</strong> of labels</p>
      <p>${esc(a.what)}</p>
      <p class="ing-src">Learn more: ${ext(a.link, a.source)}</p>
    </article>`).join('');
  document.getElementById('ing-common').innerHTML = g.common.map(c => `
    <li>
      <div class="ing-row-top"><span class="ing-name">${esc(c.name)}</span><span class="ing-role">${esc(c.role)}</span><span class="ing-num">${c.pct}%</span></div>
      <div class="ing-bar" aria-hidden="true"><i style="width:${c.pct}%"></i></div>
      <p>${esc(c.what)}${c.link ? ' ' + ext(c.link, c.source) : ''}</p>
    </li>`).join('');
  document.getElementById('ing-further').innerHTML = g.further.map(f => `<li>${ext(f.link, f.title)}<span class="ing-by">${esc(f.source)}</span></li>`).join('');
}

// ── Home page content from the data ──
async function renderHome() {
  await loadProducts();
  const counts = {};
  allProducts.forEach(p => { counts[p.type] = (counts[p.type] || 0) + 1; });
  const row = document.getElementById('category-row');
  if (row) row.innerHTML = ['Cleanser', 'Toner', 'Serum', 'Moisturiser', 'SPF', 'Mask']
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
  const title = target.closest('.hero-title');
  function tick() {
    const word = words[wi];
    title.classList.add('typing');
    clearTimeout(title._idle);
    title._idle = setTimeout(() => title.classList.remove('typing'), 300);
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

// ── Scroll-driven motion (Apple-style) ──
// Each [data-scroll] element gets --p from 0 (just entering the screen) to 1 (just left it).
// Everything is skipped for people who ask their device to reduce motion.
let scrollQueued = false;
function updateScroll() {
  scrollQueued = false;
  if (!document.getElementById('section-home').classList.contains('active')) return;
  const vh = window.innerHeight;
  document.querySelectorAll('[data-scroll]').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.bottom < -200 || r.top > vh + 200) return;
    const p = Math.min(1, Math.max(0, (vh - r.top) / (vh + r.height)));
    el.style.setProperty('--p', p.toFixed(4));
  });
  // hero: progress from 0 at the top of the page to 1 once scrolled past it
  const hero = document.getElementById('hero');
  if (hero) {
    const hp = Math.min(1, Math.max(0, window.scrollY / Math.max(1, hero.offsetHeight)));
    hero.style.setProperty('--hp', hp.toFixed(4));
    hero.style.setProperty('--p', hp.toFixed(4));
  }
  // How it works: the step nearest the middle of the screen is active
  const steps = [...document.querySelectorAll('.how-steps li')];
  if (steps.length) {
    let best = steps[0], bestD = Infinity;
    steps.forEach(li => { const r = li.getBoundingClientRect(); const d = Math.abs(r.top + r.height / 2 - vh / 2); if (d < bestD) { bestD = d; best = li; } });
    if (!best.classList.contains('active')) {
      steps.forEach(li => li.classList.toggle('active', li === best));
      document.querySelectorAll('.scene').forEach(s => s.classList.toggle('active', s.dataset.scene === best.dataset.step));
    }
  }
}
function queueScroll() { if (!scrollQueued) { scrollQueued = true; requestAnimationFrame(updateScroll); } }

function initMotion() {
  if (REDUCED) return;
  window.addEventListener('scroll', queueScroll, { passive: true });
  window.addEventListener('resize', queueScroll);
  // droplets lean slightly toward the mouse
  const hero = document.getElementById('hero');
  if (hero && window.matchMedia('(pointer: fine)').matches) {
    hero.addEventListener('mousemove', e => {
      const r = hero.getBoundingClientRect();
      hero.style.setProperty('--mx', ((e.clientX - r.left) / r.width - .5).toFixed(3));
      hero.style.setProperty('--my', ((e.clientY - r.top) / r.height - .5).toFixed(3));
    });
    hero.addEventListener('mouseleave', () => { hero.style.setProperty('--mx', 0); hero.style.setProperty('--my', 0); });
  }
  updateScroll();
}

// ── Init ──
// ── Reveal on scroll (Apple-style): content rises and fades in as it enters, in a quick stagger ──
const RV_SEL = [
  '.section .h1', '.lede', '.results-sub', '.results-controls', '.coverage', '.confidence', '.results-foot',
  '.quiz-top', '.quiz-step .quiz-q', '.quiz-step .quiz-hint', '.quiz-step .option', '.quiz-step .chip',
  '.quiz-step .quiz-help', '.quiz-step .step-next',
  '.product', '.conflict', '.all-clear', '.coverage-chip', '.panel-intro', '.view-note',
  '.checker .h3', '.checker .chip-row', '.checker .search', '.checker .check', '.check-btn', '.paste-toggle',
  '.check-summary', '.report', '.paste-box',
  '.catalog-head > *', '.filter-group', '.card', '.catalog-toolbar', '.catalog-search',
  '.ing-head > *', '.ing-block > .h2', '.ing-note', '.ing-card', '.ing-common li', '.ing-further li', '.ing-fine'
].join(',');
let rvObserver = null;
function rvScan(root) {
  if (!rvObserver) return;
  (root || document).querySelectorAll(RV_SEL).forEach(el => {
    if (el.classList.contains('rv')) return;
    // stagger by position among siblings, so a grid of cards ripples in
    let i = 0, s = el.previousElementSibling;
    while (s && i < 8) { if (s.classList.contains('rv') || s.matches(RV_SEL)) i++; s = s.previousElementSibling; }
    el.style.setProperty('--i', i);
    el.classList.add('rv');
    rvObserver.observe(el);
  });
}
function replayReveal(root) {
  if (!rvObserver || !root) return;
  rvScan(root);
  root.querySelectorAll('.rv').forEach(el => { el.classList.remove('in'); rvObserver.observe(el); });
}
function initReveal() {
  if (REDUCED || !('IntersectionObserver' in window)) return;
  document.documentElement.classList.add('rv-on');
  rvObserver = new IntersectionObserver(entries => entries.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); rvObserver.unobserve(e.target); }
  }), { rootMargin: '0px 0px -6% 0px' });
  rvScan(document);
  // results, product cards and checker reports are drawn later: pick them up as they appear
  let queued = false;
  new MutationObserver(() => {
    if (queued) return; queued = true;
    requestAnimationFrame(() => { queued = false; rvScan(document); });
  }).observe(document.getElementById('main'), { childList: true, subtree: true });
}

document.addEventListener('DOMContentLoaded', () => {
  document.body.dataset.page = 'home';
  updateProgress(1);
  renderHome();
  initHeroTypewriter();
  initMotion();
  initReveal();
});
