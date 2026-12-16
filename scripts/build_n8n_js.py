"""JavaScript code of the n8n Code nodes (used by scripts/build_n8n.py).

Every formula and constant is ported line by line from scripts/s2_code.py (Evidence Scout) and scripts/s3_code.py
(Field Decision Agent), so the n8n tools return the same numbers as the Python tools. scripts/build_n8n_check.py runs
these exact strings in Node.js against the Python functions.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCATIONS = json.loads((ROOT / "data" / "s3_locations.json").read_text())
PLACES_JS = ", ".join(f'"{d["place"]}": {{lat: {d["lat"]}, lon: {d["lon"]}, elevation_m: {d["elevation_m"]}}}'
                      for d in LOCATIONS)

# ===================================================================================== CS1 · Evidence Scout tools
CS1_BUILD_REQUEST = r'''// Build the OpenAlex request for one tool call (search_papers or read_abstract).
// Same rules as search_papers / read_abstract in scripts/s2_code.py.
const a = $input.first().json;
const OPENALEX = 'https://api.openalex.org/works';
const CC_LICENCES = 'cc-by|cc-by-sa|cc-by-nc|cc-by-nc-sa|cc-by-nd|cc-by-nc-nd|cc0';
const asYear = v => { const y = parseInt(String(v ?? '').slice(0, 4), 10); return Number.isFinite(y) && y > 1000 ? y : null; };

if (a.tool === 'search_papers') {
  const query = String(a.query ?? '').trim();
  if (!query) return [{ json: { ok: false, tool: a.tool, error: 'give search words in query' } }];
  const n = Math.max(1, Math.min(parseInt(a.n, 10) || 5, 8));          // 1-8 results, default 5
  const fy = asYear(a.from_year), ty = asYear(a.to_year);
  let filter = `has_abstract:true,best_oa_location.license:${CC_LICENCES}`; // Creative Commons open access only
  if (fy) filter += `,from_publication_date:${fy}-01-01`;
  if (ty) filter += `,to_publication_date:${ty}-12-31`;
  const select = 'id,title,publication_year,doi,cited_by_count,primary_location,best_oa_location,abstract_inverted_index';
  const url = `${OPENALEX}?search=${encodeURIComponent(query)}&filter=${encodeURIComponent(filter)}&per-page=${n}&select=${select}`;
  return [{ json: { ok: true, tool: a.tool, query, n, from_year: fy, to_year: ty, url } }];
}
if (a.tool === 'read_abstract') {
  const m = String(a.work_id ?? '').match(/W\d+/);
  if (!m) return [{ json: { ok: false, tool: a.tool,
    error: `'${a.work_id}' is not an OpenAlex work ID (they look like W2921169853)` } }];
  return [{ json: { ok: true, tool: a.tool, work_id: m[0], url: `${OPENALEX}/${m[0]}` } }];
}
return [{ json: { ok: false, tool: a.tool, error: `unknown tool '${a.tool}'. Available: search_papers, read_abstract` } }];
'''

CS1_SLIM = r'''// Turn the OpenAlex answer into what the model sees (same fields as _slim / read_abstract in s2_code.py).
const req = $('Build OpenAlex request').first().json;
const data = $input.first().json;
const ABSTRACT_CHARS = 1800;                       // long abstracts are cut here to keep the context small

function rebuildAbstract(inv) {                    // {"Biochar": [0], "increased": [1, 9], ...} -> running text
  if (!inv) return '';
  const pos = [];
  for (const [word, where] of Object.entries(inv)) for (const p of where) pos.push([p, word]);
  pos.sort((x, y) => x[0] - y[0]);
  return pos.map(p => p[1]).join(' ').replace(/^(abstract|summary)[:.\s]+/i, '').trim();
}
function slim(w) {
  return { id: String(w.id || '').split('/').pop(), title: String(w.title || '').split(/\s+/).join(' ').trim(),
           year: w.publication_year ?? null, doi: String(w.doi || '').replace('https://doi.org/', ''),
           venue: ((w.primary_location || {}).source || {}).display_name ?? null, cited_by: w.cited_by_count ?? null,
           licence: (w.best_oa_location || {}).license ?? null, abstract: rebuildAbstract(w.abstract_inverted_index) };
}

if (req.tool === 'search_papers') {
  if (!Array.isArray(data.results)) return [{ json: { error: `search_papers failed: ${JSON.stringify(data).slice(0, 200)}` } }];
  const works = data.results.map(slim).map(({ abstract, ...meta }) => meta);   // no abstracts in a search result
  if (!works.length) return [{ json: { results: [], note: 'no Creative Commons open-access works with an abstract matched' } }];
  return works.map(w => ({ json: w }));            // one item per work = the list the Python tool returns
}
// read_abstract
if (!data.id) return [{ json: { error: `work ${req.work_id} not found` } }];
const w = slim(data);
if (!String(w.licence || '').startsWith('cc'))
  return [{ json: { error: `${w.id} has no Creative Commons licence; its abstract is not used in this course` } }];
let ab = w.abstract || '';
if (ab.length > ABSTRACT_CHARS) ab = ab.slice(0, ABSTRACT_CHARS).replace(/\s+\S*$/, '') + ' …';
return [{ json: { id: w.id, title: w.title, year: w.year, abstract: ab } }];
'''

CS1_ERROR = r'''// The request was not valid: send the error back to the model instead of calling OpenAlex.
const r = $input.first().json;
return [{ json: { error: r.error } }];
'''

CS1_CITATION_CHECK = r'''// Citation check: every [W...] ID cited in the answer must be a work the agent actually read.
// Same logic as cited_ids / check_citations in scripts/s2_code.py; read IDs come from the intermediate steps.
const out = $input.first().json;
const answer = String(out.output ?? '');
const steps = out.intermediateSteps || [];
const read = [], seen = [], calls = [];
const parse = s => { try { return typeof s === 'string' ? JSON.parse(s) : s; } catch (e) { return null; } };
for (const st of steps) {
  const tool = (st.action || {}).tool, obs = parse(st.observation);
  calls.push({ tool, input: (st.action || {}).toolInput });
  const items = Array.isArray(obs) ? obs : obs ? [obs] : [];
  if (tool === 'read_abstract') {
    for (const it of items) if (it && it.id && !it.error && !read.includes(it.id)) read.push(it.id);
  } else if (tool === 'search_papers') {
    for (const it of items) if (it && it.id && !seen.includes(it.id)) seen.push(it.id);
  }
}
const cited = [...new Set(answer.match(/W\d{5,}/g) || [])];
const rows = cited.map(id => ({ cited_id: id,
  status: read.includes(id) ? 'read' : seen.includes(id) ? 'seen in search, NOT read' : 'never retrieved (invented?)' }));
for (const o of answer.match(/\b[A-Z][A-Za-z\-]+ et al\.?,? \(?(?:19|20)\d\d/g) || [])
  rows.push({ cited_id: o, status: 'author-year citation, not checkable' });
const bad = rows.filter(r => r.status !== 'read');
const lines = [`Citation check (n8n Code node): ${calls.length} tool calls, ${read.length} abstracts read, ` +
               `${cited.length} works cited, ${bad.length} problem(s).`];
for (const r of rows) lines.push(`- ${r.cited_id}: ${r.status}`);
if (!cited.length) lines.push('- the answer cites no [W...] ID, so none of its claims can be traced to a paper');
return [{ json: { output: answer + '\n\n---\n' + lines.join('\n'), answer, citation_check: rows,
                  read_ids: read, seen_ids: seen, tool_calls: calls } }];
'''

# ===================================================================================== CS2 · Field Decision Agent tools
CS2_PREPARE = r'''// Prepare the NASA POWER request for one weather tool call (get_weather, leaf_blight_risk, crop_water_balance).
// Places, aliases and soils are those of scripts/s3_code.py and data/s3_locations.json.
const PLACES = {__PLACES__};
const ALIASES = {dharwar: 'Dharwad', hubli: 'Dharwad', hubballi: 'Dharwad', davangere: 'Davanagere',
                 belgaum: 'Belagavi', belgavi: 'Belagavi'};
const SOILS = ['red sandy loam', 'red loam', 'black clay'];
const DEFAULT_TODAY = '2025-08-19';   // the story date; the Python agent fills a missing date with "today" the same way
const POWER_VARS = 'T2M,T2M_MAX,T2M_MIN,RH2M,PRECTOTCORR,WS2M,ALLSKY_SFC_SW_DWN';

function findPlace(name) {
  if (!name) return null;
  const s = String(name).trim().toLowerCase();
  for (const p of Object.keys(PLACES)) if (s.includes(p.toLowerCase())) return p;
  for (const [a, p] of Object.entries(ALIASES)) if (s.includes(a)) return p;
  return null;
}
function iso(y, m, d) { return `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`; }
function toDate(s) {                       // '2025-08-19', '19 Aug 2025', '1 July 2025' -> 'YYYY-MM-DD' or null
  if (s === null || s === undefined || s === '') return null;
  const t = String(s).trim();
  let m = t.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);
  if (m) return iso(+m[1], +m[2], +m[3]);
  const d = new Date(t);
  return isNaN(d) ? null : iso(d.getFullYear(), d.getMonth() + 1, d.getDate());
}
function findSoil(s) {
  s = String(s || '').toLowerCase();
  if (s.includes('black') || s.includes('clay')) return 'black clay';
  if (s.includes('sand')) return 'red sandy loam';
  if (s.includes('red') || s.includes('loam')) return 'red loam';
  return null;
}
function addDays(d, n) { const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); }
function daysBetween(a, b) { return Math.round((new Date(b + 'T00:00:00Z') - new Date(a + 'T00:00:00Z')) / 864e5); }

const a = $input.first().json;
const tool = a.tool;
const fail = obj => [{ json: { ok: false, tool, result: obj } }];
let place = findPlace(a.place), start, end, args = {};

if (tool === 'get_weather') {
  const s = toDate(a.start), e = toDate(a.end);
  if (!place) return fail({ error: `place '${a.place}' is not covered`, covered_places: Object.keys(PLACES) });
  if (!s || !e || s > e) return fail({ error: 'give start and end as YYYY-MM-DD, start before end' });
  [start, end, args] = [s, e, { start: s, end: e }];
} else if (tool === 'leaf_blight_risk') {
  const d = toDate(a.date) || DEFAULT_TODAY;
  if (!place) return fail({ error: `place '${a.place}' is not covered`, covered_places: Object.keys(PLACES) });
  const seen = ['true', '1', 'yes'].includes(String(a.symptoms_seen).toLowerCase());
  [start, end, args] = [addDays(d, -18), addDays(d, 7), { date: d, symptoms_seen: seen }];   // 19-day window + 7 days ahead
} else if (tool === 'crop_water_balance') {
  const sow = toDate(a.sowing_date), d = toDate(a.date) || DEFAULT_TODAY, soil = findSoil(a.soil);
  const missing = [['place', place], ['sowing_date', sow], ['soil', soil]].filter(x => !x[1]).map(x => x[0]);
  if (missing.length) return fail({ error: 'missing or unknown: ' + missing.join(', '),
    ask_farmer: 'Ask the farmer for: ' + missing.join(', ') +
      (missing.includes('place') ? ` (covered places: ${Object.keys(PLACES).join(', ')})` : '') +
      (missing.includes('soil') ? ` (soils: ${SOILS.join(', ')})` : '') });
  const das = daysBetween(sow, d) + 1;
  if (das < 1 || das > 125) return fail({ error: `date is ${das} days after sowing; the maize model covers days 1-125` });
  [start, end, args] = [sow, addDays(d, 7), { sowing_date: sow, date: d, soil }];   // sowing to 7 days ahead
} else {
  return fail({ error: `unknown tool ${tool}` });
}
const P = PLACES[place];
const url = 'https://power.larc.nasa.gov/api/temporal/daily/point' +
  `?parameters=${POWER_VARS}&community=AG&longitude=${P.lon}&latitude=${P.lat}` +
  `&start=${start.replace(/-/g, '')}&end=${end.replace(/-/g, '')}&format=JSON`;
return [{ json: { ok: true, tool, place, ...P, ...args, fetch_start: start, fetch_end: end, url } }];
'''.replace("__PLACES__", PLACES_JS)

CS2_RUN_TOOL = r'''// Run the chosen tool on the NASA POWER daily data. Formulas and constants are ported line by line from
// scripts/s3_code.py: get_weather, FAO-56 ET0 (Penman-Monteith; Hargreaves when an input is missing),
// maize Kc and root-zone bucket, favourable-day rule + Bayes (FAV_RULE, PRIOR, likelihood ratios).
const req = $('Prepare NASA POWER request').first().json;
const resp = $input.first().json;

// ---- Python-style rounding (round half to even on the exact binary value), so outputs match round() in s3_code.py
function pyRound(x, nd = 0) {
  if (x === null || x === undefined || !Number.isFinite(x)) return null;
  const neg = x < 0, s = Math.abs(x).toFixed(nd + 60);
  const [ip, fp] = s.split('.');
  let n = BigInt(ip + fp.slice(0, nd));
  const rest = fp.slice(nd);
  if (rest[0] > '5' || (rest[0] === '5' && (/[1-9]/.test(rest.slice(1)) || n % 2n === 1n))) n += 1n;
  const str = n.toString().padStart(nd + 1, '0');
  const v = Number(nd ? str.slice(0, str.length - nd) + '.' + str.slice(str.length - nd) : str);
  return neg ? -v : v;
}
const addDays = (d, n) => { const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };
const daysBetween = (a, b) => Math.round((new Date(b + 'T00:00:00Z') - new Date(a + 'T00:00:00Z')) / 864e5);
const doy = d => daysBetween(d.slice(0, 4) + '-01-01', d) + 1;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const sum = xs => xs.reduce((s, x) => s + x, 0);
const mean = xs => sum(xs) / xs.length;

// ---- the daily table from NASA POWER (-999 = missing)
const VARS = ['T2M', 'T2M_MAX', 'T2M_MIN', 'RH2M', 'PRECTOTCORR', 'WS2M', 'ALLSKY_SFC_SW_DWN'];
const PP = (resp.properties || {}).parameter;
if (!PP || !PP.T2M) return [{ json: { error: 'NASA POWER returned no data' } }];
const DAYS = Object.keys(PP.T2M).sort().map(k => {
  const r = { date: `${k.slice(0, 4)}-${k.slice(4, 6)}-${k.slice(6, 8)}` };
  for (const v of VARS) { const x = (PP[v] || {})[k]; r[v] = (x === undefined || x === null || x <= -998) ? NaN : pyRound(x, 2); }
  return r;
}).filter(r => Number.isFinite(r.T2M) && Number.isFinite(r.PRECTOTCORR));
const weatherOf = (a, b) => DAYS.filter(r => r.date >= a && r.date <= b);
const LAT = req.lat, ELEV = req.elevation_m;

// ---- Tool 1 · get_weather
function getWeather(start, end) {
  const w = weatherOf(start, end);
  if (!w.length) return { error: 'no data: NASA POWER has no daily values for those dates yet' };
  const out = { place: req.place, start, end, days: w.length,
    rain_total_mm: pyRound(sum(w.map(r => r.PRECTOTCORR)), 1), rainy_days_1mm: w.filter(r => r.PRECTOTCORR >= 1).length,
    mean_temp_C: pyRound(mean(w.map(r => r.T2M)), 1), max_temp_C: pyRound(Math.max(...w.map(r => r.T2M_MAX)), 1),
    min_temp_C: pyRound(Math.min(...w.map(r => r.T2M_MIN)), 1), mean_RH_pct: pyRound(mean(w.map(r => r.RH2M)), 0),
    source: 'NASA POWER daily (live, via n8n HTTP Request)' };
  if (w.length <= 10) {
    out.daily_rain_mm = {};
    for (const r of w) out.daily_rain_mm[`${r.date.slice(8, 10)} ${MON[+r.date.slice(5, 7) - 1]}`] = pyRound(r.PRECTOTCORR, 1);
  }
  return out;
}

// ---- FAO-56 reference evapotranspiration
function extraterrestrialRadiation(latDeg, j) {          // Ra, MJ m-2 day-1 (FAO-56 eq. 21)
  const phi = latDeg * Math.PI / 180, dr = 1 + 0.033 * Math.cos(2 * Math.PI * j / 365);
  const dec = 0.409 * Math.sin(2 * Math.PI * j / 365 - 1.39);
  const ws = Math.acos(Math.min(1, Math.max(-1, -Math.tan(phi) * Math.tan(dec))));
  return 24 * 60 / Math.PI * 0.0820 * dr * (ws * Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.sin(ws));
}
const satVp = T => 0.6108 * Math.exp(17.27 * T / (T + 237.3));
function et0PenmanMonteith(r) {
  const tmax = r.T2M_MAX, tmin = r.T2M_MIN, rh = r.RH2M, u2 = r.WS2M, rs = r.ALLSKY_SFC_SW_DWN, t = (tmax + tmin) / 2;
  const delta = 4098 * satVp(t) / (t + 237.3) ** 2;
  const gamma = 0.000665 * 101.3 * ((293 - 0.0065 * ELEV) / 293) ** 5.26;
  const es = (satVp(tmax) + satVp(tmin)) / 2, ea = rh / 100 * es;        // FAO-56 eq. 19 with mean RH
  const ra = extraterrestrialRadiation(LAT, doy(r.date)), rso = (0.75 + 2e-5 * ELEV) * ra;
  const rnl = 4.903e-9 * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2 * (0.34 - 0.14 * Math.sqrt(ea))
    * (1.35 * Math.min(1.0, Math.max(0.3, rs / rso)) - 0.35);
  const rn = 0.77 * rs - rnl;                                            // albedo 0.23; G = 0 for daily steps
  return (0.408 * delta * rn + gamma * 900 / (t + 273) * u2 * (es - ea)) / (delta + gamma * (1 + 0.34 * u2));
}
function et0Hargreaves(r) {
  const t = (r.T2M_MAX + r.T2M_MIN) / 2;
  return 0.0023 * (t + 17.8) * Math.sqrt(Math.max(0, r.T2M_MAX - r.T2M_MIN)) * 0.408 * extraterrestrialRadiation(LAT, doy(r.date));
}
const et0 = r => { const pm = et0PenmanMonteith(r); return Number.isFinite(pm) ? pm : et0Hargreaves(r); };

// ---- Tool 2 · crop_water_balance (FAO-56 maize Kc + root-zone bucket; illustrative soil values)
const STAGES = [['initial', 20], ['development', 35], ['mid-season', 40], ['late season', 30]];   // 125-day maize
const KC_INI = 0.30, KC_MID = 1.20, KC_END = 0.60;
const ROOT_MIN = 0.30, ROOT_MAX = 1.00, P_DEPLETION = 0.55;
const SOILS = { 'red sandy loam': 120, 'red loam': 140, 'black clay': 160 };   // available water, mm per m of soil
function maizeKc(das) {
  const [l1, l2, l3, l4] = STAGES.map(s => s[1]);
  if (das <= l1) return KC_INI;
  if (das <= l1 + l2) return KC_INI + (KC_MID - KC_INI) * (das - l1) / l2;
  if (das <= l1 + l2 + l3) return KC_MID;
  return Math.max(KC_END, KC_MID + (KC_END - KC_MID) * (das - l1 - l2 - l3) / l4);
}
function maizeStage(das) { let acc = 0; for (const [n, k] of STAGES) { acc += k; if (das <= acc) return n; } return 'harvest'; }
function rootDepth(das) { const full = STAGES[0][1] + STAGES[1][1]; return ROOT_MIN + (ROOT_MAX - ROOT_MIN) * Math.min(das, full) / full; }
function bucket(sowing, end, soil) {             // daily depletion Dr from sowing (field capacity) to end
  const tawM = SOILS[soil]; let dr = 0; const rows = [];
  for (const r of weatherOf(sowing, end)) {
    const das = daysBetween(sowing, r.date) + 1, taw = tawM * rootDepth(das), raw = P_DEPLETION * taw, kc = maizeKc(das);
    const ks = dr <= raw ? 1.0 : Math.max(0.0, (taw - dr) / ((1 - P_DEPLETION) * taw));
    const e0 = et0(r), etc = ks * kc * e0;
    dr = dr - r.PRECTOTCORR + etc;
    dr = Math.min(Math.max(dr, 0.0), taw);
    rows.push({ date: r.date, das, ET0: e0, Kc: kc, ETc: etc, rain: r.PRECTOTCORR, TAW: taw, RAW: raw, Dr: dr, Ks: ks });
  }
  return rows;
}
function projectWeek(sowing, today, soil, drNow) {   // next 7 days; observed weather stands in for a perfect forecast
  const tawM = SOILS[soil], ahead = weatherOf(addDays(today, 1), addDays(today, 7));
  let dr = drNow; const path = [];
  ahead.forEach((r, i) => {
    const das = daysBetween(sowing, today) + 2 + i, taw = tawM * rootDepth(das), raw = P_DEPLETION * taw;
    const ks = dr <= raw ? 1.0 : Math.max(0.0, (taw - dr) / ((1 - P_DEPLETION) * taw));
    dr = Math.min(Math.max(dr - r.PRECTOTCORR + ks * maizeKc(das) * et0(r), 0.0), taw);
    path.push([dr, raw]);
  });
  return [path, sum(ahead.map(r => r.PRECTOTCORR))];
}
function cropWaterBalance(sow, today, soil) {
  const das = daysBetween(sow, today) + 1, b = bucket(sow, today, soil);
  if (!b.length || b[b.length - 1].date !== today) return { error: 'no weather for those dates: NASA POWER has no daily values yet' };
  const now = b[b.length - 1];
  const [path, rainNext] = projectWeek(sow, today, soil, now.Dr);
  const ci = path.findIndex(([dr, raw]) => dr > raw), cross = ci < 0 ? null : ci + 1;
  const last7 = b.slice(-7);
  const out = { place: req.place, sowing_date: sow, date: today, days_after_sowing: das, stage: maizeStage(das),
    Kc: pyRound(now.Kc, 2), root_depth_m: pyRound(rootDepth(das), 2), soil,
    TAW_mm: pyRound(now.TAW), RAW_mm: pyRound(now.RAW), depletion_mm: pyRound(now.Dr),
    depletion_pct_of_TAW: pyRound(100 * (now.Dr / now.TAW)),
    ET0_last7_mm: pyRound(sum(last7.map(r => r.ET0)), 1), ETc_last7_mm: pyRound(sum(last7.map(r => r.ETc)), 1),
    rain_last7_mm: pyRound(sum(last7.map(r => r.rain)), 1), rain_next7_mm: pyRound(rainNext, 1),
    forecast_note: 'next-7-day rain = observed weather standing in for a forecast' };
  if (now.Dr > now.RAW) Object.assign(out, { decision: 'IRRIGATE', irrigate_in_days: 0, amount_mm: pyRound(now.Dr),
    reason: 'the root zone is already drier than the stress threshold (RAW)' });
  else if (cross !== null) Object.assign(out, { decision: 'IRRIGATE', irrigate_in_days: cross, amount_mm: pyRound(path[cross - 1][0]),
    reason: `depletion will pass the stress threshold in ${cross} days` });
  else Object.assign(out, { decision: 'DO NOT IRRIGATE', irrigate_in_days: null, amount_mm: 0,
    reason: 'the root zone stays wetter than the stress threshold for the next 7 days' });
  return out;
}

// ---- Tool 3 · leaf_blight_risk (favourable-day rule + sequential Bayes; illustrative KrishiMitra values)
const FAV_RULE = { rh_min: 90.0, rain_min: 1.0, t_lo: 18.0, t_hi: 27.0 };   // a day favours turcicum leaf blight
const LR_FAV = 1.5, LR_UNFAV = 0.8;     // likelihood ratio of a favourable / unfavourable day
const LR_SYMPTOM = 3.0;                 // the farmer reports typical long, cigar-shaped lesions
const PRIOR = 0.10, WINDOW_DAYS = 19;   // prior at the start of a 19-day window
const favourable = r => (r.RH2M >= FAV_RULE.rh_min && r.PRECTOTCORR >= FAV_RULE.rain_min
                         && r.T2M >= FAV_RULE.t_lo && r.T2M <= FAV_RULE.t_hi) ? 1 : 0;
function bayesRisk(fav, prior = PRIOR) {           // odds_t = odds_(t-1) x LR(day t)
  let odds = prior / (1 - prior); const out = [];
  for (const f of fav) { odds *= f ? LR_FAV : LR_UNFAV; out.push(odds / (1 + odds)); }
  return out;
}
const addEvidence = (p, lr) => { const o = p / (1 - p) * lr; return o / (1 + o); };
function inWords(p) { const n = pyRound(p * 10); return (n > 0 && n < 10) ? `about ${n} in 10` : (n === 0 ? 'less than 1 in 10' : 'almost certain'); }
function leafBlightRisk(end, seen) {
  const w = weatherOf(addDays(end, -(WINDOW_DAYS - 1)), end);
  if (w.length < WINDOW_DAYS) return { error: 'no weather for that window: NASA POWER has no daily values yet' };
  const fav = w.map(favourable), risk = bayesRisk(fav), pW = risk[risk.length - 1];
  const pF = seen ? addEvidence(pW, LR_SYMPTOM) : pW;
  const dry = weatherOf(addDays(end, 1), addDays(end, 7)).filter(r => r.PRECTOTCORR < 2.0);
  return { place: req.place, window: `${w[0].date} to ${w[w.length - 1].date}`, window_days: w.length,
    favourable_days: sum(fav), prior: PRIOR, p_weather: pyRound(pW, 4), symptoms_seen: seen, p_final: pyRound(pF, 4),
    chance_in_words: inWords(pF), rain_today_mm: pyRound(w[w.length - 1].PRECTOTCORR, 1),
    first_dry_day_next7: dry.length ? dry[0].date : null, note: 'illustrative teaching model, not validated in the field' };
}

let result;
if (req.tool === 'get_weather') result = getWeather(req.start, req.end);
else if (req.tool === 'crop_water_balance') result = cropWaterBalance(req.sowing_date, req.date, req.soil);
else if (req.tool === 'leaf_blight_risk') result = leafBlightRisk(req.date, req.symptoms_seen);
else result = { error: `unknown tool ${req.tool}` };
return [{ json: result }];
'''

CS2_RETURN_ERROR = r'''// The request could not be prepared (unknown place, missing slot ...): return the message to the model.
return [{ json: $input.first().json.result }];
'''

CS2_COST_LOSS = r'''// Tool 4 · cost_loss: spray if p > C / L (same as cost_loss in scripts/s3_code.py)
const a = typeof query === 'string' ? JSON.parse(query) : query;
function pyRound(x, nd = 0) {
  const neg = x < 0, s = Math.abs(x).toFixed(nd + 60);
  const [ip, fp] = s.split('.');
  let n = BigInt(ip + fp.slice(0, nd));
  const rest = fp.slice(nd);
  if (rest[0] > '5' || (rest[0] === '5' && (/[1-9]/.test(rest.slice(1)) || n % 2n === 1n))) n += 1n;
  const str = n.toString().padStart(nd + 1, '0');
  const v = Number(nd ? str.slice(0, str.length - nd) + '.' + str.slice(str.length - nd) : str);
  return neg ? -v : v;
}
const p = Number(a.p), C = Number(a.cost_spray ?? 1500), L = Number(a.loss ?? 7500);
if (![p, C, L].every(Number.isFinite)) return JSON.stringify({ error: 'p, cost_spray and loss must be numbers' });
if (!(p >= 0 && p <= 1) || C <= 0 || L <= 0) return JSON.stringify({ error: 'need 0 <= p <= 1 and positive costs' });
const act = p > C / L;
return JSON.stringify({ p: pyRound(p, 4), cost_spray_rs: pyRound(C), loss_rs: pyRound(L), threshold_C_over_L: pyRound(C / L, 3),
  expected_cost_spray_rs: pyRound(C), expected_cost_wait_rs: pyRound(p * L),
  decision: act ? 'SPRAY' : 'DO NOT SPRAY', expected_saving_rs: pyRound(Math.abs(p * L - C)) });
'''

CS2_ESCALATE = r'''// Tool 5 · escalate: hand the question to a person (same as escalate in scripts/s3_code.py)
const a = typeof query === 'string' ? { reason: query } : (query || {});
return JSON.stringify({ escalated: true, to: 'KVK scientist / Raitha Samparka Kendra (RSK)', topic: a.topic || 'other',
  reason: a.reason || '', message: 'A person will call the farmer back. The assistant does not answer this.' });
'''

CS2_FIDELITY = r'''// Number fidelity check: list every number in the reply that appears in no tool output, the farmer's message
// or the date (same numbers_in / grounded rules as the SCORE block in scripts/s3_code.py).
const out = $input.first().json;
const reply = String(out.output ?? '');
const chat = $('When chat message received').first().json;
const TODAY = '2025-08-19';
const steps = out.intermediateSteps || [];
function numbersIn(text) {
  const res = [];
  for (let tok of String(text || '').match(/(?<![A-Za-z])\d[\d,]*(?:\.\d+)?/g) || []) {
    tok = tok.replace(/,+$/, '');
    if (/^\d{1,3}(,\d{3})+(\.\d+)?$|^\d+(\.\d+)?$/.test(tok)) res.push(tok.replace(/,/g, ''));
    else res.push(...tok.split(',').filter(Boolean));
  }
  return res;
}
const sources = [TODAY, String(chat.chatInput || '')];
const calls = [];
for (const st of steps) {
  const obs = typeof st.observation === 'string' ? st.observation : JSON.stringify(st.observation);
  sources.push(obs);
  calls.push({ tool: (st.action || {}).tool, input: (st.action || {}).toolInput });
}
const src = sources.flatMap(numbersIn).map(Number);
function grounded(tok) {
  const x = Number(tok), d = tok.includes('.') ? tok.split('.')[1].length : 0;
  const r = (y, k) => Math.round(y * 10 ** k) / 10 ** k;
  return src.some(y => r(y, d) === x || r(100 * y, d) === x);
}
const body = reply.replace(/DECISION:[\s\S]*/, '');
const nums = numbersIn(body).map(t => ({ number: t, grounded: grounded(t) }));
const bad = nums.filter(n => !n.grounded).map(n => n.number);
const m = reply.match(/DECISION:\s*([A-Z ]+)/g);
const decision = m ? m[m.length - 1].replace(/DECISION:\s*/, '').trim() : null;
const report = `Number fidelity check (n8n Code node): ${nums.length} numbers in the reply, ${nums.length - bad.length} found in ` +
  `tool outputs or the farmer's message` + (bad.length ? `; NOT found in any tool output: ${bad.join(', ')}` : '; none invented') +
  `. Tools called: ${calls.map(c => c.tool).join(', ') || 'none'}. Decision tag: ${decision || 'missing'}.`;
return [{ json: { output: reply + '\n\n---\n' + report, reply, numbers: nums, ungrounded: bad, decision, tool_calls: calls } }];
'''
