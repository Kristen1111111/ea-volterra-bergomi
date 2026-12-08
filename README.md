<div align="center">

# Modèles de Volterra-Bergomi et structure par terme du skew ATM du S&P 500

**Projet 3 de l'EA *Finance quantitative : modèles, données et apprentissage* (APM_51180)**
École polytechnique, 2026-27, encadré par Eduardo Abi Jaber

Matthis Moraisin · Kristen Boitier · Jules Steinmann · Justin Hillard

### [📄 Lire le rapport final (PDF)](rapport/rapport_projet3_volterra_bergomi.pdf)

[Résumé](#résumé) · [Résultats](#résultats) · [Organisation du code](#organisation-du-code) · [Reproduire](#reproduire) · [Sources LaTeX](rapport/sources)

</div>

---

## Résumé

Nous comparons quatre modèles de volatilité de Volterra-Bergomi, qui ne diffèrent que par leur noyau (rough, path-dependent, one-factor et two-factor), sur la structure par terme du skew ATM moyen du SPX, de une semaine à deux ans et demi. Au premier ordre en vol de vol, le skew de chaque modèle est une forme paramétrique simple : seules les formes à échelle de temps courte ajustent toute la plage, et la loi puissance du modèle rough échoue. Nous simulons ensuite le facteur gaussien de volatilité (Cholesky exact, schémas d'Euler), construisons un pricer Monte-Carlo exact pour la loi jointe du facteur et du brownien, et calibrons les quatre modèles complets. Les effets non linéaires en vol de vol rapprochent les noyaux, à des erreurs de 1,6 à 3,0 % ; le two-factor offre le meilleur compromis entre ajustement et coût numérique.

### Le modèle

Cadre d'Abi Jaber et Li (2025), *Volatility models in practice: Rough, Path-dependent or Markovian?* :

```math
dS_t = S_t\sqrt{V_t}\ dB_t,\qquad V_t=\xi_0(t)\exp\Big(X_t-\tfrac12\int_0^tK^2(s)\ ds\Big),\qquad X_t=\int_0^tK(t-s)\ dW_s
```

avec $B=\rho W+\sqrt{1-\rho^2}\ W^\perp$. Toute la dynamique est portée par le noyau $K$ :

| Modèle | Noyau $K(t)$ | Markovien |
|---|---|---|
| `rough` | $\eta\ t^{H-1/2}$ | non |
| `path` | $\eta\ (t+\varepsilon)^{H-1/2}$ | non |
| `one` | $\eta\ \varepsilon^{H-1/2}e^{-(1/2-H)t/\varepsilon}$ | oui |
| `two` | `one` $+\ \eta_\ell\ \varepsilon^{H_\ell-1/2}e^{-(1/2-H_\ell)t/\varepsilon}$ | oui (dimension 2) |

avec $\varepsilon=1/52$ et $H_\ell$ = 0,45.

## Résultats

**I. Formes paramétriques (premier ordre en vol de vol).** Erreur relative moyenne sur le skew ATM :

| Forme | Toute la plage | Hors échantillon |
|---|---|---|
| $S_{2\exp}$ (two-factor) | 1,0 % | 27,6 % |
| $S_{\mathrm{shifted}}$ (path) | 2,0 % | 3,4 % |
| $S_{\mathrm{frac}}$ (rough) | 9,0 % | 39,2 % |
| $S_{\exp}$ (one-factor) | 9,9 % | 36,5 % |

Aucune loi puissance pure ne tient sur toute la plage : la pente en log-log passe de -0,27 sur les maturités courtes à -0,53 sur les longues.

![Formes paramétriques ajustées au skew ATM du SPX](partie1_skew_empirique/figures/fig_I1_ajustements.png)

**IV. Calibration Monte-Carlo des modèles complets.** Toute la plage, estimateur conditionnel, $\rho$ libre ; erreur de contrôle sur une autre graine avec $N=160\ 000$ trajectoires :

| Modèle | Erreur | $\rho$ | $\eta$ | $H$ |
|---|---|---|---|---|
| `two` | **1,6 %** | -0,87 | 0,32 ($\eta_\ell$ = 2,61) | -0,16 |
| `rough` | 1,9 % | -0,76 | 2,71 | 0,30 |
| `path` | 2,8 % | -0,82 | 0,80 | -0,10 |
| `one` | 3,0 % | -0,76 | 5,10 | 0,39 |

![Skew ATM de marché contre les quatre modèles calibrés](docs/img/fig_fit.png)

**En bref.** Le two-factor est le meilleur compromis entre qualité d'ajustement et coût numérique, le path-dependent le plus robuste hors échantillon. Le rough ne doit son bon score qu'à un $H$ = 0,30 loin des valeurs rugueuses, et exige le simulateur exact en $O(n^3)$. Le tableau complet des 8 configurations est en annexe C du rapport et dans [`partie4_calibration/calibration_skew_atm.ipynb`](partie4_calibration/calibration_skew_atm.ipynb).

## Organisation du code

Le dépôt suit les quatre parties du rapport.

| Partie du rapport | Dossier | Point d'entrée |
|---|---|---|
| I. Skew ATM empirique | [`partie1_skew_empirique/`](partie1_skew_empirique) | [`market_stylized_facts.ipynb`](partie1_skew_empirique/market_stylized_facts.ipynb), [`partie1_skew_fits.ipynb`](partie1_skew_empirique/partie1_skew_fits.ipynb) |
| II. Simulation du facteur gaussien (Challenge 1) | [`partie2_simulation/`](partie2_simulation) | [`simulation_volterra_gaussien.ipynb`](partie2_simulation/simulation_volterra_gaussien.ipynb) |
| III. Pricer Monte-Carlo (Challenge 2) | [`partie3_pricer/`](partie3_pricer) | [`vb_pricer_lib.py`](partie3_pricer/vb_pricer_lib.py), [`pricer_volterra_bergomi.ipynb`](partie3_pricer/pricer_volterra_bergomi.ipynb) |
| IV. Calibration | [`partie4_calibration/`](partie4_calibration) | [`run_calibration.py`](partie4_calibration/run_calibration.py), [`calibration_skew_atm.ipynb`](partie4_calibration/calibration_skew_atm.ipynb) |
| Rapport | [`rapport/`](rapport) | [PDF](rapport/rapport_projet3_volterra_bergomi.pdf) et [sources LaTeX](rapport/sources) |

```
data/
    skew_market_full.csv, skew_market_short.csv     skew ATM moyen du SPX (1 semaine à 2,5 ans, ou à 2 mois), parties I et IV
partie1_skew_empirique/
    market_stylized_facts.ipynb                     rendements, VIX, données d'options, volatilité implicite
    partie1_skew_fits.ipynb                         formes S_exp, S_2exp, S_frac, S_shifted, test hors échantillon
    figures/                                        figures I.1, I.2, tableaux d'erreurs et de paramètres
partie2_simulation/
    simulation_volterra_gaussien.ipynb              Cholesky exact, schémas EULER 1, 2, 3
partie3_pricer/
    vb_pricer_lib.py                                noyaux, covariance exacte, schémas, pricer MC, skew ATM
    pricer_volterra_bergomi.ipynb                   sanity checks, biais, skew MC contre Bergomi-Guyon
    results/bias_n200.csv                           biais des schémas EULER contre le schéma exact
partie4_calibration/
    calibration_skew_atm.ipynb                      synthèse : skew marché contre modèles, tableau des 8 calibrations
    run_calibration.py                              calibration d'une configuration
    run_all.bat, run_all_cond.bat                   les 8 configurations lancées pour le rapport
    status.py, dashboard.py                         suivi de l'avancement des calculs
    results/                                        paramètres calibrés (json), skews ajustés (csv), logs
    figures/                                        figure de synthèse, figures du rapport et leurs scripts (rapport/)
rapport/
    rapport_projet3_volterra_bergomi.pdf            rapport final
    sources/                                        sources LaTeX et figures
```

## Méthode

1. **Skew ATM empirique (partie I).** Faits stylisés des rendements du S&P 500 (2015-2025) : clustering de volatilité, queues épaisses, effet de levier, lien avec le VIX ; inversion de Black-Scholes (Newton, bissection, Brent). Ajustement au skew ATM moyen du SPX des formes $S_{\exp}$, $S_{2\exp}$, $S_{\mathrm{frac}}$ et $S_{\mathrm{shifted}}$, skews au premier ordre des quatre noyaux, et test hors échantillon (ajusté sur les maturités courtes, prédit sur les longues).
2. **Simulation du facteur $X$ (partie II).** Cholesky sur la covariance exacte (formule hypergéométrique pour `rough`, formules fermées pour `one` et `two`, quadrature de Gauss-Legendre pour `path`), comparé aux schémas EULER 1, 2 et 3 : erreur sur la covariance, moments Monte-Carlo avec intervalles de confiance, temps de calcul et MSE trajectoire par trajectoire.
3. **Pricer (partie III).** Loi jointe exacte de $(X, W)$ : $X = W_2Z + R^{1/2}Z'$ avec $R=\Sigma-W_2W_2^\top$, puis log-Euler sur $S$, variables antithétiques et common random numbers. Sanity checks ($E[V_t]=\xi_0$, $E[S_T]=1$, limite Black-Scholes, $\rho=0$, parité call-put), biais pour des paramètres extrêmes, et skew ATM Monte-Carlo contre l'expansion de Bergomi-Guyon au premier ordre.
4. **Calibration (partie IV).** Point de départ donné par la formule au premier ordre, puis Nelder-Mead sur l'erreur relative Monte-Carlo à aléas fixés, avec l'estimateur standard ou conditionnel (Romano-Touzi), $\rho$ fixé ou libre ; contrôle final avec une autre graine et 160 000 trajectoires.

## Reproduire

```bash
pip install -r requirements.txt
jupyter notebook
```

Les notebooks s'exécutent de haut en bas, depuis leur propre dossier.

- `market_stylized_facts.ipynb` télécharge les cours avec `yfinance` (connexion internet nécessaire).
- Le pricer (partie III) prend quelques minutes, surtout la section 6.
- Le notebook de la partie IV relit les résultats déjà calculés dans `partie4_calibration/results/`. Pour relancer la calibration complète (environ 8 h 30), voir sa section 2 ou `run_all.bat`.
- Les figures de la partie IV du rapport se régénèrent avec les scripts de `partie4_calibration/figures/rapport/`.

## Références

- E. Abi Jaber, S. Li (2025). *Volatility models in practice: Rough, Path-dependent or Markovian?* Mathematical Finance, arXiv:2401.03345.
- L. Bergomi, J. Guyon (2012). *Stochastic volatility's orderly smiles.* Risk.
- J. Guyon, M. El Amrani (2022). *Does the term-structure of equity at-the-money skew really follow a power law?* SSRN 4174538.
- J. Delemotte, S. De Marco, F. Segonne (2023). *Yet another analysis of the SP500 at-the-money skew: crossover of different power-law behaviours.* SSRN 4428407.
- J. Gatheral, T. Jaisson, M. Rosenbaum (2018). *Volatility is rough.* Quantitative Finance.
- R. McCrickerd, M. S. Pakkanen (2018). *Turbocharging Monte Carlo pricing for the rough Bergomi model.* Quantitative Finance.
- M. Romano, N. Touzi (1997). *Contingent claims and market completeness in a stochastic volatility model.* Mathematical Finance.
