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
        d = cs_dataset(df, k, covs)
        m = fit_cox(d, covs)
        print(mode, np.exp(m.params_).round(2).to_dict(), "C =", round(cindex(m, d), 3))
    pd.DataFrame(rows).to_csv(os.path.join(RESULTS, "cox.csv"), index=False)

if __name__ == "__main__":
    # Run the stage
    run()
    
