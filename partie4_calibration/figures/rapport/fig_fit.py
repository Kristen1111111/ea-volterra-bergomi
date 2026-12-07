"""Figure fig_fit.pdf de la partie IV du rapport, à partir des résultats de calibration.

Usage (depuis partie4_calibration/) : python figures/rapport/fig_fit.py [dossier_resultats] [sortie.pdf]
Par défaut : results/ et figures/rapport/fig_fit.pdf.
"""
import json, os, sys, numpy as np, matplotlib
matplotlib.use("Agg")
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2: sys.argv.append(os.path.join(HERE, "..", "..", "results"))
if len(sys.argv) < 3: sys.argv.append(os.path.join(HERE, "fig_fit.pdf"))
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
D="/usr/share/texmf/fonts/opentype/public/tex-gyre/"   # police TeX Gyre Pagella (celle du rapport), si installée
try:
    for f in ["regular","italic","bold"]: fm.fontManager.addfont(D+f"texgyrepagella-{f}.otf")
    FONT = "TeX Gyre Pagella"
except (FileNotFoundError, OSError):
    FONT = "serif"
plt.rcParams.update({"font.family":FONT,"mathtext.fontset":"cm","font.size":9,
  "axes.spines.top":False,"axes.spines.right":False})
d=json.load(open(f"{sys.argv[1]}/calib_results_full_rholibre_cond.json"))
T=np.array(d["T"]); s=np.array(d["skew_mkt"]); R=d["results"]
M=["rough","path","one","two"]; lab={"rough":"rough","path":"path","one":"one-factor","two":"two-factor"}
col={"rough":"#d1495b","path":"#edae49","one":"#66a182","two":"#2b6cb0"}
F={m:np.array(R[m]["fit_check"]) for m in M}
err={m:100*np.mean(np.abs(F[m]-s)/s) for m in M}
fmt=lambda v:f"{v:.1f}".replace(".",",")
sh=T<=1/12; lo=T>=0.5
fig,axs=plt.subplots(2,2,figsize=(7.2,5.2))
for ax,m in zip(axs.flat,M):
    ax.loglog(T,s,"o",ms=3,color="#888888",label="marché"); ax.loglog(T,F[m],"-",lw=1.8,color=col[m],label="modèle")
    ax.set_title(f"{lab[m]} : erreur moyenne {fmt(err[m])} %",fontsize=10)
    ax.set_xticks([1/52,1/12,0.25,1,2.5]); ax.set_xticklabels(["1 sem.","1 mois","3 mois","1 an","2,5 ans"],fontsize=8); ax.minorticks_off()
    ax.set_yticks([0.2,0.5,1,1.4]); ax.set_yticklabels(["0,2","0,5","1","1,4"])
    ax.set_xlim(0.015,3.2); ax.set_ylim(0.13,6)
    # zoom court : en haut à droite
    i1=ax.inset_axes([0.08,0.08,0.40,0.36])
    i1.loglog(T[sh]*52,s[sh],"o",ms=2.6,color="#888888"); i1.loglog(T[sh]*52,F[m][sh],"-",lw=1.5,color=col[m]); i1.minorticks_off()
    i1.set_ylim(1.0,1.48); i1.set_xticks([1,2,4]); i1.set_xticklabels(["1","2","4 sem."],fontsize=7)
    i1.set_yticks([1.0,1.2,1.4]); i1.set_yticklabels(["1","1,2","1,4"],fontsize=7); i1.set_title("< 1 mois",fontsize=7.5,pad=2)
    # zoom long : en bas à gauche
    i2=ax.inset_axes([0.58,0.58,0.40,0.36])
    i2.loglog(T[lo],s[lo],"o",ms=2.6,color="#888888"); i2.loglog(T[lo],F[m][lo],"-",lw=1.5,color=col[m]); i2.minorticks_off()
    i2.set_ylim(0.15,0.45); i2.set_xticks([0.5,1,2.5]); i2.set_xticklabels(["0,5","1","2,5 ans"],fontsize=7)
    i2.set_yticks([0.2,0.3,0.4]); i2.set_yticklabels(["0,2","0,3","0,4"],fontsize=7); i2.set_title("> 6 mois",fontsize=7.5,pad=2)
    for i in (i1,i2):
        for sp in i.spines.values(): sp.set_visible(True); sp.set_color("#aaaaaa")
        i.tick_params(length=2,pad=1)
    ax.add_patch(plt.Rectangle((T[sh].min()*0.93,1.0),T[sh].max()*1.07-T[sh].min()*0.93,0.48,fill=False,ec="#aaaaaa",lw=0.8,ls="--"))
    ax.add_patch(plt.Rectangle((T[lo].min()*0.93,0.15),T[lo].max()*1.07-T[lo].min()*0.93,0.30,fill=False,ec="#aaaaaa",lw=0.8,ls="--"))
axs[0,0].set_ylabel("|skew ATM|"); axs[1,0].set_ylabel("|skew ATM|")
fig.tight_layout(h_pad=1.5,w_pad=2); fig.savefig(""+sys.argv[2]+"",dpi=130)
