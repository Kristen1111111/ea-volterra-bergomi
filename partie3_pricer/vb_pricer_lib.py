"""Pricer Monte-Carlo Volterra-Bergomi (Abi Jaber & Li 2025), 4 noyaux.

dS = S sqrt(V) dB,  V_t = xi0 exp(X_t - 1/2 v(t)),  X_t = int_0^t K(t-s) dW_s,
B = rho W + sqrt(1-rho^2) W_perp.

Conventions : noyau SANS 1/Gamma(H+1/2) (comme l'article), eps = 1/52, H_l = 0.45,
grille t_i = i*dt, i = 1..n (sans t_0), S0 = 1, xi0 plat.

Schémas pour le facteur (X, dW) :
  'E1'    : w_ij = sqrt(dt) K(t_i - t_{j-1})
  'E2'    : w_ij = (1/sqrt(dt)) int_{t_{j-1}}^{t_j} K(t_i - s) ds   (projection sur dW)
  'E3'    : w_ij = sqrt( int_{t_{j-1}}^{t_j} K(t_i - s)^2 ds )
  'exact' : X = W2 Z + R^{1/2} Z',  R = Sigma - W2 W2^T  (loi jointe (X, W) exacte)
Le schéma sur S est un log-Euler (V gelé sur chaque pas).
"""
import numpy as np
from scipy.special import hyp2f1
from scipy.stats import norm
from scipy.optimize import brentq

EPS = 1 / 52
H_L = 0.45


# ---------------------------------------------------------------- noyaux
def kernel(model, p):
    """Renvoie (K, IK, IK2) : le noyau, sa primitive int_0^u K, et int_0^u K^2.
    p : dict avec eta, H (et eta_l pour 'two')."""
    eta, H = p["eta"], p["H"]
    if model == "rough":
        a = H + 0.5
        K = lambda u: eta * u ** (H - 0.5)
        IK = lambda u: eta * u ** a / a
        IK2 = lambda u: eta**2 * u ** (2 * H) / (2 * H)
        return K, IK, IK2
    if model == "path":
        a = H + 0.5
        K = lambda u: eta * (u + EPS) ** (H - 0.5)
        if abs(a) < 1e-12:
            IK = lambda u: eta * np.log((u + EPS) / EPS)
        else:
            IK = lambda u: eta * ((u + EPS) ** a - EPS**a) / a
        if abs(H) < 1e-12:
            IK2 = lambda u: eta**2 * np.log((u + EPS) / EPS)
        else:
            IK2 = lambda u: eta**2 * ((u + EPS) ** (2 * H) - EPS ** (2 * H)) / (2 * H)
        return K, IK, IK2
    # noyaux exponentiels : K = sum_k c_k exp(-lam_k u)
    c, lam = exp_params(model, p)
    K = lambda u: sum(ck * np.exp(-lk * u) for ck, lk in zip(c, lam))
    IK = lambda u: sum(ck * (-np.expm1(-lk * u)) / lk for ck, lk in zip(c, lam))
    IK2 = lambda u: sum(c[a] * c[b] * (-np.expm1(-(lam[a] + lam[b]) * u)) / (lam[a] + lam[b])
                        for a in range(len(c)) for b in range(len(c)))
    return K, IK, IK2


def exp_params(model, p):
    eta, H = p["eta"], p["H"]
    c = [eta * EPS ** (H - 0.5)]
    lam = [(0.5 - H) / EPS]
    if model == "two":
        c.append(p["eta_l"] * EPS ** (H_L - 0.5))
        lam.append((0.5 - H_L) / EPS)
    return c, lam


# ---------------------------------------------------------------- covariance exacte de X
def cov_X(model, p, t):
    """Sigma_ij = int_0^{min} K(t_i - z) K(t_j - z) dz sur la grille t (sans 0)."""
    s = np.minimum.outer(t, t)
    u = np.maximum.outer(t, t)
    if model == "rough":
        a = p["H"] + 0.5
        return p["eta"] ** 2 / a * s**a * u ** (a - 1) * hyp2f1(1, 1 - a, 1 + a, s / u)
    if model in ("one", "two"):
        c, lam = exp_params(model, p)
        S = np.zeros_like(s)
        for a_ in range(len(c)):
            for b_ in range(len(c)):
                la, lb = lam[a_], lam[b_]
                # int_0^s exp(-la(s-z) - lb(u-z)) dz, écrit sans overflow
                S += c[a_] * c[b_] * (np.exp(-lb * (u - s)) - np.exp(-la * s - lb * u)) / (la + lb)
        return S
    if model == "path":
        # Sigma(s,u) = int_0^s K(w) K(w + u - s) dw, variable y = log(w + eps), Gauss-Legendre
        K, _, _ = kernel(model, p)
        x, wq = np.polynomial.legendre.leggauss(80)
        y0, y1 = np.log(EPS), np.log(s + EPS)
        y = 0.5 * (y1 - y0)[..., None] * x + 0.5 * (y1 + y0)[..., None]
        w = np.exp(y) - EPS
        f = K(w) * K(w + (u - s)[..., None]) * np.exp(y)
        return 0.5 * (y1 - y0) * (f @ wq)
    raise ValueError(model)


# ---------------------------------------------------------------- poids des schémas
def weights(model, p, T, n, scheme):
    """Matrice (n x n) triangulaire inférieure, X_{t_i} = sum_j w_ij Z_j, dW_j = sqrt(dt) Z_j."""
    dt = T / n
    t = dt * np.arange(1, n + 1)
    K, IK, IK2 = kernel(model, p)
    i, j = np.meshgrid(np.arange(1, n + 1), np.arange(1, n + 1), indexing="ij")
    low = j <= i
    a = np.where(low, (i - j + 1) * dt, dt)  # t_i - t_{j-1}
    b = np.where(low, (i - j) * dt, 0.0)     # t_i - t_j
    if scheme == "E1":
        Wm = np.sqrt(dt) * K(a)
    elif scheme == "E2":
        Wm = (IK(a) - IK(b)) / np.sqrt(dt)
    elif scheme == "E3":
        Wm = np.sqrt(np.maximum(IK2(a) - IK2(b), 0.0))
    else:
        raise ValueError(scheme)
    return np.where(low, Wm, 0.0), t


def factor_matrices(model, p, T, n, scheme):
    """Renvoie (A, B, v, t) : X = Z A^T + Z' B^T, v = Var(X_{t_i}) du schéma.
    B = None pour les schémas d'Euler."""
    if scheme == "exact":
        W2, t = weights(model, p, T, n, "E2")
        Sig = cov_X(model, p, t)
        R = Sig - W2 @ W2.T
        R = 0.5 * (R + R.T)
        ev, U = np.linalg.eigh(R)
        Bm = U * np.sqrt(np.clip(ev, 0, None))  # R^{1/2} (non triangulaire, peu importe : Z' indépendant de W)
        v = np.diag(Sig).copy()
        return W2, Bm, v, t
    Wm, t = weights(model, p, T, n, scheme)
    _, _, IK2 = kernel(model, p)
    return Wm, None, IK2(t), t  # v = vraie variance int_0^t K^2


# ---------------------------------------------------------------- simulation de S
def simulate_logS(A, Bm, v, T, n, xi0, rho, N, seed=0, mat_idx=None, v_correct=False,
                  batch=20000, antithetic=True):
    """Simule log S aux indices mat_idx (indices dans 1..n). Renvoie (N x len(mat_idx)),
    plus E[V_t] empirique (n,) pour le sanity check.
    v_correct=True : on retranche la variance du schéma (sum_j w_ij^2) au lieu de la vraie."""
    dt = T / n
    if mat_idx is None:
        mat_idx = np.array([n])
    mat_idx = np.asarray(mat_idx)
    rng = np.random.default_rng(seed)
    rng_r = np.random.default_rng(seed + 10**6)   # résidu : générateur séparé (CRN)
    v_sub = (A**2).sum(axis=1) + ((Bm**2).sum(axis=1) if Bm is not None else 0) if v_correct else v
    out, EV, cnt = [], np.zeros(n), 0
    r2 = np.sqrt(1 - rho**2)
    while cnt < N:
        m = min(batch, N - cnt)
        if antithetic:
            m2 = (m + 1) // 2
        else:
            m2 = m
        Z = rng.standard_normal((m2, n))
        Zp = rng.standard_normal((m2, n))
        Zr = rng_r.standard_normal((m2, n)) if Bm is not None else None
        if antithetic:
            Z, Zp = np.vstack([Z, -Z]), np.vstack([Zp, -Zp])
            if Zr is not None:
                Zr = np.vstack([Zr, -Zr])
        X = Z @ A.T
        if Bm is not None:
            X += Zr @ Bm.T
        V = xi0 * np.exp(X - 0.5 * v_sub)            # V aux dates t_1..t_n
        EV += V.sum(axis=0)
        Vleft = np.hstack([np.full((V.shape[0], 1), xi0), V[:, :-1]])  # V_{t_0..t_{n-1}}
        dlog = -0.5 * Vleft * dt + np.sqrt(Vleft * dt) * (rho * Z + r2 * Zp)
        logS = np.cumsum(dlog, axis=1)
        out.append(logS[:, mat_idx - 1])
        cnt += V.shape[0]
    return np.vstack(out)[:N], EV / cnt


# ---------------------------------------------------------------- prix, vol implicite, skew
def bs_price(k, T, sig, call):
    """Prix Black-Scholes forward-normalisé (S0 = F = 1), strike e^k."""
    s = sig * np.sqrt(T)
    d1 = -k / s + s / 2
    d2 = d1 - s
    if call:
        return norm.cdf(d1) - np.exp(k) * norm.cdf(d2)
    return np.exp(k) * norm.cdf(-d2) - norm.cdf(-d1)


def implied_vol(price, k, T, call):
    try:
        return brentq(lambda s: bs_price(k, T, s, call) - price, 1e-4, 5.0)
    except ValueError:
        return np.nan


def smile(logST, T, ks):
    """Prix OTM (put si k<0, call sinon), IC 95 %, vols implicites."""
    ST = np.exp(logST)
    res = []
    for k in ks:
        call = k >= 0
        pay = np.maximum(ST - np.exp(k), 0) if call else np.maximum(np.exp(k) - ST, 0)
        pr, se = pay.mean(), pay.std() / np.sqrt(len(pay))
        res.append((k, pr, 1.96 * se, implied_vol(pr, k, T, call)))
    return np.array(res)


def atm_skew(logST, T, h=None, npts=5):
    """Skew ATM dsigma/dk en k=0 : régression quadratique sur npts strikes dans [-h, h]."""
    if h is None:
        h = 0.05 * np.sqrt(T)
    ks = np.linspace(-h, h, npts)
    iv = smile(logST, T, ks)[:, 3]
    coef = np.polyfit(ks, iv, 2)
    return coef[1], iv[npts // 2]


def skew_first_order(model, p, rho, T):
    """S_T ~ rho / (2 T^2) int_0^T int_0^t K(u) du dt  (premier ordre en vol de vol, xi0 plat)."""
    _, IK, _ = kernel(model, p)
    x, wq = np.polynomial.legendre.leggauss(200)
    T = np.atleast_1d(T)
    out = []
    for TT in T:
        tt = 0.5 * TT * (x + 1)
        out.append(rho / (2 * TT**2) * 0.5 * TT * (IK(tt) @ wq))
    return np.array(out)


# ================================================================ Monte-Carlo conditionnel (Romano-Touzi)
# Sachant (W, Z'), le log-Euler donne
#   log S_T = [rho * sum sqrt(V dt) Z - 1/2 rho^2 sum V dt] + [sqrt(1-rho^2) sum sqrt(V dt) Z_perp - 1/2 (1-rho^2) sum V dt]
# Le second crochet est N(-s^2/2, s^2) avec s^2 = (1-rho^2) * I, I = sum V dt : il s'intègre exactement par Black-Scholes.
# Chaque trajectoire donne donc un prix Black-Scholes de forward S1 = exp(premier crochet) et de variance totale s^2.

def simulate_cond(A, B, v, T, n, xi0, rho, N, seed=0, mat_idx=None, v_correct=False,
                  batch=20000, antithetic=True):
    """Renvoie (logS1, I) de taille (N, len(mat_idx)) : forward conditionnel et variance intégrée.
    Mêmes aléas Z et Z' que simulate_logS (Z_perp n'est plus tiré)."""
    dt = T / n
    if mat_idx is None:
        mat_idx = np.array([n])
    mat_idx = np.asarray(mat_idx)
    rng = np.random.default_rng(seed)
    rng_r = np.random.default_rng(seed + 10**6)
    v_sub = ((A**2).sum(axis=1) + ((B**2).sum(axis=1) if B is not None else 0)) if v_correct else v
    L1, Iout, cnt = [], [], 0
    while cnt < N:
        m = min(batch, N - cnt)
        m2 = (m + 1) // 2 if antithetic else m
        Z = rng.standard_normal((m2, n))
        rng.standard_normal((m2, n))          # on consomme Z_perp pour garder les mêmes Z que simulate_logS
        Zr = rng_r.standard_normal((m2, n)) if B is not None else None
        if antithetic:
            Z = np.vstack([Z, -Z])
            if Zr is not None:
                Zr = np.vstack([Zr, -Zr])
        X = Z @ A.T
        if B is not None:
            X += Zr @ B.T
        V = xi0 * np.exp(X - 0.5 * v_sub)
        Vleft = np.hstack([np.full((V.shape[0], 1), xi0), V[:, :-1]])
        Icum = np.cumsum(Vleft * dt, axis=1)
        l1 = np.cumsum(rho * np.sqrt(Vleft * dt) * Z, axis=1) - 0.5 * rho**2 * Icum
        L1.append(l1[:, mat_idx - 1])
        Iout.append(Icum[:, mat_idx - 1])
        cnt += V.shape[0]
    return np.vstack(L1)[:N], np.vstack(Iout)[:N]


def _bs_vec(F, k, s2, call):
    """Prix BS non actualisé, forward F (tableau), strike e^k, variance totale s2 (tableau)."""
    s = np.sqrt(np.maximum(s2, 1e-300))
    K = np.exp(k)
    d1 = (np.log(F / K) + 0.5 * s2) / s
    d2 = d1 - s
    if call:
        return F * norm.cdf(d1) - K * norm.cdf(d2)
    return K * norm.cdf(-d2) - F * norm.cdf(-d1)


def smile_cond(logS1, I, T, ks, rho):
    """Comme smile(), mais par Monte-Carlo conditionnel : (k, prix, demi-IC 95 %, vol implicite)."""
    F, s2 = np.exp(logS1), (1 - rho**2) * I
    res = []
    for k in ks:
        call = k >= 0
        pr = _bs_vec(F, k, s2, call)
        p, se = pr.mean(), pr.std() / np.sqrt(len(pr))
        res.append((k, p, 1.96 * se, implied_vol(p, k, T, call)))
    return np.array(res)


def atm_skew_cond(logS1, I, T, rho, h=None, npts=5):
    if h is None:
        h = 0.05 * np.sqrt(T)
    ks = np.linspace(-h, h, npts)
    iv = smile_cond(logS1, I, T, ks, rho)[:, 3]
    coef = np.polyfit(ks, iv, 2)
    return coef[1], coef[2]
