"""Calibration des 4 modèles Volterra-Bergomi sur le skew ATM moyen du SPX (partie IV du rapport).

Usage (depuis n'importe quel dossier) :
    python run_calibration.py --test        # chronomètre une évaluation par modèle, puis s'arrête
    python run_calibration.py               # calibration complète (budget de temps par modèle)
    python run_calibration.py --estimator cond --free_rho --N 80000 --minutes 30
Les lancements utilisés pour le rapport sont dans run_all.bat et run_all_cond.bat.

Choix :
- rho fixé (au premier ordre le skew ne dépend que de rho*eta) ; xi0 plat = 0.04 ;
- deux grilles : courte (T <= 0.25, n_short pas) et longue (T jusqu'à 2.5, n_long pas),
  pour avoir assez de pas de log-Euler avant les maturités courtes (cf. question 6.2) ;
- schéma 'exact' (Cholesky joint) ; aléas fixés (même graine à chaque évaluation) ;
- objectif : erreur relative moyenne sur |skew|, la métrique de la partie I ;
- point de départ : calibration de la formule au premier ordre (instantanée).
Entrée  : ../data/skew_market_<plage>.csv (skew ATM moyen du SPX, partie I).
Sorties : results/logs/calib_log_<tag>_<modele>.csv (chaque évaluation, écrite au fil de l'eau),
          results/calib_results_<tag>.json (meilleurs paramètres),
          results/calib_fit_<tag>.csv (skew modèle vs marché).
"""
import sys, time, json, csv, argparse, traceback
import numpy as np
from scipy.optimize import minimize, least_squares
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "..", "data")   # données partagées avec la partie I
RES_DIR = os.path.join(HERE, "results")
LOG_DIR = os.path.join(RES_DIR, "logs")
os.makedirs(LOG_DIR, exist_ok=True)
sys.path.insert(0, os.path.join(HERE, "..", "partie3_pricer"))   # vb_pricer_lib.py (partie III)
from vb_pricer_lib import factor_matrices, simulate_logS, atm_skew, skew_first_order, simulate_cond, atm_skew_cond

ap = argparse.ArgumentParser()
ap.add_argument("--test", action="store_true")
ap.add_argument("--rho", type=float, default=-0.7)
ap.add_argument("--N", type=int, default=40000)
ap.add_argument("--n_short", type=int, default=400)
ap.add_argument("--n_long", type=int, default=400)
ap.add_argument("--minutes", type=float, default=40.0, help="budget de temps par modèle")
ap.add_argument("--models", default="one,two,path,rough")
ap.add_argument("--range", default="full", choices=["full", "short"], help="full : 1 sem.-2,5 ans ; short : 1 sem.-2 mois")
ap.add_argument("--tag", default="")
ap.add_argument("--estimator", default="plain", choices=["plain", "cond"], help="cond : Monte-Carlo conditionnel (Romano-Touzi)")
ap.add_argument("--hfac", type=float, default=0.05, help="demi-largeur des strikes du skew : h = hfac*sqrt(T)")
ap.add_argument("--free_rho", action="store_true", help="calibrer aussi rho dans [-0.99, -0.01]")
ap.add_argument("--check_N", type=int, default=160000, help="N de la réévaluation finale (autre graine)")
args = ap.parse_args()

XI0, RHO, SEED = 0.04, args.rho, 12345
T_SHORT, T_LONG = 0.25, 2.5

mkt = np.loadtxt(os.path.join(DATA_DIR, f"skew_market_{args.range}.csv"), delimiter=",", skiprows=1)
TAG = args.tag or (f"{args.range}_rholibre" if args.free_rho else f"{args.range}_rho{abs(args.rho):g}") + ("_cond" if args.estimator == "cond" else "")
T_mkt, S_mkt = mkt[:, 0], mkt[:, 1]
short = T_mkt <= T_SHORT

def grid_idx(Tq, Tmax, n):
    dt = Tmax / n
    return np.clip(np.rint(Tq / dt).astype(int), 1, n), dt

IDX_S, DT_S = grid_idx(T_mkt[short], T_SHORT, args.n_short)
IDX_L, DT_L = grid_idx(T_mkt[~short], T_LONG, args.n_long)

# paramètres libres par modèle : noms, bornes
SPEC = {
    "rough": (["eta", "H"],          [(1e-3, 5.0), (0.005, 0.5)]),
    "path":  (["eta", "H"],          [(1e-3, 5.0), (-2.0, 0.5)]),
    "one":   (["eta", "H"],          [(1e-4, 20.0), (-3.0, 0.45)]),
    "two":   (["eta", "H", "eta_l"], [(1e-4, 20.0), (-3.0, 0.45), (1e-4, 20.0)]),
}

if args.free_rho:
    for _m in SPEC:
        SPEC[_m] = (SPEC[_m][0] + ["rho"], SPEC[_m][1] + [(-0.99, -0.01)])

def to_p(model, x):
    return dict(zip(SPEC[model][0], x))

def model_skew(model, x, N=None, seed=None):
    N = N or args.N
    seed = SEED if seed is None else seed
    p = to_p(model, x)
    out = np.empty_like(T_mkt)
    for Tmax, n, idx, dt, mask in [(T_SHORT, args.n_short, IDX_S, DT_S, short),
                                   (T_LONG, args.n_long, IDX_L, DT_L, ~short)]:
        if mask.sum() == 0:
            continue
        u = np.unique(idx)
        A, B, v, t = factor_matrices(model, p, Tmax, n, "exact")
        rho_ = p.get("rho", RHO)
        if args.estimator == "cond":
            L1, I = simulate_cond(A, B, v, Tmax, n, XI0, rho_, N, seed=seed, mat_idx=u)
            sk = {i: abs(atm_skew_cond(L1[:, j], I[:, j], i * dt, rho_, h=args.hfac * np.sqrt(i * dt))[0])
                  for j, i in enumerate(u)}
        else:
            L, _ = simulate_logS(A, B, v, Tmax, n, XI0, rho_, N, seed=seed, mat_idx=u)
            sk = {i: abs(atm_skew(L[:, j], i * dt, h=args.hfac * np.sqrt(i * dt))[0]) for j, i in enumerate(u)}
        out[mask] = [sk[i] for i in idx]
    return out

def rel_err(s_model):
    return float(np.mean(np.abs(s_model - S_mkt) / S_mkt))

def first_order_start(model):
    names, bnds = SPEC[model]
    lo, hi = np.array([b[0] for b in bnds]), np.array([b[1] for b in bnds])
    def res(x):
        p = to_p(model, x)
        return (np.abs(skew_first_order(model, p, p.get("rho", RHO), T_mkt)) - S_mkt) / S_mkt
    best = None
    for H0 in ([0.1, 0.3] if model == "rough" else [-0.5, 0.0, 0.3]):
        x0 = np.clip(np.array([0.5, H0] + ([0.5] if model == "two" else []) + ([RHO] if args.free_rho else [])), lo + 1e-6, hi - 1e-6)
        r = least_squares(res, x0, bounds=(lo, hi))
        if best is None or r.cost < best.cost:
            best = r
    return best.x, float(np.mean(np.abs(best.fun)))

class Budget(Exception):
    pass

def run_model(model, x0, fo_err, e0):
    f = open(os.path.join(LOG_DIR, f"calib_log_{TAG}_{model}.csv"), "w", newline="")
    w = csv.writer(f); w.writerow(["eval", "time_s"] + SPEC[model][0] + ["rel_err"])
    state = {"k": 0, "best": (e0, x0.copy()), "t0": time.time()}
    def obj(x):
        if time.time() - state["t0"] > args.minutes * 60:
            raise Budget()
        e = rel_err(model_skew(model, x))
        state["k"] += 1
        w.writerow([state["k"], round(time.time() - state["t0"], 1)] + list(np.round(x, 6)) + [round(e, 6)]); f.flush()
        if e < state["best"][0]:
            state["best"] = (e, x.copy())
        return e
    names, bnds = SPEC[model]
    try:
        minimize(obj, x0, method="Nelder-Mead", bounds=bnds,
                 options=dict(xatol=1e-3, fatol=1e-4, maxfev=10000,
                              initial_simplex=np.vstack([x0] + [x0 + np.eye(len(x0))[i] * np.maximum(0.15 * np.abs(x0[i]), 0.05)
                                                                 for i in range(len(x0))])))
    except Budget:
        print(f"[{model}] budget de temps atteint", flush=True)
    f.close()
    e_best, x_best = state["best"]
    fit = model_skew(model, x_best)
    # contrôle : réévaluation avec une autre graine et plus de trajectoires (sur-ajustement au bruit ?)
    check = model_skew(model, x_best, N=args.check_N, seed=SEED + 1)
    e_check = rel_err(check)
    results[model] = dict(fo_params=to_p(model, x0), fo_err=fo_err, mc_err_at_start=e0,
                          params=to_p(model, x_best), mc_err=e_best, n_evals=state["k"],
                          fit=fit.tolist(), err_check=e_check, fit_check=check.tolist())
    print(f"[{model}] FINAL : {to_p(model, x_best)}  erreur rel. moyenne = {e_best:.4f}  (contrôle autre graine : {e_check:.4f})  ({state['k']} évaluations)", flush=True)

results = {}
models = args.models.split(",")
for model in models:
    try:
        x0, fo_err = first_order_start(model)
        print(f"[{model}] premier ordre : {to_p(model, x0)}  erreur rel. moyenne = {fo_err:.4f}", flush=True)
        t0 = time.time()
        e0 = rel_err(model_skew(model, x0))
        dt_eval = time.time() - t0
        print(f"[{model}] MC au point de départ : erreur = {e0:.4f}  ({dt_eval:.1f} s par évaluation)", flush=True)
        if args.test:
            results[model] = dict(fo_params=to_p(model, x0), fo_err=fo_err, mc_err_at_start=e0, sec_per_eval=dt_eval)
        else:
            run_model(model, x0, fo_err, e0)

    except Exception:
        traceback.print_exc()
        results[model] = {"error": traceback.format_exc()}
    with open(os.path.join(RES_DIR, f"calib_results_test_{TAG}.json" if args.test else f"calib_results_{TAG}.json"), "w") as g:
        json.dump(dict(tag=TAG, range=args.range, estimator=args.estimator, hfac=args.hfac, rho=RHO, xi0=XI0, N=args.N, n_short=args.n_short, n_long=args.n_long,
                       T=T_mkt.tolist(), skew_mkt=S_mkt.tolist(), results=results), g, indent=1, default=float)

if not args.test:
    with open(os.path.join(RES_DIR, f"calib_fit_{TAG}.csv"), "w", newline="") as g:
        w = csv.writer(g)
        ms = [m for m in models if "fit" in results.get(m, {})]
        w.writerow(["T", "skew_mkt"] + ms)
        for i in range(len(T_mkt)):
            w.writerow([T_mkt[i], S_mkt[i]] + [results[m]["fit"][i] for m in ms])
print(f"terminé ({TAG})", flush=True)
