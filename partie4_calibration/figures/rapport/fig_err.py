"""Figure fig_err.pdf de la partie IV du rapport, à partir des résultats de calibration.

Usage (depuis partie4_calibration/) : python figures/rapport/fig_err.py [dossier_resultats] [sortie.pdf]
Par défaut : results/ et figures/rapport/fig_err.pdf.
"""
import json, os, sys, numpy as np, matplotlib
matplotlib.use("Agg")
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.argv.append(os.path.join(HERE, "..", "..", "results"))
if len(sys.argv) < 3: sys.argv.append(os.path.join(HERE, "fig_err.pdf"))
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
D="/usr/share/texmf/fonts/opentype/public/tex-gyre/"   # police TeX Gyre Pagella (celle du rapport), si installée
try:
    for f in ["regular","italic","bold"]: fm.fontManager.addfont(D+f"texgyrepagella-{f}.otf")
    FONT = "TeX Gyre Pagella"
except (FileNotFoundError, OSError):
    FONT = "serif"
plt.rcParams.update({"font.family":FONT,"mathtext.fontset":"cm","font.size":9.5,
  "axes.spines.top":False,"axes.spines.right":False})
d=json.load(open(f"{sys.argv[1]}/calib_results_full_rholibre_cond.json"))
T=np.array(d["T"]); s=np.array(d["skew_mkt"]); R=d["results"]
M=["rough","path","one","two"]; lab={"rough":"rough","path":"path","one":"one-factor","two":"two-factor"}
col={"rough":"#d1495b","path":"#edae49","one":"#66a182","two":"#2b6cb0"}
F={m:np.array(R[m]["fit_check"]) for m in M}
tk=[1/52,1/12,0.25,1,2.5]; tl=["1 sem.","1 mois","3 mois","1 an","2,5 ans"]
fig,ax=plt.subplots(figsize=(7.2,2.3))
ax.axhspan(-2,2,color="#eeeeee",zorder=0,label="±2 %")
for m in M: ax.semilogx(T,100*(F[m]-s)/s,"-o",ms=2.5,lw=1.4,color=col[m],label=lab[m])
ax.axhline(0,color="black",lw=0.8); ax.axvline(0.25,color="#999999",ls=":",lw=1)
ax.text(0.26,-9.5,"changement de grille",fontsize=7.5,color="#777777")
ax.set_xticks(tk); ax.set_xticklabels(tl); ax.minorticks_off(); ax.set_ylabel("erreur relative (%)")
ax.legend(frameon=False,fontsize=8.5,ncol=5,loc="upper left")
fig.tight_layout(); fig.savefig(sys.argv[2])
