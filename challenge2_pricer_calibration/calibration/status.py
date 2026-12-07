"""État d'avancement des calibrations, lu dans results/ (bibliothèque standard uniquement).

Usage : python status.py
"""
import csv, glob, json, os, time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
if os.path.exists("logs/run_all.log"):
    print(open("logs/run_all.log", encoding="utf-8", errors="replace").read().strip())
print()
for f in sorted(glob.glob("logs/calib_log_*.csv"), key=os.path.getmtime):
    rows = list(csv.DictReader(open(f)))
    if not rows:
        print(f"{f}: démarré, aucune évaluation"); continue
    best = min(rows, key=lambda r: float(r["rel_err"]))
    age = time.time() - os.path.getmtime(f)
    params = {k: round(float(v), 4) for k, v in best.items() if k not in ("eval", "time_s", "rel_err")}
    print(f"{os.path.basename(f)[10:-4]:28s} {len(rows):4d} éval. | {float(rows[-1]['time_s'])/60:5.1f} min | "
          f"meilleure erreur {float(best['rel_err']):.4f} {params} | dernière écriture il y a {age/60:.1f} min")
print()
for f in sorted(glob.glob("calib_results_*.json")):
    if "test" in f: continue
    d = json.load(open(f))
    for m, r in d["results"].items():
        if "mc_err" in r:
            print(f"FINAL {d['tag']:16s} {m:6s} err {r['mc_err']:.4f} (contrôle {r.get('err_check', float('nan')):.4f}) "
                  f"{ {k: round(v, 4) for k, v in r['params'].items()} }")
        elif "error" in r:
            print(f"ERREUR {d['tag']} {m}: {r['error'].splitlines()[-1]}")
