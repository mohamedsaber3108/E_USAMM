// Admin Arabic gate (AR1). Report mode by default; "fail" mode exists but is off until AR13.
//
// ADMIN_I18N_GATE=report (default): prints a per-file table, writes adminGate.report.json, exits 0
//   unless a per-file count went UP against the baseline (no new debt, even in report mode).
// ADMIN_I18N_GATE=fail: also exits 1 when any G1 to G4 debt remains.
//
// Checks (from the audit): G1 static t('key') missing in en.json or ar.json; G2 dynamic keys
// t(`...${x}`) or t(variable); G3 `isAr ?` / language === 'ar' ? branches; G4 hard-coded JSX text
// or text props; G5 (global) Arabic value equal to English or without Arabic letters;
// G6 help key per route: not measured yet (the adminHelp registry arrives in AR2).
// shortcut: regex scan, not an AST; counts are a stable proxy, not exact. Upgrade when AR13 flips.
//
// Env: ADMIN_GATE_SRC (src folder), ADMIN_GATE_BASELINE, ADMIN_GATE_OUT (report path),
// ADMIN_GATE_WRITE_BASELINE=1 (rewrite the baseline from the current counts).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = path.resolve(process.env.ADMIN_GATE_SRC || path.join(here, '..', 'src'));
const baselinePath = path.resolve(
  process.env.ADMIN_GATE_BASELINE || path.join(src, 'i18n', 'adminGate.baseline.json'),
);
const outPath = path.resolve(process.env.ADMIN_GATE_OUT || path.join(here, '..', 'adminGate.report.json'));
const mode = process.env.ADMIN_I18N_GATE === 'fail' ? 'fail' : 'report';
const CHECKS = ['G1', 'G2', 'G3', 'G4'];
const PLURAL = ['_zero', '_one', '_two', '_few', '_many', '_other'];

const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const en = readJson(path.join(src, 'i18n', 'en.json'));
const ar = readJson(path.join(src, 'i18n', 'ar.json'));

// Side files (AR2): src/i18n/modules/<item>.en.json and .ar.json, one level, no subfolders.
// They are merged into the trees so G1 sees their keys. G7 (side files only) counts every English
// leaf with no Arabic leaf, and every Arabic leaf equal to English or without Arabic letters.
const modulesDir = path.join(src, 'i18n', 'modules');
const sideNames = fs.existsSync(modulesDir)
  ? fs.readdirSync(modulesDir).filter((n) => /\.(en|ar)\.json$/.test(n)).sort()
  : [];
const sideIssues = [];
const sideEn = {};
const sideAr = {};
for (const n of sideNames) {
  const item = n.replace(/\.(en|ar)\.json$/, '');
  const lang = n.endsWith('.en.json') ? 'en' : 'ar';
  const tree = readJson(path.join(modulesDir, n));
  (lang === 'en' ? sideEn : sideAr)[item] = tree;
  Object.assign(lang === 'en' ? en : ar, tree);
}
function sideLeaves(tree, prefix = '', out = {}) {
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object') sideLeaves(v, key, out);
    else if (typeof v === 'string') out[key] = v;
  }
  return out;
}
for (const item of new Set([...Object.keys(sideEn), ...Object.keys(sideAr)])) {
  if (!sideEn[item] || !sideAr[item]) {
    sideIssues.push(`${item}: missing ${sideEn[item] ? 'ar' : 'en'} side file`);
    continue;
  }
  const e = sideLeaves(sideEn[item]);
  const a = sideLeaves(sideAr[item]);
  for (const [k, v] of Object.entries(e)) {
    if (!(k in a)) sideIssues.push(`${item}: ${k} has no Arabic`);
    else if (a[k] === v || !/[\u0600-\u06FF]/.test(a[k])) sideIssues.push(`${item}: ${k} Arabic is not Arabic text`);
  }
}

function has(tree, key) {
  let node = tree;
  for (const part of key.split('.')) {
    if (node === null || typeof node !== 'object' || !(part in node)) return false;
    node = node[part];
  }
  return true;
}
const present = (tree, key) => has(tree, key) || PLURAL.some((s) => has(tree, key + s));

function walk(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

const isSource = (p) => /\.(ts|tsx)$/.test(p) && !/\.test\.(ts|tsx)$/.test(p);
const adminFiles = [
  ...walk(path.join(src, 'components', 'admin')),
  ...walk(path.join(src, 'components', 'admin-pricing')),
  ...walk(path.join(src, 'admin', 'packages')),
  ...(fs.existsSync(path.join(src, 'pages'))
    ? fs
        .readdirSync(path.join(src, 'pages'))
        .filter((n) => /^Admin.*\.tsx$/.test(n))
        .map((n) => path.join(src, 'pages', n))
    : []),
]
  .filter(isSource)
  .sort();

const STATIC = /(?<![\w$.])t\(\s*(['"`])([A-Za-z][\w-]*(?:\.[\w-]+)+)\1/g;
const DYNAMIC = /(?<![\w$.])t\(\s*(?:`[^`]*\$\{|[A-Za-z_$][\w$.]*\s*[,)])/g;
const ISAR = /\bisAr\s*\?|\blanguage\s*===?\s*['"]ar['"]\s*\?|\bi18n\.language\s*===?\s*['"]ar['"]\s*\?/g;
const JSX_TEXT = />\s*([A-Za-z][A-Za-z0-9 ,.'!?:-]{2,}?)\s*</g;
const TEXT_PROP = /\b(?:placeholder|title|aria-label|alt|label|description|subtitle|tooltip)=\s*"[A-Za-z][^"]*"/g;

const files = {};
for (const f of adminFiles) {
  const text = fs.readFileSync(f, 'utf8');
  let g1 = 0;
  for (const m of text.matchAll(STATIC)) {
    if (!present(en, m[2]) || !present(ar, m[2])) g1++;
  }
  const g4 = [...text.matchAll(JSX_TEXT)].filter((m) => !/^(?:true|false|null|undefined)$/.test(m[1])).length
    + [...text.matchAll(TEXT_PROP)].length;
  files[path.relative(src, f).split(path.sep).join('/')] = {
    G1: g1,
    G2: [...text.matchAll(DYNAMIC)].length,
    G3: [...text.matchAll(ISAR)].length,
    G4: g4,
  };
}

// G5 (global, report only): Arabic value equals English, or has no Arabic letters.
function leaves(tree, prefix = '', out = {}) {
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object') leaves(v, key, out);
    else if (typeof v === 'string') out[key] = v;
  }
  return out;
}
const enLeaves = leaves(en.admin || {}, 'admin');
const arLeaves = leaves(ar.admin || {}, 'admin');
let g5 = 0;
for (const [k, v] of Object.entries(arLeaves)) {
  if (enLeaves[k] === v || !/[\u0600-\u06FF]/.test(v)) g5++;
}

const totals = { G1: 0, G2: 0, G3: 0, G4: 0 };
for (const c of Object.values(files)) for (const k of CHECKS) totals[k] += c[k];
totals.G5 = g5;
totals.G6 = null;
totals.G7 = sideIssues.length;

const report = { mode, fileCount: adminFiles.length, totals, files, sideFileIssues: sideIssues };
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(report, null, 2) + '\n');

if (process.env.ADMIN_GATE_WRITE_BASELINE === '1') {
  fs.mkdirSync(path.dirname(baselinePath), { recursive: true });
  fs.writeFileSync(baselinePath, JSON.stringify({ files }, null, 2) + '\n');
}

const baseline = fs.existsSync(baselinePath) ? readJson(baselinePath).files || {} : {};
const increases = [];
for (const [f, c] of Object.entries(files)) {
  const b = baseline[f] || { G1: 0, G2: 0, G3: 0, G4: 0 };
  for (const k of CHECKS) if (c[k] > (b[k] ?? 0)) increases.push(`${f} ${k}: ${b[k] ?? 0} -> ${c[k]}`);
}

console.log(`admin i18n gate (${mode}) - ${adminFiles.length} files`);
console.log('file | G1 | G2 | G3 | G4');
for (const [f, c] of Object.entries(files)) console.log(`${f} | ${c.G1} | ${c.G2} | ${c.G3} | ${c.G4}`);
console.log(`TOTAL | ${totals.G1} | ${totals.G2} | ${totals.G3} | ${totals.G4} | G5=${g5} | G6=not measured | G7=${sideIssues.length}`);

if (sideIssues.length) {
  // Side files are new, so there is no baseline: any issue fails, even in report mode.
  console.error('SIDE FILE ISSUES (G7):');
  for (const i of sideIssues) console.error(`  ${i}`);
  process.exit(1);
}
if (increases.length) {
  console.error('NEW DEBT (count went up against the baseline):');
  for (const i of increases) console.error(`  ${i}`);
  process.exit(1);
}
if (mode === 'fail' && CHECKS.some((k) => totals[k] > 0)) {
  console.error('FAIL mode: admin i18n debt remains.');
  process.exit(1);
}
process.exit(0);
