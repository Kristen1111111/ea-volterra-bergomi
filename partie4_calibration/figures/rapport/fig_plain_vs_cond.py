"""Figure fig_plain_vs_cond.pdf de la partie IV du rapport, à partir des résultats de calibration.

Usage (depuis partie4_calibration/) : python figures/rapport/fig_plain_vs_cond.py [dossier_resultats] [sortie.pdf]
Par défaut : results/ et figures/rapport/fig_plain_vs_cond.pdf.
"""
import json, os, sys, numpy as np, matplotlib
matplotlib.use("Agg")
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.argv.append(os.path.join(HERE, "..", "..", "results"))
if len(sys.argv) < 3: sys.argv.append(os.path.join(HERE, "fig_plain_vs_cond.pdf"))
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
def load(t): return json.load(open(f"{src}/calib_results_{t}.json"))["results"]
pairs=[("full_rho0.7","full_rho0.7_cond","Plage complète, $\\rho=-0{,}7$"),
       ("short_rho0.7","short_rho0.7_cond","Plage courte, $\\rho=-0{,}7$")]
M=["rough","path","one","two"]; lab={"rough":"rough","path":"path","one":"one-factor","two":"two-factor"}
N={"plain":"Estimateur direct","cond":"Estimateur conditionnel"}
C={"plain":"#8a8f98","cond":"#2b6cb0"}
fig,axes=plt.subplots(1,2,figsize=(7.2,3.3),sharey=True)
x=np.arange(4); w=0.2
for ax,(p,c,title) in zip(axes,pairs):
    for j,(tag,est) in enumerate([(p,"plain"),(c,"cond")]):
        R=load(tag)
        cal=[100*R[m]["mc_err"] for m in M]; chk=[100*R[m]["err_check"] for m in M]
        off=(-1.5+2*j)*w
        ax.bar(x+off,cal,w,color=C[est],alpha=0.35,edgecolor=C[est],label=f"{N[est]}, erreur d'optimisation")
        ax.bar(x+off+w,chk,w,color=C[est],label=f"{N[est]}, erreur de contrôle")
    ax.set_xticks(x); ax.set_xticklabels([lab[m] for m in M]); ax.set_title(title,fontsize=10)
    ax.yaxis.grid(True,color="#e5e5e5"); ax.set_axisbelow(True)
axes[0].set_ylabel("erreur relative moyenne (%)")
h,l=axes[0].get_legend_handles_labels()
fig.legend(h,l,ncol=2,loc="lower center",frameon=False,fontsize=8.5,bbox_to_anchor=(0.5,-0.02))
fig.tight_layout(rect=(0,0.15,1,1))
fig.savefig(sys.argv[2])
