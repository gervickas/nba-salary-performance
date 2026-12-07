"""Build reports/salary_lookup.html (self-contained) from data/processed/player_values.csv."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

df = pd.read_csv(ROOT / "data" / "processed" / "player_values.csv")
df = df[(df.mp_total >= 250) & df.value_usd.notna()].sort_values(["season", "player"])
players = sorted(df.player.unique())
teams = sorted(df.final_team.dropna().unique())
contracts = ["Veteran", "Rookie scale", "Early career"]
pi, ti, ci = ({v: i for i, v in enumerate(x)} for x in (players, teams, contracts))
m = lambda x: None if pd.isna(x) else round(x / 1e6, 1)
rows = [[int(r.season), pi[r.player], ti.get(r.final_team, -1), ci[r.contract], m(r.salary), m(r.preseason_usd), m(r.value_usd)]
        for r in df.itertuples()]
data = json.dumps({"players": players, "teams": teams, "contracts": contracts, "rows": rows},
                  ensure_ascii=False, separators=(",", ":"))

HTML = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NBA Salary Lookup</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE work: a sports-desk data tool
   IDEA the back of a trading card: one player's seasons, pay against production
   PICTURE dumbbell rows per season, salary dot vs production-value ring
   COLOUR white / near-black ink, blue = underpaid, red = overpaid
   TYPE Oswald for names and figures, Inter for text
   LAYOUT search on top, player card full width, season leaderboard below; one column on phones */
:root{color-scheme:light dark;--bg:light-dark(#fff,#111418);--ink:light-dark(#15171a,#eceef1);--mut:light-dark(#5c6066,#a3a8b0);--line:light-dark(#e3e5e8,#2a2f37);--soft:light-dark(#f4f5f7,#1a1e24);--up:light-dark(#1f5fd6,#6d9dff);--down:light-dark(#c8352e,#ff7b72)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.5 Inter,system-ui,sans-serif;overflow-x:clip}
.wrap{max-width:1100px;margin:0 auto;padding:clamp(20px,4vw,44px) max(4vw,16px)}
h1{font:600 clamp(32px,5vw,46px)/1.05 Oswald,Impact,sans-serif;letter-spacing:-.01em;margin:0 0 6px;text-wrap:balance}
.sub{color:var(--mut);margin:0 0 20px;max-width:62ch}
.search{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:26px}
.search input{flex:1 1 260px;font:16px Inter,sans-serif;padding:12px 14px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);min-height:46px}
.search input:focus,select:focus,button:focus-visible{outline:2px solid var(--up);outline-offset:2px}
button,select{font:15px Inter,sans-serif;min-height:46px;padding:0 16px;border-radius:8px;border:1px solid var(--line);background:var(--soft);color:var(--ink);cursor:pointer}
button:hover{border-color:var(--mut)}
.card{border:1px solid var(--line);border-radius:12px;padding:clamp(16px,3vw,28px)}
.head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px;align-items:flex-end;margin-bottom:18px}
.name{font:600 clamp(28px,4.4vw,40px)/1.05 Oswald,Impact,sans-serif;margin:0}
.meta{color:var(--mut);margin-top:4px}
.figs{display:grid;grid-template-columns:repeat(3,max-content);gap:4px 28px}
.fig b{display:block;font:600 26px/1.1 Oswald,Impact,sans-serif;white-space:nowrap}
.fig span{color:var(--mut);font-size:13px}
.key{display:flex;gap:18px;flex-wrap:wrap;color:var(--mut);font-size:13px;margin:0 0 8px}
.key i{display:inline-block;width:11px;height:11px;border-radius:50%;vertical-align:-1px;margin-right:6px}
.row{display:grid;grid-template-columns:6.2em minmax(0,1fr) 5.6em 5.6em 6em;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--line);font-variant-numeric:tabular-nums}
.row.h{border-top:0;color:var(--mut);font-size:13px;padding-bottom:4px}
.yr b{display:block;font-weight:600;white-space:nowrap}.yr span{color:var(--mut);font-size:13px}
.track{position:relative;height:22px}
.track::before{content:"";position:absolute;left:0;right:0;top:10px;border-top:1px dashed var(--line)}
.bar{position:absolute;top:8px;height:6px;border-radius:3px}
.dot{position:absolute;top:4px;width:14px;height:14px;margin-left:-7px;border-radius:50%}
.sal{background:var(--ink)}
.val{background:var(--bg);border:3px solid currentColor}
.num{text-align:right;white-space:nowrap}
.pos{color:var(--up);font-weight:600}.neg{color:var(--down);font-weight:600}
.board{margin-top:34px}
.board h2{font:600 26px/1.1 Oswald,Impact,sans-serif;margin:0 0 4px}
.bh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:12px;margin-bottom:14px}
.ctl{display:flex;flex-wrap:wrap;gap:14px;align-items:center}
.chk{display:flex;align-items:center;gap:8px;font-size:15px;min-height:46px;cursor:pointer}
.chk input{width:20px;height:20px;accent-color:var(--up)}
.tag{display:inline-block;font-size:12px;padding:1px 6px;border-radius:4px;background:var(--soft);color:var(--mut);margin-left:4px}
.cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px}
.cols h3{font-size:15px;margin:0 0 6px}
.li{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,40%) 4.6em;gap:10px;align-items:center;padding:6px 0;border-top:1px solid var(--line)}
.li button{all:unset;cursor:pointer;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.li button:hover{text-decoration:underline}
.li em{font-style:normal;color:var(--mut);font-size:13px}
.lb{height:8px;border-radius:4px}
.empty{color:var(--mut);padding:24px 0}
.note{color:var(--mut);font-size:13px;margin-top:30px;max-width:80ch}
.note a{color:inherit}
@media(max-width:640px){.row{grid-template-columns:4.5em minmax(0,1fr) 4em 4em 4.5em;gap:6px;font-size:13px}.yr span{font-size:12px}.cols{grid-template-columns:minmax(0,1fr)}.figs{grid-template-columns:repeat(3,minmax(0,1fr));gap:4px 14px}.fig b{font-size:21px}}
</style></head><body>
<div class="wrap">
<h1>NBA salary lookup</h1>
<p class="sub">How each player's pay compares with what the market usually pays for his production, 2015-16 to 2025-26.</p>
<form class="search" id="f"><input id="q" list="names" placeholder="Search a player, e.g. Nikola Jokić" autocomplete="off" aria-label="Player name"><datalist id="names"></datalist><button type="submit">Look up</button></form>
<section class="card" id="card"></section>
<section class="board">
<div class="bh"><div><h2>Biggest gaps by season</h2><span class="sub" style="margin:0">Market contracts only by default: rookie-scale pay is set by draft slot, not by teams. Click a name to open the player.</span></div>
<div class="ctl"><label class="chk"><input type="checkbox" id="rookies"> Include rookie-scale deals</label><select id="season" aria-label="Season"></select></div></div>
<div class="cols"><div><h3 class="pos">Most underpaid</h3><div id="under"></div></div><div><h3 class="neg">Most overpaid</h3><div id="over"></div></div></div>
</section>
<p class="note">Production value = what our salary model (gradient boosting, R² 0.72 on held-out seasons) says that season's stats are worth, put on that season's pay scale: a player at the 90th percentile of production is valued at the 90th-percentile salary. Each season is valued by a model that never saw it. Players with at least 250 minutes. Data: Basketball-Reference.com. Code: <a href="https://github.com/gervickas/nba-salary-performance">github.com/gervickas/nba-salary-performance</a>.</p>
</div>
<script>
{
const D = __DATA__;
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const norm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
const money = x => x == null ? "—" : "$" + x.toFixed(1) + "M";
const signed = x => (x >= 0 ? "+" : "−") + "$" + Math.abs(x).toFixed(1) + "M";
const seasonLabel = s => (s - 1) + "-" + String(s).slice(2);
const byPlayer = new Map();
for (const r of D.rows) { if (!byPlayer.has(r[1])) byPlayer.set(r[1], []); byPlayer.get(r[1]).push(r); }
const lookup = new Map(D.players.map((p, i) => [norm(p), i]));
const card = document.getElementById("card"), q = document.getElementById("q");
document.getElementById("names").innerHTML = D.players.map(p => `<option value="${esc(p)}">`).join("");

function showPlayer(i) {
  const rs = byPlayer.get(i) || [];
  if (!rs.length) { card.innerHTML = `<p class="empty">No player found. Try another spelling.</p>`; return; }
  const last = rs[rs.length - 1];
  const total = rs.reduce((a, r) => a + (r[6] - r[4]), 0);
  const top = Math.ceil(Math.max(...rs.flatMap(r => [r[4], r[6]])) / 10) * 10 || 10;
  const pct = x => (x / top * 100).toFixed(2) + "%";
  const rows = rs.slice().reverse().map(r => {
    const sur = r[6] - r[4], cls = sur >= 0 ? "pos" : "neg", lo = Math.min(r[4], r[6]), hi = Math.max(r[4], r[6]);
    return `<div class="row"><div class="yr"><b>${seasonLabel(r[0])}</b><span>${esc(D.teams[r[2]] ?? "")}${r[3] === 1 ? '<i class="tag">rookie deal</i>' : ""}</span></div>
      <div class="track ${cls}"><div class="bar" style="left:${pct(lo)};width:calc(${pct(hi)} - ${pct(lo)});background:currentColor;opacity:.35"></div>
      <div class="dot sal" style="left:${pct(r[4])}" title="Salary"></div><div class="dot val" style="left:${pct(r[6])}" title="Production value"></div></div>
      <div class="num">${money(r[4])}</div><div class="num">${money(r[6])}</div><div class="num ${cls}">${signed(sur)}</div></div>`;
  }).join("");
  card.innerHTML = `<div class="head"><div><p class="name">${esc(D.players[i])}</p>
    <div class="meta">${esc(D.teams[last[2]] ?? "")} · ${esc(D.contracts[last[3]])} contract · ${rs.length} season${rs.length > 1 ? "s" : ""} in data</div></div>
    <div class="figs"><div class="fig"><b>${money(last[4])}</b><span>salary ${seasonLabel(last[0])}</span></div>
    <div class="fig"><b>${money(last[6])}</b><span>production value</span></div>
    <div class="fig"><b class="${total >= 0 ? "pos" : "neg"}">${signed(total)}</b><span>total surplus</span></div></div></div>
    <div class="key"><span><i class="sal"></i>Salary</span><span><i style="border:3px solid var(--up)"></i>Production value (blue = underpaid, red = overpaid)</span><span>Scale: $0 to $${top}M</span></div>
    <div class="row h"><span>Season</span><span></span><span class="num">Salary</span><span class="num">Value</span><span class="num">Surplus</span></div>${rows}`;
  q.value = D.players[i];
}

function findPlayer(text) {
  const n = norm(text);
  if (lookup.has(n)) return lookup.get(n);
  const hit = D.players.findIndex(p => norm(p).includes(n));
  return hit >= 0 && n ? hit : -1;
}

document.getElementById("f").addEventListener("submit", e => { e.preventDefault(); showPlayer(findPlayer(q.value)); });
q.addEventListener("change", () => { const i = findPlayer(q.value); if (i >= 0) showPlayer(i); });

const seasons = [...new Set(D.rows.map(r => r[0]))].sort((a, b) => b - a);
const sel = document.getElementById("season");
sel.innerHTML = seasons.map(s => `<option value="${s}">${seasonLabel(s)}</option>`).join("");
function showBoard() {
  const s = +sel.value, withRookies = document.getElementById("rookies").checked;
  const rs = D.rows.filter(r => r[0] === s && (withRookies || r[3] !== 1)).map(r => ({r, sur: r[6] - r[4]}));
  const max = Math.max(...rs.map(x => Math.abs(x.sur)));
  const list = (arr, cls) => arr.map(({r, sur}) => `<div class="li"><span><button data-p="${r[1]}">${esc(D.players[r[1]])}</button> <em>${esc(D.teams[r[2]] ?? "")}</em></span>
    <div class="lb" style="width:${(Math.abs(sur) / max * 100).toFixed(1)}%;background:var(--${cls})"></div><span class="num ${cls === "up" ? "pos" : "neg"}">${signed(sur)}</span></div>`).join("");
  rs.sort((a, b) => b.sur - a.sur);
  document.getElementById("under").innerHTML = list(rs.slice(0, 8), "up");
  document.getElementById("over").innerHTML = list(rs.slice(-8).reverse(), "down");
}
sel.addEventListener("change", showBoard);
document.getElementById("rookies").addEventListener("change", showBoard);
document.querySelector(".board").addEventListener("click", e => {
  const b = e.target.closest("button[data-p]"); if (!b) return;
  showPlayer(+b.dataset.p); card.scrollIntoView({behavior: "smooth", block: "start"});
});
showBoard();
const first = D.rows.filter(r => r[0] === seasons[0] && r[3] !== 1).sort((a, b) => (b[6] - b[4]) - (a[6] - a[4]))[0];
showPlayer(first[1]);
}
</script>
</body></html>
"""

out = ROOT / "reports" / "salary_lookup.html"
out.write_text(HTML.replace("__DATA__", data))
print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB, {len(rows):,} player-seasons)")
