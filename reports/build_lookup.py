"""Build reports/salary_lookup.html (self-contained, works offline) from the processed data."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

TEAM_NAMES = {
    "ATL": "Atlanta Hawks", "BOS": "Boston Celtics", "BRK": "Brooklyn Nets", "CHO": "Charlotte Hornets",
    "CHI": "Chicago Bulls", "CLE": "Cleveland Cavaliers", "DAL": "Dallas Mavericks", "DEN": "Denver Nuggets",
    "DET": "Detroit Pistons", "GSW": "Golden State Warriors", "HOU": "Houston Rockets", "IND": "Indiana Pacers",
    "LAC": "LA Clippers", "LAL": "Los Angeles Lakers", "MEM": "Memphis Grizzlies", "MIA": "Miami Heat",
    "MIL": "Milwaukee Bucks", "MIN": "Minnesota Timberwolves", "NOP": "New Orleans Pelicans", "NYK": "New York Knicks",
    "OKC": "Oklahoma City Thunder", "ORL": "Orlando Magic", "PHI": "Philadelphia 76ers", "PHO": "Phoenix Suns",
    "POR": "Portland Trail Blazers", "SAC": "Sacramento Kings", "SAS": "San Antonio Spurs", "TOR": "Toronto Raptors",
    "UTA": "Utah Jazz", "WAS": "Washington Wizards",
}
POS = {"PG": 0, "SG": 0, "SF": 1, "PF": 1, "C": 2}

v = pd.read_csv(DATA / "processed" / "player_values.csv")
ps = pd.read_csv(DATA / "processed" / "player_seasons.csv")[["season", "player_id", "pos", "g", "mp_per_g", "pts", "vorp"]]
df = v.merge(ps, on=["season", "player_id"])
df = df[(df.mp_total >= 250) & df.value_usd.notna() & df.final_team.isin(TEAM_NAMES)].sort_values(["season", "player"])

players = df.groupby("player_id").player.first()
pid_index = {p: i for i, p in enumerate(players.index)}
teams = sorted(TEAM_NAMES)
tidx = {t: i for i, t in enumerate(teams)}
contracts = ["Veteran", "Rookie scale", "Early career"]
cidx = {c: i for i, c in enumerate(contracts)}
m = lambda x: round(float(x) / 1e6, 1)
r1 = lambda x: None if pd.isna(x) else round(float(x), 1)

rows = [[int(r.season), pid_index[r.player_id], tidx[r.final_team], cidx[r.contract], m(r.salary), m(r.value_usd),
         int(r.age), r1(r.mp_per_g), r1(r.pts), r1(r.vorp), POS.get(str(r.pos).split("-")[0], 1), int(r.g)]
        for r in df.itertuples()]

rec = pd.read_csv(DATA / "raw" / "teams.csv")
records = {f"{r.season}-{r.team}": [int(r.wins), int(r.losses)] for r in rec.itertuples() if r.team in TEAM_NAMES}

data = json.dumps({"players": list(players.values), "teams": teams, "teamNames": [TEAM_NAMES[t] for t in teams],
                   "contracts": contracts, "rows": rows, "records": records},
                  ensure_ascii=False, separators=(",", ":"))

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NBA Salary Lookup</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE sports-desk data tool
   IDEA a broadcast stat card: scoreboard header, player card, season-by-season ledger
   PICTURE career chart of salary vs production value, gap shaded blue (underpaid) or red (overpaid)
   COLOUR charcoal scoreboard band, court orange accent, blue = underpaid, red = overpaid
   TYPE Oswald for names and numbers, Inter for text
   LAYOUT band with tabs; card with figures + chart; tables below; stacks to one column on phones */
:root{color-scheme:light dark;--bg:light-dark(#f6f5f1,#0d1015);--card:light-dark(#ffffff,#151920);--ink:light-dark(#14171b,#eceef1);--mut:light-dark(#5d626a,#a2a8b1);--line:light-dark(#e3e1db,#262b34);--soft:light-dark(#f0eee8,#1c2129);--up:light-dark(#1f5fd6,#6d9dff);--down:light-dark(#c8352e,#ff7b72);--org:#e8622c;--band:#12161c}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
.band{background:var(--band);color:#eef0f3;position:relative;overflow:hidden}
.band svg.court{position:absolute;right:-60px;top:-40px;width:520px;height:480px;opacity:.22;pointer-events:none}
.bandin{max-width:1180px;margin:0 auto;padding:28px max(4vw,16px) 0;position:relative}
h1{font:700 clamp(34px,5vw,52px)/1.02 Oswald,Impact,sans-serif;margin:0;letter-spacing:-.01em}
h1 span{color:var(--org)}
.lede{color:#b9bfc8;margin:8px 0 20px;max-width:60ch}
.tabs{display:flex;gap:4px;overflow-x:auto}
.tabs a{flex:none;color:#b9bfc8;text-decoration:none;font:600 15px Inter,sans-serif;padding:12px 16px;border-radius:10px 10px 0 0;min-height:44px}
.tabs a:hover{color:#fff}
.tabs a.on{background:var(--bg);color:var(--ink)}
.wrap{max-width:1180px;margin:0 auto;padding:24px max(4vw,16px) 40px}
.view[hidden]{display:none}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.ac{position:relative;flex:1 1 280px}
input,select,button{font:16px Inter,sans-serif;color:var(--ink)}
input[type=text]{width:100%;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--card);min-height:46px}
select{padding:0 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);min-height:46px}
button{min-height:46px;padding:0 16px;border-radius:10px;border:1px solid var(--line);background:var(--soft);cursor:pointer;font-weight:600}
button:hover{border-color:var(--mut)}
input:focus,select:focus,button:focus-visible,.tabs a:focus-visible{outline:2px solid var(--org);outline-offset:2px}
.sug{position:absolute;left:0;right:0;top:calc(100% + 4px);background:var(--card);border:1px solid var(--line);border-radius:10px;box-shadow:0 12px 30px rgba(0,0,0,.18);z-index:5;max-height:320px;overflow:auto}
.sug div{padding:10px 14px;cursor:pointer;display:flex;justify-content:space-between;gap:10px}
.sug div.hi,.sug div:hover{background:var(--soft)}
.sug small{color:var(--mut);white-space:nowrap}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:clamp(16px,2.6vw,26px);margin-top:18px}
.name{font:700 clamp(30px,4.4vw,46px)/1.02 Oswald,Impact,sans-serif;margin:0}
.meta{color:var(--mut);margin-top:6px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.badge{font-size:12px;font-weight:700;padding:3px 8px;border-radius:999px;background:var(--soft);color:var(--mut)}
.badge.rk{background:color-mix(in srgb,var(--org) 18%,transparent);color:var(--org)}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:20px}
.tile{background:var(--soft);border-radius:12px;padding:12px 14px}
.tile b{display:block;font:600 clamp(22px,2.6vw,30px)/1.1 Oswald,Impact,sans-serif;white-space:nowrap}
.tile span{color:var(--mut);font-size:13px}
.pos{color:var(--up)}.neg{color:var(--down)}
.fig{position:relative;height:300px;margin-top:18px}
.fig svg{position:absolute;inset:0;width:100%;height:100%}
svg text{font:12px Inter,sans-serif;fill:var(--mut)}
.key{display:flex;gap:16px;flex-wrap:wrap;color:var(--mut);font-size:13px;margin-top:12px}
.key i{display:inline-block;width:18px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
h2{font:600 22px/1.2 Oswald,Impact,sans-serif;margin:0 0 4px}
.sub{color:var(--mut);font-size:14px;margin:0 0 12px}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-size:12px;color:var(--mut);font-weight:600}
td.n,th.n{text-align:right}
tr.click{cursor:pointer}
tr.click:hover td{background:var(--soft)}
.bar{height:8px;border-radius:4px;min-width:2px}
.barcell{width:28%;min-width:120px}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.cmp{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.cmp .tile b{font-size:24px}
.note{color:var(--mut);font-size:13px;margin-top:28px;max-width:85ch}
.note a{color:inherit}
.empty{color:var(--mut);padding:28px 0}
@media(max-width:700px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.grid2,.cmp{grid-template-columns:minmax(0,1fr)}.fig{height:240px}.band svg.court{width:360px;height:330px;right:-120px}}
@media(max-width:900px){.hide-s{display:none}}
</style></head><body>
<header class="band">
<svg class="court" viewBox="0 0 500 470" fill="none" stroke="#e8622c" stroke-width="3" aria-hidden="true">
<rect x="1.5" y="1.5" width="497" height="467"/><rect x="170" y="1.5" width="160" height="188.5"/><circle cx="250" cy="190" r="60"/>
<path d="M30 1.5 L30 140 A237.5 237.5 0 0 0 470 140 L470 1.5"/><path d="M210 52.5 A40 40 0 0 0 290 52.5"/><circle cx="250" cy="52.5" r="7.5"/></svg>
<div class="bandin">
<h1>NBA Salary <span>Lookup</span></h1>
<p class="lede">Every player’s pay against what his production was worth, 2015-16 to 2025-26.</p>
<nav class="tabs" role="tablist" aria-label="Views">
<a href="#player" data-v="player">Player</a><a href="#compare" data-v="compare">Compare</a><a href="#team" data-v="team">Team</a><a href="#leaders" data-v="leaders">Leaderboards</a>
</nav></div></header>

<main class="wrap">
<section class="view" id="v-player">
<div class="row"><div class="ac"><input type="text" id="pq" placeholder="Search a player, e.g. Nikola Jokić" autocomplete="off" aria-label="Player name"></div><button id="rand" type="button">Random player</button></div>
<div id="pcard"></div>
</section>

<section class="view" id="v-compare" hidden>
<div class="row"><div class="ac"><input type="text" id="ca" placeholder="First player" autocomplete="off" aria-label="First player"></div><span style="color:var(--mut)">vs</span><div class="ac"><input type="text" id="cb" placeholder="Second player" autocomplete="off" aria-label="Second player"></div></div>
<div id="ccard"></div>
</section>

<section class="view" id="v-team" hidden>
<div class="row"><select id="tseason" aria-label="Season"></select><select id="tteam" aria-label="Team"></select></div>
<div id="tcard"></div>
</section>

<section class="view" id="v-leaders" hidden>
<div class="row">
<select id="ls" aria-label="Season"></select>
<select id="lc" aria-label="Contract type"><option value="m">Market contracts</option><option value="r">Rookie-scale deals</option><option value="a">All contracts</option></select>
<select id="lp" aria-label="Position"><option value="-1">All positions</option><option value="0">Guards</option><option value="1">Forwards</option><option value="2">Centers</option></select>
<select id="lo" aria-label="Sort"><option value="under">Most underpaid</option><option value="over">Most overpaid</option><option value="value">Highest production value</option><option value="paid">Highest paid</option></select>
<select id="ln" aria-label="How many"><option>10</option><option selected>25</option><option>50</option></select>
</div>
<div id="lcard"></div>
</section>

<p class="note">Production value = what our salary model (gradient boosting, R² 0.72 on held-out seasons) says a season’s stats are worth, put on that season’s pay scale: a player at the 90th percentile of production is valued at the 90th-percentile salary. Surplus = production value − salary. Each season is valued by a model that never saw it. Players with at least 250 minutes; traded players are listed under their final team. Rookie-scale pay is set by draft slot, so leaderboards show market contracts unless you choose otherwise. Data: Basketball-Reference.com. Code: <a href="https://github.com/gervickas/nba-salary-performance">github.com/gervickas/nba-salary-performance</a>.</p>
</main>

<script>
{
const D = __DATA__;
const R = D.rows.map(r => ({s: r[0], p: r[1], t: r[2], c: r[3], sal: r[4], val: r[5], age: r[6], mpg: r[7], pts: r[8], vorp: r[9], pos: r[10], g: r[11], sur: +(r[5] - r[4]).toFixed(1)}));
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const norm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
const money = x => x == null ? "—" : "$" + x.toFixed(1) + "M";
const signed = x => (x >= 0 ? "+" : "−") + "$" + Math.abs(x).toFixed(1) + "M";
const cls = x => x >= 0 ? "pos" : "neg";
const sl = s => (s - 1) + "-" + String(s).slice(2);
const num = x => x == null ? "—" : x.toFixed(1);
const POS = ["Guard", "Forward", "Center"];
const byP = new Map();
for (const r of R) { if (!byP.has(r.p)) byP.set(r.p, []); byP.get(r.p).push(r); }
const seasons = [...new Set(R.map(r => r.s))].sort((a, b) => b - a);
const LAST = seasons[0];
const searchIndex = D.players.map((name, i) => { const rs = byP.get(i) || []; const last = rs[rs.length - 1];
  return {i, name, key: norm(name), tag: last ? `${D.teams[last.t]} · ${rs[0].s - 1}–${String(last.s).slice(2)}` : ""}; });

function attachSearch(input, onPick) {
  const box = document.createElement("div"); box.className = "sug"; box.hidden = true; input.parentNode.appendChild(box);
  let items = [], hi = 0;
  const render = () => { box.innerHTML = items.map((it, k) => `<div class="${k === hi ? "hi" : ""}" data-k="${k}"><span>${esc(it.name)}</span><small>${esc(it.tag)}</small></div>`).join(""); box.hidden = !items.length; };
  input.addEventListener("input", () => {
    const q = norm(input.value); hi = 0;
    items = q.length < 2 ? [] : searchIndex.filter(x => x.key.includes(q)).sort((a, b) => (b.key.startsWith(q) - a.key.startsWith(q)) || a.name.localeCompare(b.name)).slice(0, 8);
    render();
  });
  input.addEventListener("keydown", e => {
    if (box.hidden) return;
    if (e.key === "ArrowDown") { hi = Math.min(hi + 1, items.length - 1); render(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { hi = Math.max(hi - 1, 0); render(); e.preventDefault(); }
    else if (e.key === "Enter" && items[hi]) { pick(items[hi]); e.preventDefault(); }
    else if (e.key === "Escape") { box.hidden = true; }
  });
  box.addEventListener("mousedown", e => { const d = e.target.closest("[data-k]"); if (d) { pick(items[+d.dataset.k]); e.preventDefault(); } });
  input.addEventListener("blur", () => setTimeout(() => { box.hidden = true; }, 120));
  function pick(it) { input.value = it.name; box.hidden = true; onPick(it.i); }
}

function niceStep(x) { const p = Math.pow(10, Math.floor(Math.log10(x))); const f = x / p; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p; }
function lineChart(svg, cfg) {
  const draw = () => {
    const W = svg.clientWidth, H = svg.clientHeight; if (!W || !H) return;
    const L = 56, Rm = 14, T = 12, B = 30, xs = cfg.x, n = xs.length;
    const all = cfg.series.flatMap(s => s.y.filter(v => v != null));
    let lo = Math.min(0, ...all), hi = Math.max(0, ...all); if (hi === lo) hi = lo + 1;
    const step = niceStep((hi - lo) / 4); lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
    const X = i => n === 1 ? L + (W - L - Rm) / 2 : L + i * (W - L - Rm) / (n - 1);
    const Y = v => T + (hi - v) * (H - T - B) / (hi - lo);
    let out = "";
    for (let v = lo; v <= hi + 1e-9; v += step) {
      const lab = (v < 0 ? "−" : "") + "$" + Math.round(Math.abs(v)) + "M";
      out += `<line x1="${L}" x2="${W - Rm}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-width="${Math.abs(v) < 1e-9 ? 1.6 : 1}"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${lab}</text>`;
    }
    const every = W < 520 ? Math.ceil(n / 6) : 1;
    xs.forEach((s, i) => { if (i % every === 0 || i === n - 1) out += `<text x="${X(i)}" y="${H - 8}" text-anchor="middle">'${String(s).slice(2)}</text>`; });
    if (cfg.gap) cfg.gap.forEach((g, i) => { const a = Y(g[0]), b = Y(g[1]);
      out += `<rect x="${X(i) - 7}" y="${Math.min(a, b)}" width="14" height="${Math.max(2, Math.abs(a - b))}" rx="4" fill="${g[1] >= g[0] ? "var(--up)" : "var(--down)"}" opacity=".24"/>`; });
    for (const s of cfg.series) {
      const pts = s.y.map((v, i) => v == null ? null : [X(i), Y(v)]);
      let d = "", pen = false; pts.forEach(p => { if (!p) { pen = false; return; } d += (pen ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); pen = true; });
      out += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5" stroke-linejoin="round"/>`;
      pts.forEach(p => { if (p) out += `<circle cx="${p[0]}" cy="${p[1]}" r="4.5" fill="var(--card)" stroke="${s.color}" stroke-width="2.5"/>`; });
    }
    svg.innerHTML = out;
  };
  draw(); const ro = new ResizeObserver(draw); ro.observe(svg); return ro;
}
const bar = (x, mx) => `<div class="bar" style="width:${(Math.abs(x) / mx * 100).toFixed(1)}%;background:var(--${x >= 0 ? "up" : "down"})"></div>`;
const rookie = r => r.c === 1 ? ' <span class="badge rk">rookie</span>' : "";

/* ---------- Player ---------- */
const pcard = document.getElementById("pcard"), pq = document.getElementById("pq");
let pRO = null;
function showPlayer(i) {
  const rs = byP.get(i); if (!rs) { pcard.innerHTML = `<div class="card empty">No player found.</div>`; return; }
  pq.value = D.players[i];
  const last = rs[rs.length - 1], total = rs.reduce((a, r) => a + r.sur, 0), best = rs.reduce((a, r) => r.sur > a.sur ? r : a);
  const peers = R.filter(r => r.s === last.s && r.p !== i && Math.abs(r.sal - last.sal) <= Math.max(1, last.sal * 0.1)).sort((a, b) => b.val - a.val).slice(0, 6);
  const surname = D.players[i].split(" ").slice(-1)[0];
  pcard.innerHTML = `<div class="card">
    <p class="name">${esc(D.players[i])}</p>
    <div class="meta"><span>${esc(D.teamNames[last.t])}</span><span>·</span><span>${POS[last.pos]}</span><span>·</span><span>age ${last.age} in ${sl(last.s)}</span>${last.c === 1 ? '<span class="badge rk">Rookie deal</span>' : `<span class="badge">${esc(D.contracts[last.c])} contract</span>`}</div>
    <div class="tiles">
      <div class="tile"><b>${money(last.sal)}</b><span>salary ${sl(last.s)}</span></div>
      <div class="tile"><b>${money(last.val)}</b><span>production value</span></div>
      <div class="tile"><b class="${cls(last.sur)}">${signed(last.sur)}</b><span>surplus ${sl(last.s)}</span></div>
      <div class="tile"><b class="${cls(total)}">${signed(total)}</b><span>career surplus, ${rs.length} season${rs.length > 1 ? "s" : ""}</span></div>
    </div>
    <div class="fig"><svg id="pchart" role="img" aria-label="Salary and production value by season"></svg></div>
    <div class="key"><span><i style="background:var(--ink)"></i>Salary</span><span><i style="background:var(--org)"></i>Production value</span><span>Shaded gap: <b class="pos">blue</b> underpaid, <b class="neg">red</b> overpaid</span><span>Best season: ${sl(best.s)} (${signed(best.sur)})</span></div>
  </div>
  <div class="card"><h2>Season by season</h2><p class="sub">Per-game stats and VORP from Basketball-Reference; money in that season’s dollars.</p>
    <div class="scroll"><table><thead><tr><th>Season</th><th>Team</th><th class="n">Age</th><th class="n hide-s">MPG</th><th class="n hide-s">PTS</th><th class="n">VORP</th><th class="n">Salary</th><th class="n">Value</th><th class="n">Surplus</th></tr></thead><tbody>
    ${rs.slice().reverse().map(r => `<tr><td>${sl(r.s)}${rookie(r)}</td><td>${D.teams[r.t]}</td><td class="n">${r.age}</td><td class="n hide-s">${num(r.mpg)}</td><td class="n hide-s">${num(r.pts)}</td><td class="n">${num(r.vorp)}</td><td class="n">${money(r.sal)}</td><td class="n">${money(r.val)}</td><td class="n ${cls(r.sur)}">${signed(r.sur)}</td></tr>`).join("")}
    </tbody></table></div></div>
  <div class="card"><h2>Paid like ${esc(surname)} in ${sl(last.s)}</h2><p class="sub">Players with a salary within 10% of ${money(last.sal)} that season, by production value. Click a name to open them.</p>
    ${peers.length ? `<div class="scroll"><table><thead><tr><th>Player</th><th class="n">Salary</th><th class="n">Value</th><th class="n">Surplus</th></tr></thead><tbody>${peers.map(r => `<tr class="click" data-p="${r.p}"><td>${esc(D.players[r.p])} <span style="color:var(--mut)">${D.teams[r.t]}</span>${rookie(r)}</td><td class="n">${money(r.sal)}</td><td class="n">${money(r.val)}</td><td class="n ${cls(r.sur)}">${signed(r.sur)}</td></tr>`).join("")}</tbody></table></div>` : `<p class="empty">No one else was paid within 10% that season.</p>`}</div>`;
  if (pRO) pRO.disconnect();
  pRO = lineChart(document.getElementById("pchart"), {x: rs.map(r => r.s), series: [{y: rs.map(r => r.sal), color: "var(--ink)"}, {y: rs.map(r => r.val), color: "var(--org)"}], gap: rs.map(r => [r.sal, r.val])});
}
attachSearch(pq, showPlayer);
document.getElementById("rand").addEventListener("click", () => { const pool = R.filter(r => r.s === LAST); showPlayer(pool[Math.floor(Math.random() * pool.length)].p); });

/* ---------- Compare ---------- */
const ccard = document.getElementById("ccard"); let cA = null, cB = null, cRO = null;
function showCompare() {
  if (cA == null || cB == null) { ccard.innerHTML = `<div class="card empty">Pick two players to compare their careers.</div>`; return; }
  const A = byP.get(cA), B = byP.get(cB);
  const yrs = [...new Set([...A, ...B].map(r => r.s))].sort((a, b) => a - b);
  const at = (rs, s) => { const r = rs.find(x => x.s === s); return r ? r.sur : null; };
  const sum = rs => ({tot: rs.reduce((a, r) => a + r.sur, 0), best: rs.reduce((a, r) => r.sur > a.sur ? r : a), val: rs.reduce((a, r) => a + r.val, 0) / rs.length, sal: rs.reduce((a, r) => a + r.sal, 0) / rs.length});
  const col = ["#2a78d6", "#eb6834"];
  const block = (i, s, c) => `<div><p class="name" style="font-size:clamp(24px,3vw,32px);color:${c}">${esc(D.players[i])}</p><div class="tiles" style="grid-template-columns:repeat(2,minmax(0,1fr))">
    <div class="tile"><b class="${cls(s.tot)}">${signed(s.tot)}</b><span>career surplus</span></div><div class="tile"><b class="${cls(s.best.sur)}">${signed(s.best.sur)}</b><span>best season (${sl(s.best.s)})</span></div>
    <div class="tile"><b>${money(s.val)}</b><span>average production value</span></div><div class="tile"><b>${money(s.sal)}</b><span>average salary</span></div></div></div>`;
  ccard.innerHTML = `<div class="card"><div class="cmp">${block(cA, sum(A), col[0])}${block(cB, sum(B), col[1])}</div>
    <div class="fig"><svg id="cchart" role="img" aria-label="Surplus by season for both players"></svg></div>
    <div class="key"><span><i style="background:${col[0]}"></i>${esc(D.players[cA])}</span><span><i style="background:${col[1]}"></i>${esc(D.players[cB])}</span><span>Surplus by season; above zero = underpaid</span></div></div>`;
  if (cRO) cRO.disconnect();
  cRO = lineChart(document.getElementById("cchart"), {x: yrs, series: [{y: yrs.map(s => at(A, s)), color: col[0]}, {y: yrs.map(s => at(B, s)), color: col[1]}]});
}
attachSearch(document.getElementById("ca"), i => { cA = i; showCompare(); });
attachSearch(document.getElementById("cb"), i => { cB = i; showCompare(); });

/* ---------- Team ---------- */
const tS = document.getElementById("tseason"), tT = document.getElementById("tteam"), tcard = document.getElementById("tcard");
tS.innerHTML = seasons.map(s => `<option value="${s}">${sl(s)}</option>`).join("");
tT.innerHTML = D.teams.map((t, k) => `<option value="${k}">${esc(D.teamNames[k])}</option>`).join("");
function showTeam() {
  const s = +tS.value, t = +tT.value, rs = R.filter(r => r.s === s && r.t === t).sort((a, b) => b.sur - a.sur);
  const rec = D.records[`${s}-${D.teams[t]}`] || ["–", "–"];
  const ranks = D.teams.map((_, k) => { const x = R.filter(r => r.s === s && r.t === k); const w = D.records[`${s}-${D.teams[k]}`] || [0, 0];
    return {k, sur: x.reduce((a, r) => a + r.sur, 0), w: w[0], l: w[1]}; }).sort((a, b) => b.sur - a.sur);
  const pay = rs.reduce((a, r) => a + r.sal, 0), val = rs.reduce((a, r) => a + r.val, 0), mx = Math.max(1, ...rs.map(r => Math.abs(r.sur)));
  const rank = ranks.findIndex(x => x.k === t) + 1, mxr = Math.max(1, ...ranks.map(x => Math.abs(x.sur)));
  tcard.innerHTML = `<div class="card"><p class="name">${esc(D.teamNames[t])}</p><div class="meta"><span>${sl(s)}</span><span>·</span><span>${rec[0]}–${rec[1]}</span><span>·</span><span>surplus rank ${rank} of 30</span></div>
    <div class="tiles"><div class="tile"><b>${money(pay)}</b><span>salary of listed players</span></div><div class="tile"><b>${money(val)}</b><span>production value</span></div>
    <div class="tile"><b class="${cls(val - pay)}">${signed(val - pay)}</b><span>team surplus</span></div><div class="tile"><b>${rec[0]}–${rec[1]}</b><span>record</span></div></div></div>
  <div class="grid2">
  <div class="card"><h2>Roster</h2><p class="sub">Players with 250+ minutes, by surplus. Click a name for the player page.</p><div class="scroll"><table><thead><tr><th>Player</th><th class="n">Salary</th><th class="barcell"></th><th class="n">Surplus</th></tr></thead><tbody>
    ${rs.map(r => `<tr class="click" data-p="${r.p}"><td>${esc(D.players[r.p])}${rookie(r)}</td><td class="n">${money(r.sal)}</td><td class="barcell">${bar(r.sur, mx)}</td><td class="n ${cls(r.sur)}">${signed(r.sur)}</td></tr>`).join("") || `<tr><td class="empty" colspan="4">No players.</td></tr>`}
  </tbody></table></div></div>
  <div class="card"><h2>All teams, ${sl(s)}</h2><p class="sub">Total surplus of listed players, with record. Click a team to open it.</p><div class="scroll"><table><thead><tr><th class="n">#</th><th>Team</th><th class="n">W–L</th><th class="barcell"></th><th class="n">Surplus</th></tr></thead><tbody>
    ${ranks.map((x, n) => `<tr class="click" data-team="${x.k}"${x.k === t ? ' style="font-weight:700"' : ""}><td class="n" style="color:var(--mut)">${n + 1}</td><td>${D.teams[x.k]}</td><td class="n" style="color:var(--mut)">${x.w}–${x.l}</td><td class="barcell">${bar(x.sur, mxr)}</td><td class="n ${cls(x.sur)}">${signed(x.sur)}</td></tr>`).join("")}
  </tbody></table></div></div></div>`;
}
tS.addEventListener("change", showTeam); tT.addEventListener("change", showTeam);

/* ---------- Leaderboards ---------- */
const lS = document.getElementById("ls"), lcard = document.getElementById("lcard");
lS.innerHTML = `<option value="0">All seasons</option>` + seasons.map(s => `<option value="${s}"${s === LAST ? " selected" : ""}>${sl(s)}</option>`).join("");
function showLeaders() {
  const s = +lS.value, c = document.getElementById("lc").value, p = +document.getElementById("lp").value, o = document.getElementById("lo").value, n = +document.getElementById("ln").value;
  const key = {under: r => r.sur, over: r => -r.sur, value: r => r.val, paid: r => r.sal}[o];
  const rs = R.filter(r => (!s || r.s === s) && (c === "a" || (c === "r") === (r.c === 1)) && (p < 0 || r.pos === p)).sort((a, b) => key(b) - key(a)).slice(0, n);
  const mx = Math.max(1, ...rs.map(r => Math.abs(r.sur)));
  lcard.innerHTML = `<div class="card"><div class="scroll"><table><thead><tr><th class="n">#</th><th>Player</th>${s ? "" : "<th>Season</th>"}<th class="hide-s">Team</th><th class="n">Salary</th><th class="n">Value</th><th class="barcell hide-s"></th><th class="n">Surplus</th></tr></thead><tbody>
    ${rs.map((r, k) => `<tr class="click" data-p="${r.p}"><td class="n" style="color:var(--mut)">${k + 1}</td><td>${esc(D.players[r.p])}${rookie(r)}</td>${s ? "" : `<td>${sl(r.s)}</td>`}<td class="hide-s">${D.teams[r.t]}</td><td class="n">${money(r.sal)}</td><td class="n">${money(r.val)}</td><td class="barcell hide-s">${bar(r.sur, mx)}</td><td class="n ${cls(r.sur)}">${signed(r.sur)}</td></tr>`).join("") || `<tr><td class="empty" colspan="8">No players match.</td></tr>`}
  </tbody></table></div></div>`;
}
["ls", "lc", "lp", "lo", "ln"].forEach(id => document.getElementById(id).addEventListener("change", showLeaders));

/* ---------- Routing and clicks ---------- */
const VIEWS = ["player", "compare", "team", "leaders"];
function show(v) {
  VIEWS.forEach(x => { document.getElementById("v-" + x).hidden = x !== v; });
  document.querySelectorAll(".tabs a").forEach(a => { a.classList.toggle("on", a.dataset.v === v); a.setAttribute("aria-selected", a.dataset.v === v); });
  try { history.replaceState(null, "", "#" + v); } catch (err) { /* sandboxed viewers may refuse; the view still switches */ }
}
document.querySelector(".tabs").addEventListener("click", e => { const a = e.target.closest("a[data-v]"); if (a) { e.preventDefault(); show(a.dataset.v); } });
window.addEventListener("hashchange", () => { const v = location.hash.slice(1); if (VIEWS.includes(v)) show(v); });
document.querySelector("main").addEventListener("click", e => {
  const pr = e.target.closest("[data-p]"), tm = e.target.closest("[data-team]");
  if (pr) { showPlayer(+pr.dataset.p); show("player"); window.scrollTo({top: 0, behavior: "smooth"}); }
  else if (tm) { tT.value = tm.dataset.team; showTeam(); }
});

const top = R.filter(r => r.s === LAST && r.c !== 1).sort((a, b) => b.sur - a.sur);
showPlayer(top[0].p);
cA = top[0].p; cB = top[1].p; document.getElementById("ca").value = D.players[cA]; document.getElementById("cb").value = D.players[cB]; showCompare();
tS.value = LAST; tT.value = top[0].t; showTeam();
showLeaders();
show(VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "player");
}
</script>
</body></html>
"""

out = ROOT / "reports" / "salary_lookup.html"
out.write_text(HTML.replace("__DATA__", data))
print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB, {len(rows):,} player-seasons)")
