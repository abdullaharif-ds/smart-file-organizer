'use strict';
/* Virtual File Organizer - a browser simulation of organizer.py.
   The planning logic below mirrors the Python version step for step. */

const DEFAULT_CATEGORY = 'Others', DUP_DIR = '_Duplicates';
const DEFAULT_RULES = {
  Images: ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.heic'],
  Documents: ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx', '.ppt', '.pptx'],
  Videos: ['.mp4', '.mkv', '.mov', '.avi', '.wmv', '.webm'],
  Audio: ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'],
  Archives: ['.zip', '.rar', '.7z', '.tar', '.gz'],
  Code_and_Data: ['.py', '.ipynb', '.js', '.html', '.css', '.cpp', '.c', '.java', '.csv', '.json', '.xml', '.sql']
};

// [name, content, modified date, folder]. Equal content = byte-identical files.
const SEED = [
  ['invoice_march.pdf', 'inv-march', '2026-03-09'], ['report.pdf', 'report-v2', '2026-04-02'],
  ['resume_final.docx', 'resume', '2026-01-21'], ['lecture_notes.docx', 'lecture', '2026-02-11'],
  ['photo_beach.jpg', 'beach', '2025-12-28'], ['photo_beach_copy.jpg', 'beach', '2025-12-28'],
  ['screenshot_2026.png', 'shot', '2026-05-17'], ['logo.svg', 'logo', '2026-05-03'],
  ['trailer.mp4', 'trailer', '2026-06-08'], ['demo_clip.mp4', 'demo', '2026-06-12'],
  ['podcast_ep12.mp3', 'pod', '2026-02-26'], ['project_backup.zip', 'zip', '2026-03-30'],
  ['dataset.csv', 'csv', '2026-04-14'], ['train_model.py', 'py', '2026-04-15'],
  ['analysis.ipynb', 'nb', '2026-04-16'], ['installer.exe', 'exe', '2026-01-05'],
  ['budget.xlsx', 'budget', '2026-03-01'], ['slides.pptx', 'slides', '2026-05-22'],
  ['report.pdf', 'report-v1', '2026-04-01', 'Documents']   // already organized earlier -> name collision
];

const $ = s => document.querySelector(s);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const byName = (a, b) => a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1;
const pathOf = f => f.dir ? `${f.dir}/${f.name}` : f.name;
const split = n => { const i = n.lastIndexOf('.'); return i > 0 ? [n.slice(0, i), n.slice(i)] : [n, '']; };
const extOf = n => split(n)[1].toLowerCase();

let rules, files, history, stats, previews = new Map(), lastMoved = null, busy = false;

async function sha256(text) {
  try {
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
  } catch {                       // insecure context fallback (e.g. file://)
    let h = 2166136261;
    for (const c of text) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16).padStart(8, '0').repeat(8);
  }
}

async function makeFile(name, content, date, dir = '') {
  return { name, dir, content, hash: await sha256(content), mtime: new Date(date + 'T12:00:00') };
}

async function reset() {
  rules = JSON.parse(JSON.stringify(DEFAULT_RULES));
  files = await Promise.all(SEED.map(s => makeFile(s[0], s[1], s[2], s[3] || '')));
  history = []; previews.clear(); lastMoved = null;
  stats = { scanned: 0, moved: 0, dups: 0, skipped: 0, errors: 0 };
  $('#term').innerHTML = '';
  log('dim', '# Virtual ~/Downloads ready. Try a dry run first.');
  render();
}

/* ---------- planning (mirrors Organizer.process) ---------- */
const categoryOf = name => {
  const e = extOf(name);
  for (const [cat, list] of Object.entries(rules)) if (list.includes(e)) return cat;
  return DEFAULT_CATEGORY;
};

function unique(dir, name, taken) {
  const [stem, ext] = split(name);
  const full = n => dir ? `${dir}/${n}` : n;
  let cand = name, i = 0;
  while (taken.has(full(cand))) cand = `${stem} (${++i})${ext}`;
  return cand;
}

function makePlan() {
  const byDate = $('#opt-date').checked, skipDup = $('#opt-skip').checked;
  const taken = new Set(files.map(pathOf)), index = {}, steps = [];
  const hashes = cat => index[cat] ??= new Map(
    files.filter(f => f.dir === cat || f.dir.startsWith(cat + '/')).map(f => [f.hash, pathOf(f)]));
  const loose = files.filter(f => f.dir === '').sort(byName);

  for (const f of loose) {
    if (f.name.startsWith('.')) { steps.push({ f, kind: 'SKIP', note: 'hidden file' }); continue; }
    const cat = categoryOf(f.name), seen = hashes(cat);
    if (seen.has(f.hash)) {
      const original = seen.get(f.hash);
      if (skipDup) { steps.push({ f, kind: 'SKIP', note: `duplicate of ${original}` }); continue; }
      const name = unique(DUP_DIR, f.name, taken);
      taken.add(`${DUP_DIR}/${name}`);
      steps.push({ f, kind: 'DUPLICATE', dir: DUP_DIR, name, note: `identical to ${original}` });
      continue;
    }
    let dir = cat;
    if (byDate) dir += `/${f.mtime.getFullYear()}/${String(f.mtime.getMonth() + 1).padStart(2, '0')}`;
    const name = unique(dir, f.name, taken), renamed = name !== f.name;
    taken.add(`${dir}/${name}`);
    seen.set(f.hash, `${dir}/${name}`);
    steps.push({ f, kind: renamed ? 'RENAME' : 'MOVE', dir, name, note: renamed ? 'name already taken' : '' });
  }
  return steps;
}

const target = s => s.dir ? `${s.dir}/${s.name}` : s.note;
const flags = dry => ['--path ~/Downloads', dry && '--dry-run', $('#opt-date').checked && '--by-date',
  $('#opt-skip').checked && '--skip-duplicates'].filter(Boolean).join(' ');

function tally(steps) {
  stats = { scanned: steps.length, moved: 0, dups: 0, skipped: 0, errors: 0 };
  for (const s of steps) {
    if (s.kind === 'DUPLICATE') stats.dups++;
    else if (s.kind === 'SKIP') stats.skipped++;
    else stats.moved++;
  }
}

function summary(dry) {
  log('SUMMARY', `\n[SUMMARY]${dry ? '  (dry run - no files were changed)' : ''}\n` +
    `  Total Scanned       : ${stats.scanned}\n  Moved               : ${stats.moved}\n` +
    `  Duplicates Isolated : ${stats.dups}\n  Skipped             : ${stats.skipped}\n  Errors              : ${stats.errors}`);
}

/* ---------- actions ---------- */
async function dryRun() {
  if (busy) return;
  const steps = makePlan();
  previews = new Map(steps.map(s => [s.f, s]));
  tally(steps);
  log('dim', `$ python organizer.py ${flags(true)}`);
  if (!steps.length) log('dim', 'Nothing to organize.');
  for (const s of steps) log(s.kind, `${('[' + s.kind + ']').padEnd(12)} ${s.f.name} -> ${target(s)}`);
  summary(true); render();
}

async function runOrganizer() {
  if (busy) return;
  busy = true; setBusy(); previews.clear();
  const steps = makePlan(); tally(steps);
  log('dim', `$ python organizer.py ${flags(false)}`);
  if (!steps.length) log('dim', 'Nothing to organize.');
  for (const s of steps) {
    await sleep(170);
    const origin = s.f.name;
    if (s.kind !== 'SKIP') {
      const from = pathOf(s.f);
      s.f.dir = s.dir; s.f.name = s.name; lastMoved = s.f;
      history.push({ source: from, destination: pathOf(s.f), timestamp: new Date().toISOString().slice(0, 19) });
    }
    const extra = s.note && s.kind !== 'SKIP' && s.kind !== 'MOVE' ? `  (${s.note})` : '';
    log(s.kind, `${('[' + s.kind + ']').padEnd(12)} ${origin} -> ${target(s)}${extra}`);
    render();
  }
  await sleep(150); lastMoved = null; summary(false); render();
  busy = false; setBusy();
}

async function undoLast() {
  if (busy) return;
  log('dim', '$ python organizer.py --path ~/Downloads --undo');
  if (!history.length) { log('SKIP', '[UNDO] Nothing to undo - no history found.'); return; }
  busy = true; setBusy(); previews.clear();
  const taken = new Set(files.map(pathOf));
  let restored = 0;
  for (const rec of [...history].reverse()) {
    await sleep(120);
    const f = files.find(x => pathOf(x) === rec.destination);
    if (!f) continue;
    taken.delete(rec.destination);
    const slash = rec.source.lastIndexOf('/');
    const dir = slash < 0 ? '' : rec.source.slice(0, slash);
    const name = unique(dir, rec.source.slice(slash + 1), taken);
    taken.add(dir ? `${dir}/${name}` : name);
    log('UNDO', `${'[UNDO]'.padEnd(12)} ${rec.destination} -> ${dir ? dir + '/' : ''}${name}`);
    f.dir = dir; f.name = name; lastMoved = f; restored++;
    render();
  }
  history = []; lastMoved = null; stats = { scanned: 0, moved: 0, dups: 0, skipped: 0, errors: 0 };
  log('SUMMARY', `\n[SUMMARY]  Restored: ${restored}   Could not restore: 0`);
  busy = false; setBusy(); render();
}

/* ---------- rendering ---------- */
function setBusy() { document.querySelectorAll('.toolbar .btn, .forge .btn').forEach(b => b.disabled = busy); }

function row(f) {
  const p = previews.get(f);
  const badge = p ? `<span class="badge k-${p.kind}">${p.kind === 'SKIP' ? 'skip' : esc(p.dir)}</span>` : '';
  return `<div class="file${f === lastMoved ? ' just' : ''}"><span class="fname">${esc(f.name)}</span>${badge}<span class="hash">${f.hash.slice(0, 8)}</span></div>`;
}

function render() {
  const dirs = {};
  for (const f of files) (dirs[f.dir] ??= []).push(f);
  let html = Object.keys(dirs).filter(Boolean).sort()
    .map(d => `<div class="dir"><div class="dirname">${esc(d)}/</div>${dirs[d].sort(byName).map(row).join('')}</div>`).join('');
  html += (dirs[''] || []).sort(byName).map(row).join('');
  $('#tree').innerHTML = html || '<p class="muted">Folder is empty.</p>';
  $('#s-scanned').textContent = stats.scanned; $('#s-moved').textContent = stats.moved;
  $('#s-dups').textContent = stats.dups; $('#s-skipped').textContent = stats.skipped;
  $('#s-errors').textContent = stats.errors;
  $('#manifest').textContent = JSON.stringify({ version: 1, moves: history }, null, 2);
  $('#rules').innerHTML = Object.entries(rules).filter(([, l]) => l.length)
    .map(([c, l]) => `<span class="chip" title="${esc(l.join(' '))}"><b>${esc(c)}</b> ${l.length}</span>`).join('');
}

function log(kind, text) {
  const t = $('#term'), d = document.createElement('div');
  d.className = 't-' + kind; d.textContent = text;
  t.appendChild(d); t.scrollTop = t.scrollHeight;
}

/* ---------- custom files & rules ---------- */
function say(msg) { $('#form-msg').textContent = msg; }

$('#form-file').addEventListener('submit', async e => {
  e.preventDefault();
  const name = $('#in-file').value.trim();
  if (!name || /[\\/]/.test(name)) return say('Use a plain file name such as notes.sql (no slashes).');
  if (files.some(f => f.dir === '' && f.name === name)) return say(`${name} already exists in ~/Downloads.`);
  files.push(await makeFile(name, 'custom-' + Math.random(), new Date().toISOString().slice(0, 10)));
  previews.clear(); say(`Added ${name}. It will go to ${categoryOf(name)}/.`);
  $('#in-file').value = ''; log('dim', `$ touch ~/Downloads/${name}`); render();
});

$('#form-rule').addEventListener('submit', e => {
  e.preventDefault();
  let ext = $('#in-ext').value.trim().toLowerCase(); const cat = $('#in-cat').value.trim();
  if (!ext || !cat || /[\\/]/.test(cat)) return say('Enter an extension like .psd and a folder name like Images.');
  if (!ext.startsWith('.')) ext = '.' + ext;
  for (const k in rules) rules[k] = rules[k].filter(x => x !== ext);
  (rules[cat] ??= []).push(ext);
  previews.clear(); say(`Rule saved: ${ext} files now go to ${cat}/.`);
  log('dim', `# config: ${ext} -> ${cat}`); $('#in-ext').value = ''; $('#in-cat').value = ''; render();
});

/* ---------- tabs & source viewer ---------- */
const sources = {};
const PY_KW = 'import|from|def|class|return|if|elif|else|for|while|in|not|and|or|is|None|True|False|try|except|finally|with|as|yield|raise|pass|lambda|continue|break|self';
const RE_PY = new RegExp('(#.*$)|("""[\\s\\S]*?"""|f?"(?:\\\\.|[^"\\\\\\n])*"|f?\'(?:\\\\.|[^\'\\\\\\n])*\')|\\b(' + PY_KW + ')\\b|\\b(\\d+(?:\\.\\d+)?)\\b', 'gm');
const RE_JSON = /("(?:\\.|[^"\\\n])*")(\s*:)?|\b(true|false|null)\b|(-?\b\d+(?:\.\d+)?\b)/g;

function highlight(src, lang) {
  const re = lang === 'json' ? RE_JSON : RE_PY;
  re.lastIndex = 0;
  let out = '', last = 0, m;
  while ((m = re.exec(src))) {
    out += esc(src.slice(last, m.index));
    const t = esc(m[0]);
    if (lang === 'json') {
      out += m[1] ? (m[2] ? `<span class="k">${esc(m[1])}</span>${esc(m[2])}` : `<span class="s">${t}</span>`)
        : m[3] ? `<span class="k">${t}</span>` : `<span class="n">${t}</span>`;
    } else {
      out += m[1] ? `<span class="c">${t}</span>` : m[2] ? `<span class="s">${t}</span>`
        : m[3] ? `<span class="k">${t}</span>` : `<span class="n">${t}</span>`;
    }
    last = re.lastIndex;
  }
  return out + esc(src.slice(last));
}

let activeSrc = '';
async function showTab(tab) {
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  const isSrc = tab.includes('.');
  $('#pane-term').hidden = tab !== 'term';
  $('#pane-manifest').hidden = tab !== 'manifest';
  $('#pane-src').hidden = !isSrc;
  if (!isSrc) return;
  activeSrc = tab; $('#src-name').textContent = tab;
  if (!(tab in sources)) {
    $('#src').textContent = 'Loading...';
    try {
      const r = await fetch(tab); if (!r.ok) throw new Error(r.status);
      sources[tab] = await r.text();
    } catch { sources[tab] = null; }
  }
  if (activeSrc !== tab) return;
  if (sources[tab] === null) $('#src').textContent = 'Could not load this file. Serve the site over http(s), e.g. GitHub Pages or "python -m http.server".';
  else $('#src').innerHTML = highlight(sources[tab], tab.endsWith('.json') ? 'json' : 'py');
}

$('#btn-copy').addEventListener('click', async () => {
  const text = sources[activeSrc]; if (!text) return;
  try { await navigator.clipboard.writeText(text); }
  catch { const ta = document.createElement('textarea'); ta.value = text; document.body.append(ta); ta.select(); document.execCommand('copy'); ta.remove(); }
  $('#btn-copy').textContent = 'Copied!'; setTimeout(() => $('#btn-copy').textContent = 'Copy', 1500);
});
document.querySelectorAll('.tab').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));

/* ---------- wiring & splash ---------- */
$('#btn-dry').addEventListener('click', dryRun);
$('#btn-run').addEventListener('click', runOrganizer);
$('#btn-undo').addEventListener('click', undoLast);
$('#btn-reset').addEventListener('click', () => { if (!busy) reset(); });
['#opt-date', '#opt-skip'].forEach(s => $(s).addEventListener('change', () => { previews.clear(); render(); }));

(async function init() {
  await reset();
  const steps = document.querySelectorAll('#splash-steps li');
  [0, 900, 1900].forEach((t, i) => setTimeout(() => steps[i].classList.add('on'), t));
  setTimeout(() => { $('#app').hidden = false; $('#splash').classList.add('hide'); }, 2500);
  setTimeout(() => $('#splash').remove(), 3000);
})();
