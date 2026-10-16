#!/usr/bin/env python3
"""Sensitivity of the TIS 103561 robustness battery to removing the four relabelled controls.

Variants
  published : 12 expanded controls, first stage as published (includes Q11_2 'rnd_personnel')
  drop4_2nd : second stage without rnd_personnel (Q11_2), continuous_rd (Q11_3),
              workforce_breadth (Q21 mean), training_intensity (Q22 mean); first stage as published
  drop4_both: the four variables removed from BOTH the first-stage probit and the second stage

For each variant: preferred LPM (BP, product), 1000-replication bootstrap of the full
two-stage procedure (same seeds as revision02_inference_upgrades.py), PSM diagnostics
(psm_diagnostics from revision02_required_analyses), IV/2SLS with three LOO instruments and
Hansen J (re-implemented from revision_analyses.py lines 438-505), Oster (2019) delta*
(revision_analyses.py lines 507-528, Rmax = 1.3 R2_full).
Output: results/sensitivity_drop4_controls.json
"""
import json, os, sys, time
import numpy as np, pandas as pd, statsmodels.api as sm
from scipy import stats as sp_stats
from scipy.stats import norm
from statsmodels.discrete.discrete_model import Probit

CODE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CODE)
import revision02_required_analyses as r  # noqa: E402  (DATA/ROOT resolved there; override with KIS_2024_PATH / PSA_ROOT)

r.OUT = os.path.join(r.ROOT, "results"); os.makedirs(r.OUT, exist_ok=True)
DROP = ["rnd_personnel", "continuous_rd", "workforce_breadth", "training_intensity"]
PUBLISHED_CONTROLS = list(r.EXPANDED_CONTROLS)
PUBLISHED_FS = ["explore_score", "exploit_score", "sme", "firm_age", "log_employees", "ind_support_rate", "metro", "rnd_personnel", "legal_corp"]
N_BOOT = 1000


def add_imr_with(df, fs_vars):
    out = df.copy()
    valid = out[fs_vars + ["has_any_support"]].dropna()
    X = sm.add_constant(valid[fs_vars])
    model = Probit(valid["has_any_support"], X).fit(disp=0, maxiter=300)
    out["selection_xb"] = np.nan
    out.loc[valid.index, "selection_xb"] = model.predict(X, linear=True)
    cdf = np.clip(norm.cdf(out["selection_xb"]), 1e-10, 1 - 1e-10)
    out["imr"] = np.where(out["has_any_support"] == 1, norm.pdf(out["selection_xb"]) / cdf, -norm.pdf(out["selection_xb"]) / (1 - cdf))
    return out, model


def pipeline(raw, controls, fs_vars, loo=False):
    df = raw.copy()
    if loo:
        grp = df.groupby("업종")["has_any_support"]; cnt = grp.transform("count"); smm = grp.transform("sum")
        df["ind_support_rate"] = np.where(cnt > 1, (smm - df["has_any_support"]) / (cnt - 1), np.nan)
    else:
        df["ind_support_rate"] = df.groupby("업종")["has_any_support"].transform("mean")
    classified, _, _ = r.apply_strategy_and_alignment(df, "baseline")
    selected, fs = add_imr_with(classified, fs_vars)
    analysis = selected[selected["alignment"].isin([0.0, 1.0])].copy()
    return analysis, fs


def lpm(analysis, outcome, controls):
    m, valid = r.fit_lpm(analysis, outcome, controls)
    return {"coef": float(m.params["alignment"]), "se_hc3": float(m.bse["alignment"]), "p_hc3": float(m.pvalues["alignment"]),
            "n": int(m.nobs), "r2": float(m.rsquared)}


def bootstrap(raw, controls, fs_vars):
    boot, failures = [], 0
    for b in range(N_BOOT):
        sample = raw.sample(n=len(raw), replace=True, random_state=10_000 + b).reset_index(drop=True)
        try:
            analysis, _ = pipeline(sample, controls, fs_vars)
            m, _ = r.fit_lpm(analysis, "bp_innov", controls)
            boot.append(float(m.params["alignment"]))
        except Exception:
            failures += 1
    boot = np.array(boot)
    return {"replications": int(len(boot)), "failures": failures, "boot_se": float(boot.std(ddof=1)),
            "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))], "boot_mean": float(boot.mean())}


def iv_and_oster(analysis, controls):
    d = analysis.copy()
    loo = lambda x: (x.sum() - x) / (len(x) - 1) if len(x) > 1 else x
    d["regional_align_rate"] = d.groupby("지역")["alignment"].transform(loo)
    d["cohort_decade"] = (d["설립연도"] // 10) * 10
    d["ind_cohort_align_rate"] = d.groupby(["업종", "cohort_decade"])["alignment"].transform(loo)
    d["cohort_align_rate"] = d.groupby("cohort_decade")["alignment"].transform(loo)
    ivs = ["regional_align_rate", "ind_cohort_align_rate", "cohort_align_rate"]
    cols = ivs + controls
    data = d[cols + ["alignment", "prod_innov", "bp_innov", "imr"]].dropna()
    X1 = sm.add_constant(data[cols]); fs = sm.OLS(data["alignment"], X1).fit(cov_type="HC3")
    R = np.zeros((3, len(fs.params)))
    for i, v in enumerate(ivs): R[i, list(fs.params.index).index(v)] = 1
    F = float(fs.f_test(R).fvalue)
    data["align_hat"] = fs.predict(X1)
    out = {"first_stage_F": F, "first_stage_r2": float(fs.rsquared), "n": int(fs.nobs)}
    for o in ("bp_innov", "prod_innov"):
        X2 = sm.add_constant(data[["align_hat"] + controls + ["imr"]]); m2 = sm.OLS(data[o], X2).fit(cov_type="HC3")
        out[o] = {"iv_coef": float(m2.params["align_hat"]), "iv_se": float(m2.bse["align_hat"]), "iv_p": float(m2.pvalues["align_hat"])}
    resid = data["bp_innov"] - out["bp_innov"]["iv_coef"] * data["align_hat"]
    J = sm.OLS(resid, sm.add_constant(data[cols])).fit(); J_stat = J.nobs * J.rsquared
    out["hansen_J"] = float(J_stat); out["hansen_p"] = float(1 - sp_stats.chi2.cdf(J_stat, 2))
    # Oster
    rd = analysis[["alignment", "bp_innov"]].dropna()
    m_r = sm.OLS(rd["bp_innov"], sm.add_constant(rd[["alignment"]])).fit()
    fd = analysis[["alignment", "bp_innov"] + controls + ["imr"]].dropna()
    m_f = sm.OLS(fd["bp_innov"], sm.add_constant(fd[["alignment"] + controls + ["imr"]])).fit()
    b_r, r2_r, b_f, r2_f = m_r.params["alignment"], m_r.rsquared, m_f.params["alignment"], m_f.rsquared
    rmax = min(1.3 * r2_f, 1.0)
    delta = (b_f * (rmax - r2_f)) / ((b_r - b_f) * (r2_f - r2_r) + 1e-9)
    oster = {"beta_restricted": float(b_r), "r2_restricted": float(r2_r), "beta_full": float(b_f), "r2_full": float(r2_f), "r_max": float(rmax), "delta_star": float(delta)}
    return out, oster


def main():
    raw = r.load_common_data()
    variants = {
        "published": (PUBLISHED_CONTROLS, PUBLISHED_FS),
        "drop4_2nd": ([c for c in PUBLISHED_CONTROLS if c not in DROP], PUBLISHED_FS),
        "drop4_both": ([c for c in PUBLISHED_CONTROLS if c not in DROP], [v for v in PUBLISHED_FS if v not in DROP]),
    }
    results = {}
    for name, (controls, fs_vars) in variants.items():
        t0 = time.time(); print(f"\n=== {name}: {len(controls)} controls; first stage {len(fs_vars)} vars ===", flush=True)
        analysis, fs = pipeline(raw, controls, fs_vars)
        res = {"controls": controls, "first_stage_vars": fs_vars, "first_stage_pseudo_r2": float(fs.prsquared),
               "lpm": {o: lpm(analysis, o, controls) for o in ("bp_innov", "prod_innov")}}
        print("  LPM BP  :", {k: round(v, 4) for k, v in res["lpm"]["bp_innov"].items()})
        print("  LPM Prod:", {k: round(v, 4) for k, v in res["lpm"]["prod_innov"].items()})
        r.EXPANDED_CONTROLS = controls  # psm_diagnostics reads the module global
        psm = r.psm_diagnostics(analysis)
        res["psm"] = {k: psm[k] for k in ("matched_pairs", "unique_comparison_firms", "max_comparison_reuse", "effective_comparison_sample_size", "mean_abs_smd_before", "mean_abs_smd_after", "att_with_replacement", "no_replacement_sensitivity")}
        print("  PSM ATT (with repl.):", json.dumps(psm["att_with_replacement"]["bp_innov"])[:160])
        print("  PSM no-repl:", json.dumps(psm["no_replacement_sensitivity"]["outcomes"]["bp_innov"])[:160] if "outcomes" in psm["no_replacement_sensitivity"] else psm["no_replacement_sensitivity"])
        iv, oster = iv_and_oster(analysis, controls)
        res["iv"], res["oster"] = iv, oster
        print(f"  IV: F={iv['first_stage_F']:.1f}, BP beta={iv['bp_innov']['iv_coef']:+.3f} (p={iv['bp_innov']['iv_p']:.3f}), Hansen J={iv['hansen_J']:.1f} (p={iv['hansen_p']:.3f})")
        print(f"  Oster: beta_r={oster['beta_restricted']:+.3f} R2_r={oster['r2_restricted']:.3f} | beta_f={oster['beta_full']:+.3f} R2_f={oster['r2_full']:.3f} | Rmax={oster['r_max']:.3f} | delta*={oster['delta_star']:.2f}")
        print(f"  bootstrap ({N_BOOT}) ...", flush=True)
        res["bootstrap"] = bootstrap(raw, controls, fs_vars)
        print(f"  bootstrap SE={res['bootstrap']['boot_se']:.4f} CI95={np.round(res['bootstrap']['ci95'], 4).tolist()} failures={res['bootstrap']['failures']}  [{time.time()-t0:.0f}s]")
        results[name] = res
    r.EXPANDED_CONTROLS = PUBLISHED_CONTROLS
    json.dump(results, open(os.path.join(r.OUT, "sensitivity_drop4_controls.json"), "w"), indent=1, default=float)
    print("\nsaved", os.path.join(r.OUT, "sensitivity_drop4_controls.json"))


if __name__ == "__main__":
    main()
