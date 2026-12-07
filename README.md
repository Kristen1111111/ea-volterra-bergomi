# Modèles Volterra-Bergomi : simulation, pricing et calibration

Projet 3 de l'EA **Finance quantitative : modèles, données et apprentissage** (APM_51180, École polytechnique, 2026-27), encadré par Eduardo Abi Jaber.

**Groupe :** Matthis Moraisin, Kristen Boitier, Jules Steinmann, Justin Hillard

On étudie la classe de modèles de volatilité de Volterra-Bergomi d'Abi Jaber & Li (2025), *Volatility models in practice: Rough, Path-dependent or Markovian?* :

$$dS_t = S_t\sqrt{V_t}\,dB_t,\qquad V_t=\xi_0(t)\exp\Big(X_t-\tfrac12\int_0^tK^2(s)\,ds\Big),\qquad X_t=\int_0^tK(t-s)\,dW_s,$$

avec $B=\rho W+\sqrt{1-\rho^2}\,W^\perp$, pour quatre noyaux :

| Modèle | Noyau $K(t)$ | Markovien |
|---|---|---|
| `rough` | $\eta\,t^{H-1/2}$ | non |
| `path` | $\eta\,(t+\varepsilon)^{H-1/2}$ | non |
| `one` | $\eta\,\varepsilon^{H-1/2}e^{-(1/2-H)t/\varepsilon}$ | oui |
| `two` | `one` $+\ \eta_\ell\,\varepsilon^{H_\ell-1/2}e^{-(1/2-H_\ell)t/\varepsilon}$ | oui (dimension 2) |

avec $\varepsilon=1/52$ et $H_\ell=0{,}45$.

## Organisation

Le dépôt suit les quatre parties du rapport.

| Partie | Dossier | Contenu |
|---|---|---|
| I. Skew ATM empirique | [`partie1_skew_empirique/`](partie1_skew_empirique) | faits stylisés du S&P 500 et des options, formes paramétriques du skew ATM |
| II. Simulation du facteur gaussien | [`partie2_simulation/`](partie2_simulation) | Cholesky exact et schémas EULER 1, 2, 3 (Challenge 1) |
| III. Pricer Monte-Carlo | [`partie3_pricer/`](partie3_pricer) | loi jointe exacte, log-Euler, sanity checks, biais, skew contre Bergomi-Guyon (Challenge 2) |
| IV. Calibration | [`partie4_calibration/`](partie4_calibration) | calibration des 4 noyaux sur le skew ATM moyen du SPX |

```
data/
    skew_market_full.csv, skew_market_short.csv     skew ATM moyen du SPX (1 semaine à 2,5 ans, ou à 2 mois), parties I et IV
partie1_skew_empirique/
    market_stylized_facts.ipynb                     rendements, VIX, données d'options, volatilité implicite
    partie1_skew_fits.ipynb                         formes S_exp, S_2exp, S_frac, S_shifted, test hors échantillon
    figures/                                        figures I.1, I.2, tableaux d'erreurs et de paramètres
partie2_simulation/
    simulation_volterra_gaussien.ipynb
partie3_pricer/
    vb_pricer_lib.py                                noyaux, covariance exacte, schémas, pricer MC, skew ATM
    pricer_volterra_bergomi.ipynb
    results/bias_n200.csv                           biais des schémas EULER contre le schéma exact
partie4_calibration/
    calibration_skew_atm.ipynb                      résultats : skew marché contre modèles, tableau des 8 calibrations
    run_calibration.py                              calibration d'une configuration
    run_all.bat, run_all_cond.bat                   les 8 configurations lancées pour le rapport
    status.py, dashboard.py                         suivi de l'avancement des calculs
    results/                                        paramètres calibrés (json), skews ajustés (csv), logs de chaque évaluation
    figures/                                        figure de synthèse, et figures du rapport avec leurs scripts (rapport/)
```

## Méthode

1. **Skew ATM empirique (partie I).** Faits stylisés des rendements du S&P 500 (2015-2025) : clustering de volatilité, queues épaisses, effet de levier, lien avec le VIX ; inversion de Black-Scholes (Newton, bissection, Brent). Puis ajustement au skew ATM moyen du SPX des quatre formes $S_{\exp}$, $S_{2\exp}$, $S_{\mathrm{frac}}$ et $S_{\mathrm{shifted}}$, qui sont les skews au premier ordre des quatre noyaux, et test hors échantillon (ajusté sur les maturités courtes, prédit sur les longues).
2. **Simulation du facteur $X$ (partie II).** Cholesky sur la covariance exacte (formule hypergéométrique pour `rough`, formules fermées pour `one` et `two`, quadrature de Gauss-Legendre pour `path`), comparé aux schémas EULER 1, 2 et 3 : erreur sur la covariance, moments Monte-Carlo avec intervalles de confiance, temps de calcul et MSE trajectoire par trajectoire.
3. **Pricer (partie III).** Loi jointe exacte de $(X, W)$ : $X = W_2Z + R^{1/2}Z'$ avec $R=\Sigma-W_2W_2^\top$, puis log-Euler sur $S$, variables antithétiques et common random numbers. Sanity checks ($E[V_t]=\xi_0$, $E[S_T]=1$, limite Black-Scholes, $\rho=0$, parité call-put), biais pour des paramètres extrêmes, et skew ATM Monte-Carlo contre l'expansion de Bergomi-Guyon au premier ordre.
4. **Calibration (partie IV).** Point de départ donné par la formule au premier ordre, puis Nelder-Mead sur l'erreur relative Monte-Carlo à aléas fixés, avec l'estimateur standard ou conditionnel (Romano-Touzi), $\rho$ fixé ou libre ; contrôle final avec une autre graine et 160 000 trajectoires.

## Résultats

**Formes paramétriques (partie I).** Erreur relative moyenne sur $|\mathcal S_T|$ :

| Forme | Toute la plage | Hors échantillon |
|---|---|---|
| $S_{2\exp}$ | 1,0 % | 27,6 % |
| $S_{\mathrm{shifted}}$ | 2,0 % | 3,4 % |
| $S_{\mathrm{frac}}$ | 9,0 % | 39,2 % |
| $S_{\exp}$ | 9,9 % | 36,5 % |

Aucune loi puissance pure ne tient sur toute la plage : la pente en log-log passe de -0,27 sur les maturités courtes à -0,53 sur les longues.

**Calibration Monte-Carlo (partie IV).**
Erreur relative moyenne (contrôle : autre graine, $N=160\,000$), toute la plage de maturités, estimateur conditionnel, $\rho$ libre :

| Modèle | Erreur | $\rho$ | $\eta$ | $H$ |
|---|---|---|---|---|
| `two` | 1,6 % | -0,87 | 0,32 ($\eta_\ell$ = 2,61) | -0,16 |
| `rough` | 1,9 % | -0,76 | 2,71 | 0,30 |
| `path` | 2,8 % | -0,82 | 0,80 | -0,10 |
| `one` | 3,0 % | -0,76 | 5,10 | 0,39 |

![Skew ATM : marché contre modèles calibrés](partie4_calibration/figures/fig_calibration_skew.png)

Le tableau complet des 8 configurations (plage complète ou courte, $\rho\in\{-0{,}5;-0{,}7;-0{,}9\}$ ou libre, estimateur standard ou conditionnel) est dans `partie4_calibration/calibration_skew_atm.ipynb`.

## Reproduire

```
pip install -r requirements.txt
jupyter notebook
```

Les notebooks s'exécutent de haut en bas, depuis leur propre dossier. `market_stylized_facts.ipynb` télécharge les cours avec `yfinance` (connexion internet nécessaire). Le pricer (partie III) prend quelques minutes, surtout la section 6. Le notebook de la partie IV relit les résultats déjà calculés dans `partie4_calibration/results/` ; pour relancer la calibration complète (environ 8 h 30), voir sa section 2 ou `run_all.bat`.

## Références

- E. Abi Jaber, S. Li (2025). *Volatility models in practice: Rough, Path-dependent or Markovian?*
- J. Guyon, M. El Amrani (2022). *Does the term-structure of equity at-the-money skew really follow a power law?*
- F. Delemotte, S. De Marco, F. Segonne (2023). *Yet another analysis of the SP500 at-the-money skew: crossover of different power-law behaviours.*
- L. Bergomi, J. Guyon (2012). *Stochastic volatility's orderly smiles.*
