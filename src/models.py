"""cause-specific Cox, Weibull AFT, engine-level bootstrap, CIF.
"""
import os
import pickle
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.utils import concordance_index
from lifelines.statistics import proportional_hazard_test
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(__file__))
from features import CAUSE, landmark_features, load_tables, res_cols  # noqa: E402

HERE = os.path.dirname(__file__)
RESULTS = os.path.join(HERE, "..", "results")
MODELS = os.path.join(HERE, "..", "models")
FIGURES = os.path.join(HERE, "..", "figures")
warnings.filterwarnings("ignore")  # lifelines convergence chatter on tiny bootstrap samples


def pca_scores(df, cols, n=2, scaler=None, pca=None):
    """Standardise + PCA the residual means. Returns (df with PC cols, scaler, pca)."""
    # Fit (or reuse) the scaler and PCA, then append PC1..PCn columns to a copy of df.
    scaler = scaler or StandardScaler().fit(df[cols])
    Z = scaler.transform(df[cols])
    pca = pca or PCA(n_components=n).fit(Z)
    S = pca.transform(Z)
    out = df.copy()
    for i in range(S.shape[1]):
        out[f"PC{i + 1}"] = S[:, i]
    return out, scaler, pca


def cs_dataset(df, cause_code, covs):
    """Cause-specific dataset: this cause = event, the other cause = censored."""
    d = df[["time"] + covs].copy()
    d["event"] = (df["cause"] == cause_code).astype(int)
    return d


def fit_cox(d, covs, penalizer=0.1):
    # Ridge-penalised Cox model on the chosen covariates.
    return CoxPHFitter(penalizer=penalizer).fit(d[["time", "event"] + covs], "time", "event")


def cindex(cph, d):
    # Harrell's C-index: does higher predicted hazard go with earlier failure?
    return concordance_index(d["time"], -cph.predict_partial_hazard(d), d["event"])


def bootstrap_cox(df, cause_code, covs, n_boot=300, seed=0):
    """Resample ENGINES, refit. Returns coefficient percentile CIs and Harrell optimism."""
    rng = np.random.default_rng(seed)
    d0 = cs_dataset(df, cause_code, covs)
    coefs, optimism, failed = [], [], 0
    for _ in range(n_boot):
        # Draw 25 engines with replacement; skip resamples with too few events to fit.
        d = d0.iloc[rng.integers(0, len(d0), len(d0))].reset_index(drop=True)
        if d["event"].sum() < 3:
            failed += 1
            continue
        try:
            cph = fit_cox(d, covs)
        except Exception:
            failed += 1
            continue
        # Record the coefficients, and the optimism = C on the resample minus C on the original data.
        coefs.append(cph.params_.values)
        optimism.append(cindex(cph, d) - cindex(cph, d0))
    # Percentile intervals across the successful refits.
    coefs = np.array(coefs)
    ci = pd.DataFrame({"covariate": covs,
                       "coef_lo95": np.percentile(coefs, 2.5, axis=0),
                       "coef_hi95": np.percentile(coefs, 97.5, axis=0)})
    return ci, float(np.mean(optimism)), len(coefs), failed


def run(L=50, window=10, n_pc=2, n_boot=300):
    # Build the landmark table and reduce the 14 residuals to PC1, PC2.
    eng, cyc = load_tables()
    rc = res_cols(cyc)
    df = landmark_features(eng, cyc, L, window)
    df, scaler, pca = pca_scores(df, rc, n_pc)
    covs = ["Fc"] + [f"PC{i + 1}" for i in range(n_pc)]
    print(f"landmark L={L}, window={window}: {len(df)} engines, "
          f"PCA explained variance = {np.round(pca.explained_variance_ratio_, 3)}")
    
    rows, afts = [], {}

    for mode, k in CAUSE.items():
        # Cause-specific dataset; baseline model with Fc only and full model with Fc + PCs.
        d = cs_dataset(df, k, covs)
        base = fit_cox(d, ["Fc"])
        full = fit_cox(d, covs)
        # Proportional-hazards check (Schoenfeld residuals), bootstrap intervals, apparent C-index.
        ph = proportional_hazard_test(full, d, time_transform="rank").summary["p"]
        ci, opt, n_ok, n_fail = bootstrap_cox(df, k, covs, n_boot)
        c_app = cindex(full, d)
        print(f"\n== cause {mode}: {int(d.event.sum())} events / {len(d)} at risk ==")
        # One results row per covariate: hazard ratio, bootstrap interval, p-value, PH-test p.
        for cov in covs:
            lo, hi = ci.set_index("covariate").loc[cov]
            rows.append({"cause": mode, "covariate": cov, "HR": np.exp(full.params_[cov]),
                         "HR_lo95": np.exp(lo), "HR_hi95": np.exp(hi), "p": full.summary.loc[cov, "p"],
                         "PH_test_p": ph[cov]})
            print(f"  {cov:4s} HR={np.exp(full.params_[cov]):5.2f}  boot95=[{np.exp(lo):.2f}, {np.exp(hi):.2f}]  "
                  f"p={full.summary.loc[cov, 'p']:.3f}  PH p={ph[cov]:.2f}")
        print(f"  C-index: Fc-only={cindex(base, d):.3f}  full={c_app:.3f}  "
              f"optimism-corrected={c_app - opt:.3f}  (boot ok={n_ok}, failed={n_fail})")
    pd.DataFrame(rows).to_csv(os.path.join(RESULTS, "cox.csv"), index=False)

if __name__ == "__main__":
    # Run the stage
    run()
    
