"""Inference upgrades for TECHIS-D-26-01122R1 Revision 02.

Addresses three previously documented inference limitations:

1. Bootstrap of the FULL two-stage procedure (strategy medians, alignment
   coding, industry support rate, first-stage probit, IMR, second-stage LPM)
   so the preferred BP standard error reflects generated-IMR uncertainty.
2. Leave-one-out (LOO) industry support rate in the selection equation,
   removing the firm's own observation from its instrument value.
3. Re-estimation of the unified interaction model in the audited pipeline so
   the full coefficient covariance matrix is available; conditional marginal
   effects with delta-method 95% CIs are computed at the sample means of the
   other moderators.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm as _norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import revision02_required_analyses as r

OUT = r.OUT
np.random.seed(42)
N_BOOT = 1000


def preferred_bp_coefficient(raw, loo_support_rate=False):
    """Run the full pipeline on `raw` and return preferred BP model or None."""
    df = raw.copy()
    if loo_support_rate:
        grp = df.groupby("업종")["has_any_support"]
        cnt = grp.transform("count")
        smm = grp.transform("sum")
        df["ind_support_rate"] = np.where(cnt > 1, (smm - df["has_any_support"]) / (cnt - 1), np.nan)
    else:
        df["ind_support_rate"] = df.groupby("업종")["has_any_support"].transform("mean")
    classified, _, _ = r.apply_strategy_and_alignment(df, "baseline")
    try:
        selected, _, _ = r.add_imr(classified, expanded=True)
    except Exception:
        return None
    analysis = selected[selected["alignment"].isin([0.0, 1.0])]
    try:
        model, valid = r.fit_lpm(analysis, "bp_innov", r.EXPANDED_CONTROLS)
    except Exception:
        return None
    return model, valid, analysis


def main():
    raw = r.load_common_data()
    results = {}

    # ------------------------------------------------------------------
    # 0. Point estimate replication on the original sample
    # ------------------------------------------------------------------
    model, valid, analysis = preferred_bp_coefficient(raw)
    beta_hat = float(model.params["alignment"])
    results["point_estimate"] = {
        "coefficient": beta_hat,
        "se_hc3": float(model.bse["alignment"]),
        "p_hc3": float(model.pvalues["alignment"]),
        "n": int(model.nobs),
    }
    print(f"[0] preferred BP: {beta_hat:+.4f} (HC3 SE {model.bse['alignment']:.4f}, n={int(model.nobs)})")

    # ------------------------------------------------------------------
    # 1. Bootstrap of the full two-stage procedure
    # ------------------------------------------------------------------
    print(f"[1] bootstrapping full two-stage procedure ({N_BOOT} replications)...")
    boot = []
    n_raw = len(raw)
    failures = 0
    for b in range(N_BOOT):
        sample = raw.sample(n=n_raw, replace=True, random_state=10_000 + b).reset_index(drop=True)
        fit = preferred_bp_coefficient(sample)
        if fit is None:
            failures += 1
            continue
        boot.append(float(fit[0].params["alignment"]))
        if (b + 1) % 100 == 0:
            print(f"    {b + 1}/{N_BOOT} done")
    boot = np.array(boot)
    boot_se = float(boot.std(ddof=1))
    ci_lo, ci_hi = np.percentile(boot, [2.5, 97.5])
    z = beta_hat / boot_se
    p_boot = float(2 * (1 - _norm.cdf(abs(z))))
    results["bootstrap"] = {
        "replications_requested": N_BOOT,
        "replications_successful": int(len(boot)),
        "failures": failures,
        "procedure": ("resample raw firms with replacement; recompute strategy medians, "
                      "alignment coding, industry support rate, first-stage probit, IMR, "
                      "second-stage LPM per replication"),
        "bootstrap_se": boot_se,
        "percentile_ci_95": [float(ci_lo), float(ci_hi)],
        "normal_p_using_bootstrap_se": p_boot,
        "boot_mean": float(boot.mean()),
    }
    print(f"    bootstrap SE {boot_se:.4f}; 95% CI [{ci_lo:+.4f}, {ci_hi:+.4f}]; p≈{p_boot:.4f}")

    # ------------------------------------------------------------------
    # 2. Leave-one-out industry support rate
    # ------------------------------------------------------------------
    print("[2] leave-one-out industry support rate...")
    grp = raw.groupby("업종")["has_any_support"]
    singleton_groups = int((grp.transform("count") == 1).sum())
    fit_loo = preferred_bp_coefficient(raw, loo_support_rate=True)
    m_loo = fit_loo[0]
    corr = np.corrcoef(
        raw.groupby("업종")["has_any_support"].transform("mean"),
        np.where(grp.transform("count") > 1,
                 (grp.transform("sum") - raw["has_any_support"]) / (grp.transform("count") - 1),
                 np.nan),
    )
    results["loo_support_rate"] = {
        "coefficient": float(m_loo.params["alignment"]),
        "se_hc3": float(m_loo.bse["alignment"]),
        "p_hc3": float(m_loo.pvalues["alignment"]),
        "n": int(m_loo.nobs),
        "singleton_industry_firms_dropped": singleton_groups,
        "corr_with_full_mean_rate": float(pd.Series(raw.groupby("업종")["has_any_support"].transform("mean")).corr(
            pd.Series(np.where(grp.transform("count") > 1,
                               (grp.transform("sum") - raw["has_any_support"]) / (grp.transform("count") - 1),
                               np.nan)))),
    }
    print(f"    LOO BP: {m_loo.params['alignment']:+.4f} (HC3 SE {m_loo.bse['alignment']:.4f}, "
          f"p={m_loo.pvalues['alignment']:.4f}, n={int(m_loo.nobs)})")

    # ------------------------------------------------------------------
    # 3. Unified interaction model with full covariance matrix
    # ------------------------------------------------------------------
    print("[3] unified interaction model with covariance...")
    ai = analysis.copy()
    ai["align_x_size"] = ai["alignment"] * ai["log_employees"]
    ai["align_x_unc"] = ai["alignment"] * ai["uncertainty"]
    ai["align_x_rd"] = ai["alignment"] * ai["rd_active"]
    other_controls = [c for c in r.EXPANDED_CONTROLS if c not in ("log_employees", "uncertainty", "rd_active")]
    regressors = (["alignment", "log_employees", "uncertainty", "rd_active",
                   "align_x_size", "align_x_unc", "align_x_rd"] + other_controls + ["imr"])
    cols = regressors + ["bp_innov"]
    dat = ai[cols].dropna()
    X = sm.add_constant(dat[regressors])
    m = sm.OLS(dat["bp_innov"], X).fit(cov_type="HC3")
    params = m.params
    cov = m.cov_params()

    mean_size = float(dat["log_employees"].mean())
    mean_unc = float(dat["uncertainty"].mean())
    sd_unc = float(dat["uncertainty"].std())
    mean_rd = float(dat["rd_active"].mean())

    def conditional_effect(size, unc, rd):
        g = pd.Series(0.0, index=params.index)
        g["alignment"] = 1.0
        g["align_x_size"] = size
        g["align_x_unc"] = unc
        g["align_x_rd"] = rd
        effect = float(g @ params)
        se = float(np.sqrt(g @ cov @ g))
        return {
            "effect": effect, "se": se,
            "ci95": [effect - 1.96 * se, effect + 1.96 * se],
            "p": float(2 * (1 - _norm.cdf(abs(effect / se)))),
            "at": {"log_employees": size, "uncertainty": unc, "rd_active": rd},
        }

    unified = {
        "coefficients": {k: float(v) for k, v in params.items()},
        "interaction_p": {
            "align_x_size": float(m.pvalues["align_x_size"]),
            "align_x_unc": float(m.pvalues["align_x_unc"]),
            "align_x_rd": float(m.pvalues["align_x_rd"]),
        },
        "n": int(m.nobs),
        "moderator_means": {"log_employees": mean_size, "uncertainty": mean_unc,
                            "uncertainty_sd": sd_unc, "rd_active": mean_rd},
        "conditional_effects_at_other_moderator_means": {
            "all_at_means": conditional_effect(mean_size, mean_unc, mean_rd),
            "uncertainty_low_minus1sd": conditional_effect(mean_size, mean_unc - sd_unc, mean_rd),
            "uncertainty_high_plus1sd": conditional_effect(mean_size, mean_unc + sd_unc, mean_rd),
            "rd_active_0": conditional_effect(mean_size, mean_unc, 0.0),
            "rd_active_1": conditional_effect(mean_size, mean_unc, 1.0),
            "size_p25": conditional_effect(float(dat["log_employees"].quantile(0.25)), mean_unc, mean_rd),
            "size_p75": conditional_effect(float(dat["log_employees"].quantile(0.75)), mean_unc, mean_rd),
        },
    }
    results["unified_interaction"] = unified
    ce = unified["conditional_effects_at_other_moderator_means"]
    print(f"    interactions: size {params['align_x_size']:+.3f} (p={m.pvalues['align_x_size']:.3f}), "
          f"unc {params['align_x_unc']:+.3f} (p={m.pvalues['align_x_unc']:.3f}), "
          f"rd {params['align_x_rd']:+.3f} (p={m.pvalues['align_x_rd']:.3f}); n={int(m.nobs)}")
    for key in ("all_at_means", "uncertainty_low_minus1sd", "uncertainty_high_plus1sd", "rd_active_0", "rd_active_1"):
        e = ce[key]
        print(f"    {key}: {e['effect']:+.4f} [{e['ci95'][0]:+.4f}, {e['ci95'][1]:+.4f}] p={e['p']:.4f}")

    out_path = os.path.join(OUT, "revision02_inference_upgrades.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"saved {out_path}")


if __name__ == "__main__":
    main()
