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

## Contenu

```
data/
    skew_market_full.csv, skew_market_short.csv      skew ATM moyen du SPX (1 semaine à 2,5 ans, ou à 2 mois)
partie0_faits_stylises/
    market_stylized_facts.ipynb                      faits stylisés des rendements, données d'options, volatilité implicite
partie1_skew_empirique/
    partie1_skew_fits.ipynb                          formes paramétriques du skew ATM, test hors échantillon
    figures/                                         figures I.1, I.2 et tableaux d'erreurs et de paramètres
challenge1_simulation/
    challenge1_simulation_volterra_gaussien.ipynb    simulation du facteur gaussien X : Cholesky, EULER 1, 2, 3
challenge2_pricer_calibration/
    vb_pricer_lib.py                                 bibliothèque : noyaux, covariance exacte, schémas, pricer MC, skew
    challenge2_pricer_volterra_bergomi.ipynb         pricer Monte-Carlo, sanity checks, biais, skew vs Bergomi-Guyon, calibration
    results/
        bias_n200.csv                                biais des schémas EULER contre le schéma exact (section 6)
        figures/fig_calibration_skew.png             skew ATM marché contre modèles calibrés
    calibration/
        run_calibration.py                           calibration des 4 modèles sur le skew ATM moyen du SPX
        run_all.bat, run_all_cond.bat                les 8 configurations lancées pour le rapport
        status.py, dashboard.py                      suivi de l'avancement des calculs
        results/calib_results_<tag>.json             paramètres calibrés, erreurs, skews ajustés
        results/calib_fit_<tag>.csv                  skew modèle contre marché, par maturité
        results/logs/                                chaque évaluation de l'objectif, et sorties console
```

## Méthode

0. **Faits stylisés (partie 0).** Rendements du S&P 500 et de quelques actions (2015-2025) : clustering de volatilité, queues épaisses, effet de levier, lien avec le VIX ; lecture d'une chaîne d'options SPX et inversion de Black-Scholes (Newton, bissection, Brent).
1. **Skew ATM empirique (partie 1).** Ajustement des quatre formes $S_{\exp}$, $S_{2\exp}$, $S_{\mathrm{frac}}$ et $S_{\mathrm{shifted}}$, skews au premier ordre des quatre noyaux, sur les maturités courtes et sur toute la plage, puis test hors échantillon (ajusté sur les courtes, prédit sur les longues).
2. **Simulation du facteur $X$ (Challenge 1).** Cholesky sur la covariance exacte (formule hypergéométrique pour `rough`, formules fermées pour `one` et `two`, quadrature de Gauss-Legendre pour `path`), comparé aux schémas EULER 1, 2 et 3 : erreur sur la covariance, moments Monte-Carlo avec intervalles de confiance, temps de calcul et MSE trajectoire par trajectoire.
3. **Pricer (Challenge 2).** Loi jointe exacte de $(X, W)$ : $X = W_2Z + R^{1/2}Z'$ avec $R=\Sigma-W_2W_2^\top$, puis log-Euler sur $S$, variables antithétiques et common random numbers. Sanity checks : $E[V_t]=\xi_0$, $E[S_T]=1$, limite Black-Scholes, $\rho=0$, parité call-put.
4. **Skew ATM.** Régression quadratique de la volatilité implicite sur 5 strikes, comparaison à l'expansion de Bergomi-Guyon au premier ordre, puis estimateur conditionnel (Romano-Touzi) pour réduire la variance.
5. **Calibration** sur le skew ATM moyen du SPX : point de départ donné par la formule au premier ordre, puis Nelder-Mead sur l'erreur relative Monte-Carlo à aléas fixés, et contrôle final avec une autre graine et 160 000 trajectoires.

## Résultats

**Formes paramétriques (partie 1).** Erreur relative moyenne sur $|\mathcal S_T|$ :

| Forme | Toute la plage | Hors échantillon |
|---|---|---|
| $S_{2\exp}$ | 1,0 % | 27,6 % |
| $S_{\mathrm{shifted}}$ | 2,0 % | 3,4 % |
| $S_{\mathrm{frac}}$ | 9,0 % | 39,2 % |
| $S_{\exp}$ | 9,9 % | 36,5 % |

Aucune loi puissance pure ne tient sur toute la plage : la pente en log-log passe de -0,27 sur les maturités courtes à -0,53 sur les longues.

**Calibration Monte-Carlo (Challenge 2).**
Erreur relative moyenne (contrôle : autre graine, $N=160\,000$), toute la plage de maturités, estimateur conditionnel, $\rho$ libre :

| Modèle | Erreur | $\rho$ | $\eta$ | $H$ |
|---|---|---|---|---|
| `two` | 1,6 % | -0,87 | 0,32 ($\eta_\ell$ = 2,61) | -0,16 |
| `rough` | 1,9 % | -0,76 | 2,71 | 0,30 |
| `path` | 2,8 % | -0,82 | 0,80 | -0,10 |
| `one` | 3,0 % | -0,76 | 5,10 | 0,39 |

![Skew ATM : marché contre modèles calibrés](challenge2_pricer_calibration/results/figures/fig_calibration_skew.png)

Le tableau complet des 8 configurations (plage complète ou courte, $\rho\in\{-0{,}5;-0{,}7;-0{,}9\}$ ou libre, estimateur standard ou conditionnel) est construit à la section 7.2 du notebook du Challenge 2.

## Reproduire

```
pip install -r requirements.txt
jupyter notebook
```

Les notebooks s'exécutent de haut en bas, depuis leur propre dossier. La partie 0 télécharge les cours avec `yfinance` (connexion internet nécessaire). Le Challenge 2 prend une quinzaine de minutes (sections 6.1 et 6.2 surtout). La section 7 relit les résultats déjà calculés dans `calibration/results/` ; pour relancer la calibration complète (environ 8 h 30), voir la section 8 du notebook ou `calibration/run_all.bat`.

## Références

- E. Abi Jaber, S. Li (2025). *Volatility models in practice: Rough, Path-dependent or Markovian?*
- J. Guyon, M. El Amrani (2022). *Does the term-structure of equity at-the-money skew really follow a power law?*
- F. Delemotte, S. De Marco, F. Segonne (2023). *Yet another analysis of the SP500 at-the-money skew: crossover of different power-law behaviours.*
- L. Bergomi, J. Guyon (2012). *Stochastic volatility's orderly smiles.*
