"""Figure fig_rho.pdf de la partie IV du rapport, à partir des résultats de calibration.

Usage (depuis partie4_calibration/) : python figures/rapport/fig_rho.py [dossier_resultats] [sortie.pdf]
Par défaut : results/ et figures/rapport/fig_rho.pdf.
"""
import json, os, sys, numpy as np, matplotlib
matplotlib.use("Agg")
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.argv.append(os.path.join(HERE, "..", "..", "results"))
if len(sys.argv) < 3: sys.argv.append(os.path.join(HERE, "fig_rho.pdf"))
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
D="/usr/share/texmf/fonts/opentype/public/tex-gyre/"   # police TeX Gyre Pagella (celle du rapport), si installée
try:
    for f in ["regular","italic","bold"]: fm.fontManager.addfont(D+f"texgyrepagella-{f}.otf")
    FONT = "TeX Gyre Pagella"
except (FileNotFoundError, OSError):
    FONT = "serif"
plt.rcParams.update({"font.family":FONT,"mathtext.fontset":"cm","font.size":10,
  "axes.spines.top":False,"axes.spines.right":False})
src=sys.argv[1]
L=lambda t: json.load(open(f"{src}/calib_results_{t}.json"))["results"]
A,B=L("full_rho0.7_cond"),L("full_rholibre_cond")
M=["rough","path","one","two"]; lab={"rough":"rough","path":"path","one":"one-factor","two":"two-factor"}
x=np.arange(4); w=0.36
fig,ax=plt.subplots(figsize=(4.2,2.4))
a=[100*A[m]["err_check"] for m in M]; b=[100*B[m]["err_check"] for m in M]
ax.bar(x-w/2,a,w,color="#a9c4e4",label=r"$\rho=-0{,}7$ fixé")
bb=ax.bar(x+w/2,b,w,color="#2b6cb0",label=r"$\rho$ libre")
for i,m in enumerate(M):
    r=B[m]["params"]["rho"]
    ax.text(x[i]+w/2,b[i]+0.15,(r"$\rho=%.2f$"%r).replace(".","{,}"),ha="center",va="bottom",fontsize=8)
ax.set_xticks(x); ax.set_xticklabels([lab[m] for m in M])
ax.set_ylabel("erreur de contrôle (%)"); ax.yaxis.grid(True,color="#e5e5e5"); ax.set_axisbelow(True)
ax.legend(frameon=False,fontsize=9)
fig.tight_layout(); fig.savefig(sys.argv[2])
