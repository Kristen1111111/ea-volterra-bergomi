"""Tableau de bord des calibrations : réécrit progress.html toutes les minutes.

Usage (deuxième terminal, pendant que run_all.bat tourne) :
    python dashboard.py            # boucle infinie, Ctrl+C pour arrêter
    python dashboard.py --once     # une seule génération
Puis ouvrir results/progress.html dans le navigateur (il se recharge tout seul).
Bibliothèque standard uniquement.
"""
import csv, glob, json, os, sys, time, datetime as dt

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
PERIOD = 60  # secondes

BLOCKS = [  # (tag, titre, budget en minutes par modèle)
    ("full_rho0.7",   "Toute la plage, ρ = −0,7",        60),
    ("short_rho0.7",  "Maturités courtes, ρ = −0,7",     45),
    ("full_rho0.9",   "Toute la plage, ρ = −0,9",        30),
    ("full_rho0.5",   "Toute la plage, ρ = −0,5",        30),
    ("full_rholibre", "Toute la plage, ρ libre",         30),
    ("full_rho0.7_cond",   "Conditionnel : toute la plage, ρ = −0,7",   60),
    ("short_rho0.7_cond",  "Conditionnel : maturités courtes, ρ = −0,7", 45),
    ("full_rholibre_cond", "Conditionnel : toute la plage, ρ libre",    30),
]
MODELS = ["one", "two", "path", "rough"]


def read_csv(path):
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except Exception:
        return []


def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def block_starts():
    """Heures de début des blocs, lues dans run_all.log."""
    out = {}
    try:
        txt = open("logs/run_all.log", encoding="utf-8", errors="replace").read().splitlines()
    except Exception:
        return out
    for line in txt:
        if "]" not in line:
            continue
        stamp, rest = line[1:].split("]", 1)
        rest = rest.strip()
        try:
            t = dt.datetime.strptime(stamp.strip().split(",")[0], "%d/%m/%Y %H:%M:%S")
        except ValueError:
            continue
        if rest.startswith("fini"):
            out.setdefault("fini_list", []).append(t)
        elif "/" in rest[:4]:
            out[int(rest.split("/")[0]) - 1] = t
    return out


def collect():
    now = time.time()
    starts = block_starts()
    blocks, durations, last_write = [], [], 0.0
    for b, (tag, title, budget) in enumerate(BLOCKS):
        res = read_json(f"calib_results_{tag}.json") or {}
        results = res.get("results", {})
        models = {}
        for m in MODELS:
            path = f"logs/calib_log_{tag}_{m}.csv"
            rows = read_csv(path)
            info = {"status": "waiting", "evals": [], "err": [], "t": [], "names": []}
            if os.path.exists(path):
                last_write = max(last_write, os.path.getmtime(path))
                info["status"] = "running"
            if rows:
                names = [k for k in rows[0] if k not in ("eval", "time_s", "rel_err")]
                info["names"] = names
                info["evals"] = [int(r["eval"]) for r in rows]
                info["t"] = [float(r["time_s"]) for r in rows]
                info["err"] = [float(r["rel_err"]) for r in rows]
                i = min(range(len(rows)), key=lambda k: info["err"][k])
                info["best_params"] = {n: float(rows[i][n]) for n in names}
            r = results.get(m)
            if r and "mc_err" in r:
                info["status"] = "done"
                info["final_err"] = r["mc_err"]
                info["check_err"] = r.get("err_check")
                info["fo_err"] = r.get("fo_err")
                info["params"] = r.get("params")
                if info["t"]:
                    durations.append((tag, info["t"][-1] / 60))
            elif r and "error" in r:
                info["status"] = "error"
                info["error"] = r["error"].strip().splitlines()[-1]
            models[m] = info
        status = "waiting"
        if any(v["status"] in ("running", "done", "error") for v in models.values()):
            status = "running"
        if all(v["status"] in ("done", "error") for v in models.values()):
            status = "done"
        blocks.append(dict(tag=tag, title=title, budget=budget, status=status, models=models,
                           start=starts[b].strftime("%H:%M") if b in starts else None))

    # durée attendue d'un modèle : moyenne des modèles finis (bloc long), sinon moitié du budget
    full_d = [d for tag, d in durations if tag.startswith("full")]
    mean_full = sum(full_d) / len(full_d) if full_d else None
    remaining_min, done_units, total_units = 0.0, 0.0, 0.0
    for blk in blocks:
        for m, info in blk["models"].items():
            exp = min(blk["budget"], (mean_full if mean_full else blk["budget"] / 2) *
                      (0.5 if blk["tag"].startswith("short") else 1.0) *
                      (1.5 if (m == "two" or "libre" in blk["tag"]) else 1.0))
            total_units += 1
            if info["status"] in ("done", "error"):
                done_units += 1
            elif info["status"] == "running":
                el = info["t"][-1] / 60 if info["t"] else 0.0
                frac = min(0.95, el / exp) if exp else 0.0
                done_units += frac
                remaining_min += max(exp - el, 1.0)
            else:
                remaining_min += exp
    eta = dt.datetime.now() + dt.timedelta(minutes=remaining_min)
    finished = all(b["status"] == "done" for b in blocks)
    return dict(
        now=dt.datetime.now().strftime("%H:%M:%S"),
        launched=starts[0].strftime("%H:%M") if 0 in starts else None,
        finished=finished,
        progress=1.0 if finished else (done_units / total_units if total_units else 0.0),
        eta=None if finished else eta.strftime("%H:%M"),
        eta_day=None if finished else ("demain" if eta.date() > dt.date.today() else "aujourd'hui"),
        last_write_age=(now - last_write) if last_write else None,
        period=PERIOD,
        blocks=blocks,
    )


HTML = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta http-equiv="refresh" content="__PERIOD__">
<title>Grand Prix Volterra-Bergomi</title>
<style>
:root{--bg:#0d1117;--card:#161b22;--line:#30363d;--txt:#e6edf3;--mut:#8b949e;
--one:#f2cc60;--two:#58a6ff;--path:#3fb950;--rough:#f78166;--ok:#3fb950;--bad:#f85149}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1200px 600px at 20% -10%,#1f2a44 0,var(--bg) 60%);
color:var(--txt);font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:28px}
h1{margin:0;font-size:30px;letter-spacing:.5px}h1 span{background:linear-gradient(90deg,#f2cc60,#f78166,#58a6ff);
-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--mut);margin:4px 0 22px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.card h2{margin:0 0 12px;font-size:16px;color:var(--mut);font-weight:600;letter-spacing:.3px}
.kpis{display:flex;gap:26px;flex-wrap:wrap}.kpi b{display:block;font-size:28px}.kpi small{color:var(--mut)}
.bar{height:14px;background:#0b0f14;border:1px solid var(--line);border-radius:99px;overflow:hidden;margin-top:14px}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#f2cc60,#f78166,#bc8cff,#58a6ff);
background-size:300% 100%;animation:flow 6s linear infinite}
@keyframes flow{to{background-position:300% 0}}
.pulse{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
.alive{background:var(--ok);box-shadow:0 0 0 0 rgba(63,185,80,.7);animation:p 1.6s infinite}
.dead{background:var(--bad)}@keyframes p{70%{box-shadow:0 0 0 10px rgba(63,185,80,0)}100%{box-shadow:0 0 0 0 rgba(63,185,80,0)}}
.lane{position:relative;height:46px;border-bottom:1px dashed var(--line);margin:2px 0}
.lane .name{position:absolute;left:0;top:13px;width:70px;color:var(--mut);font-weight:600}
.lane .track{position:absolute;left:78px;right:96px;top:22px;height:2px;background:#21262d}
.lane .runner{position:absolute;top:6px;font-size:26px;transition:left 1s;transform:translateX(-50%)}
.lane .flag{position:absolute;right:76px;top:9px;font-size:20px}
.lane .val{position:absolute;right:0;top:12px;width:72px;text-align:right;font-variant-numeric:tabular-nums}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{white-space:nowrap;padding:7px 6px;border-bottom:1px solid var(--line);text-align:left}td:first-child{white-space:normal}th{color:var(--mut);font-weight:600;font-size:13px}
.pill{padding:2px 9px;border-radius:99px;font-size:12px;font-weight:600}
.done{background:#12361f;color:#56d364}.running{background:#3b2e0a;color:#f2cc60}.waiting{background:#21262d;color:var(--mut)}.error{background:#4a1717;color:#ff7b72}
.blocks{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}.blk{flex:1;min-width:150px;border:1px solid var(--line);border-radius:10px;padding:8px 10px}
.blk.cur{border-color:#f2cc60;box-shadow:0 0 18px rgba(242,204,96,.25)}.blk small{color:var(--mut)}
.dots{margin-top:6px;letter-spacing:3px}
svg text{fill:var(--mut);font-size:11px}.legend span{margin-right:14px;font-weight:600}
.podium{display:flex;align-items:flex-end;justify-content:center;gap:10px;height:170px;margin-top:8px}
.step{width:92px;text-align:center;border-radius:10px 10px 0 0;padding-top:8px;font-weight:700}
.step .e{font-size:30px;display:block}.foot{color:var(--mut);margin-top:22px;font-size:13px}
.note{color:var(--mut);font-size:13px;margin-top:10px}
</style></head><body>
<h1>🏁 <span>Grand Prix Volterra-Bergomi</span></h1>
<div class="sub" id="sub"></div>
<div class="grid">
  <div class="card" style="grid-column:1/-1"><h2>Course générale</h2>
    <div class="kpis" id="kpis"></div><div class="bar"><i id="pbar"></i></div>
    <div class="blocks" id="blocks"></div></div>
  <div class="card"><h2 id="raceTitle">Course en cours</h2><div id="race"></div>
    <div class="note">Plus le coureur avance, plus son erreur a baissé depuis le départ. 🏁 = calibration terminée.</div></div>
  <div class="card"><h2>Convergence (meilleure erreur)</h2><div class="legend" id="legend"></div><div id="chart"></div></div>
  <div class="card"><h2 id="podTitle">Podium</h2><div id="podium"></div><div class="note" id="podNote"></div></div>
  <div class="card"><h2>Classement par bloc (erreur de contrôle)</h2><div id="table"></div></div>
</div>
<div class="foot" id="foot"></div>
<script>
const D = __DATA__;
const COL={one:"var(--one)",two:"var(--two)",path:"var(--path)",rough:"var(--rough)"};
const EMO={one:"⚡",two:"🚀",path:"🧭",rough:"🪨"};
const P1={one:"S_exp 11 %",two:"S_2exp 1,5 %",path:"S_shifted 2,7 %",rough:"S_frac 10 %"};
const pct=x=>x==null?"–":(100*x).toFixed(1).replace(".",",")+" %";
const $=id=>document.getElementById(id);
const fmtMin=s=>s>=3600?Math.floor(s/3600)+" h "+String(Math.round(s%3600/60)).padStart(2,"0"):Math.round(s/60)+" min";

// en-tête
const alive=D.last_write_age!=null&&D.last_write_age<240;
$("sub").innerHTML=(D.finished?"🎉 Toutes les calibrations sont terminées.":
 `<span class="pulse ${alive?"alive":"dead"}"></span>${alive?"Le calcul tourne":"Pas d'écriture depuis "+fmtMin(D.last_write_age||0)+" : vérifier le terminal"}`)+
 ` · lancé à ${D.launched||"?"} · page générée à ${D.now}, rechargement toutes les ${D.period} s`;
const cur=D.blocks.find(b=>b.status==="running")||D.blocks.filter(b=>b.status==="done").slice(-1)[0]||D.blocks[0];
const nDone=D.blocks.reduce((a,b)=>a+Object.values(b.models).filter(m=>m.status==="done").length,0);
$("kpis").innerHTML=`<div class="kpi"><b>${Math.round(100*D.progress)} %</b><small>avancement</small></div>
<div class="kpi"><b>${nDone} / ${4*D.blocks.length}</b><small>calibrations finies</small></div>
<div class="kpi"><b>${D.finished?"✔":D.eta}</b><small>${D.finished?"terminé":"fin estimée ("+D.eta_day+")"}</small></div>
<div class="kpi"><b>${D.blocks.indexOf(cur)+1} / ${D.blocks.length}</b><small>bloc en cours</small></div>`;
$("pbar").style.width=(100*D.progress).toFixed(1)+"%";
$("blocks").innerHTML=D.blocks.map(b=>`<div class="blk ${b===cur&&!D.finished?"cur":""}"><span class="pill ${b.status}">${
 {done:"fini",running:"en cours",waiting:"en attente"}[b.status]}</span> <small>${b.start?"départ "+b.start:""}</small><br>${b.title}
 <div class="dots">${Object.entries(b.models).map(([m,v])=>v.status==="done"?EMO[m]:v.status==="running"?"⏳":v.status==="error"?"💥":"·").join(" ")}</div></div>`).join("");

// course du bloc courant
$("raceTitle").textContent="Course en cours : "+cur.title;
$("race").innerHTML=Object.entries(cur.models).map(([m,v])=>{
  let x=0,val="en attente";
  if(v.err.length){const e0=v.err[0],b=Math.min(...v.err);x=e0>0?Math.max(0,Math.min(.92,(e0-b)/e0*1.4)):0;val=pct(v.status==="done"&&v.check_err!=null?v.check_err:b);}
  if(v.status==="done")x=1; if(v.status==="error"){val="erreur";}
  const left=`calc(78px + (100% - 174px)*${x})`;
  return `<div class="lane"><div class="name" style="color:${COL[m]}">${m}</div><div class="track"></div>
  <div class="runner" style="left:${left}">${v.status==="error"?"💥":EMO[m]}</div><div class="flag">🏁</div>
  <div class="val">${val}</div></div>`;}).join("");

// convergence du bloc courant (SVG, échelle log)
(function(){
  const W=420,H=230,L=44,R=10,T=10,B=28,series=Object.entries(cur.models).filter(([m,v])=>v.err.length);
  if(!series.length){$("chart").innerHTML='<div class="note">Pas encore de données.</div>';return;}
  const best=a=>a.reduce((o,e,i)=>(o.push(i?Math.min(o[i-1],e):e),o),[]);
  const all=series.flatMap(([m,v])=>best(v.err)),maxN=Math.max(...series.map(([m,v])=>v.err.length));
  let lo=Math.log10(Math.min(...all)*0.9),hi=Math.log10(Math.max(...all)*1.1);if(hi-lo<.2){hi+=.1;lo-=.1}
  const X=i=>L+(W-L-R)*i/Math.max(1,maxN-1),Y=e=>T+(H-T-B)*(hi-Math.log10(e))/(hi-lo);
  let s=`<svg viewBox="0 0 ${W} ${H}" width="100%">`;
  for(let k=Math.ceil(lo*4)/4;k<=hi;k+=.25){const y=Y(10**k);s+=`<line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="#21262d"/><text x="4" y="${y+4}">${pct(10**k)}</text>`;}
  s+=`<text x="${W/2}" y="${H-6}" text-anchor="middle">évaluations</text>`;
  for(const [m,v] of series){const b=best(v.err);s+=`<polyline fill="none" stroke="${COL[m]}" stroke-width="2.2" points="${b.map((e,i)=>X(i)+","+Y(e)).join(" ")}"/>`;
    const i=b.length-1;s+=`<circle cx="${X(i)}" cy="${Y(b[i])}" r="4" fill="${COL[m]}"><animate attributeName="r" values="3;6;3" dur="1.5s" repeatCount="indefinite"/></circle>`;}
  $("chart").innerHTML=s+"</svg>";
  $("legend").innerHTML=series.map(([m,v])=>`<span style="color:${COL[m]}">${EMO[m]} ${m} : ${v.err.length} éval.</span>`).join("");
})();

// podium : premier bloc complet sinon bloc courant, sur l'erreur de contrôle
(function(){
  const b=D.blocks.find(x=>x.status==="done")||cur;
  const fin=Object.entries(b.models).filter(([m,v])=>v.status==="done").sort((a,c)=>(a[1].check_err??a[1].final_err)-(c[1].check_err??c[1].final_err));
  $("podTitle").textContent="Podium : "+b.title;
  if(!fin.length){$("podium").innerHTML='<div class="note">Le podium s\'affichera dès qu\'un modèle aura fini.</div>';return;}
  const order=[1,0,2].filter(i=>i<fin.length),h={0:150,1:115,2:90},medal=["🥇","🥈","🥉"];
  $("podium").innerHTML=`<div class="podium">${order.map(i=>{const [m,v]=fin[i];return `<div class="step" style="height:${h[i]}px;background:linear-gradient(180deg,${COL[m]},transparent)">
   <span class="e">${medal[i]}</span>${EMO[m]} ${m}<br><small>${pct(v.check_err??v.final_err)}</small></div>`}).join("")}</div>`;
  $("podNote").innerHTML=(fin.length>3?`4e : ${EMO[fin[3][0]]} ${fin[3][0]} (${pct(fin[3][1].check_err)}). `:"")+
   "Rappel de la partie 1 (formules) : "+Object.entries(P1).map(([m,t])=>`${m} ≈ ${t}`).join(", ")+".";
})();

// tableau par bloc
$("table").innerHTML="<table><tr><th>bloc</th>"+["one","two","path","rough"].map(m=>`<th style="color:${COL[m]}">${m}</th>`).join("")+"</tr>"+
 D.blocks.map(b=>`<tr><td>${b.title}</td>`+["one","two","path","rough"].map(m=>{const v=b.models[m];
   if(v.status==="done")return `<td title="erreur sur la graine de calibration : ${pct(v.final_err)} · params : ${Object.entries(v.params||{}).map(([k,x])=>k+"="+(+x).toFixed(3)).join(", ")}">${pct(v.check_err)}</td>`;
   if(v.status==="running")return `<td>⏳ ${v.err.length?pct(Math.min(...v.err)):""}</td>`;
   if(v.status==="error")return `<td title="${v.error}">💥</td>`;return "<td>·</td>";}).join("")+"</tr>").join("")+"</table>"+
 '<div class="note">Erreur relative moyenne réévaluée avec une autre graine et 160 000 trajectoires. Survolez une case pour les paramètres.</div>';
$("foot").textContent="Généré par dashboard.py à partir des fichiers calib_* du dossier results.";
</script></body></html>"""


def render():
    data = collect()
    html = HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__PERIOD__", str(PERIOD))
    tmp = "progress.html.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(html)
    os.replace(tmp, "progress.html")
    return data


if __name__ == "__main__":
    once = "--once" in sys.argv
    while True:
        try:
            d = render()
            print(f"[{d['now']}] progress.html mis à jour ({100 * d['progress']:.0f} %)", flush=True)
        except Exception as e:
            print("erreur :", e, flush=True)
        if once:
            break
        time.sleep(PERIOD)
