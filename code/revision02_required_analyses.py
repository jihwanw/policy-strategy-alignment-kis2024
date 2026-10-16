#!/usr/bin/env python3
"""Required analyses for TECHIS-D-26-01122R1 Revision 02.

This script addresses the remaining reviewer requests without changing the raw data:
1. reconciles alignment coding and reports the complete sample flow;
2. compares the published baseline with the preferred expanded-control model on
   the supported, non-passive sample;
3. re-estimates the preferred model after excluding or reassigning Q1K1_3
   (price competitiveness);
4. documents PSM matching with replacement, comparison-firm reuse, effective
   sample size, cluster-robust ATT uncertainty, and a no-replacement sensitivity;
5. verifies that the so-called macro index is a constant rescaling of firm-level
   uncertainty and reports the preferred micro-uncertainty interaction.
"""
import json
import os
import warnings
from collections import Counter

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import linear_sum_assignment
from scipy.stats import norm
from sklearn.neighbors import NearestNeighbors
from statsmodels.discrete.discrete_model import Logit, Probit

warnings.filterwarnings("ignore")
np.random.seed(42)

import os
# Repository-relative paths (override with environment variables PSA_ROOT / KIS_2024_PATH).
# The KIS 2024 microdata file is NOT distributed with this repository; see data/README.md.
ROOT = os.environ.get("PSA_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.environ.get("KIS_2024_PATH", os.path.join(ROOT, "data", "KIS_2024_배포용(제조업).xlsx"))
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)

EXPLORE_BASE = ["Q1K1_2", "Q1K1_5", "Q1K1_8"]
EXPLOIT_BASE = ["Q1K1_1", "Q1K1_3", "Q1K1_4", "Q1K1_7"]
EXPLORE_SUPPORT = ["Q20_2", "Q20_5", "Q20_3"]
EXPLOIT_SUPPORT = ["Q20_1", "Q20_4", "Q20_6", "Q20_7"]
UNCERTAINTY_ITEMS = [f"Q1K2_{i}" for i in range(1, 9)]


def load_common_data():
    df = pd.read_excel(DATA, sheet_name=0)
    df.columns = df.columns.str.strip()
    df["prod_innov"] = ((df["Q5_1"] == 1) | (df["Q5_2"] == 1)).astype(int)
    df["bp_innov"] = df[[f"Q9_{i}" for i in range(1, 8)]].max(axis=1)
    df["has_explore_support"] = (df[EXPLORE_SUPPORT] > 0).any(axis=1).astype(int)
    df["has_exploit_support"] = (df[EXPLOIT_SUPPORT] > 0).any(axis=1).astype(int)
    df["has_any_support"] = ((df[EXPLORE_SUPPORT + EXPLOIT_SUPPORT] > 0).any(axis=1)).astype(int)
    df["support_type"] = "none"
    df.loc[(df["has_explore_support"] == 1) & (df["has_exploit_support"] == 0), "support_type"] = "exploration"
    df.loc[(df["has_explore_support"] == 0) & (df["has_exploit_support"] == 1), "support_type"] = "exploitation"
    df.loc[(df["has_explore_support"] == 1) & (df["has_exploit_support"] == 1), "support_type"] = "both"
    df["uncertainty"] = df[UNCERTAINTY_ITEMS].mean(axis=1)
    df["high_uncertainty"] = (df["uncertainty"] >= df["uncertainty"].median()).astype(int)
    df["firm_age"] = 2024 - df["설립연도"]
    df["log_employees"] = np.log(df["종사자규모"] + 1)
    df["sme"] = (df["종사자규모"] <= 2).astype(int)
    df["rd_active"] = df["Q11_4"]
    df["metro"] = df["지역"].isin([1, 2, 9]).astype(int)
    # Variable names below are the historical code identifiers used for the published estimates.
    # Their meaning is documented from the KIS 2024 codebook and questionnaire (data/item_map_2024.json):
    df["rnd_personnel"] = df["Q11_2"]        # Q11_2: innovation activity still ongoing at end-2023 [codebook 문11_2; questionnaire 문11-②]
    df["continuous_rd"] = df["Q11_3"]        # Q11_3: innovation activity abandoned or suspended [codebook 문11_3; questionnaire 문11-③]
    df["external_rd"] = df["Q11_5"]          # Q11_5: collaborative R&D with other firms/institutions [codebook 문11_5; questionnaire 문11-⑤]
    df["legal_corp"] = (df["법정유형"] == 1).astype(int)  # 법정유형 == 1: large enterprise (SBR classification 1 대기업/2 중기업/3 소기업) [codebook 리스트 정보]
    df["workforce_breadth"] = df[[f"Q21_{i}" for i in range(1, 12)]].mean(axis=1)   # Q21_1-11: perceived effect of 11 regulation types on innovation, 0-5 [codebook 문21; questionnaire 문21]
    df["training_intensity"] = df[[f"Q22_{i}" for i in range(1, 5)]].mean(axis=1)   # Q22_1-4: importance of 4 climate-change factors for the firm, 0-5 [codebook 문22; questionnaire 문22]
    df["ind_support_rate"] = df.groupby("업종")["has_any_support"].transform("mean")
    top3 = df["업종"].value_counts().head(3).index.tolist()
    for i, industry in enumerate(top3, 1):
        df[f"ind_{i}"] = (df["업종"] == industry).astype(int)
    return df


def strategy_items(mode):
    if mode == "baseline":
        return EXPLORE_BASE, EXPLOIT_BASE
    if mode == "price_excluded":
        return EXPLORE_BASE, ["Q1K1_1", "Q1K1_4", "Q1K1_7"]
    if mode == "price_reassigned":
        return EXPLORE_BASE + ["Q1K1_3"], ["Q1K1_1", "Q1K1_4", "Q1K1_7"]
    raise ValueError(mode)


def apply_strategy_and_alignment(df, mode):
    out = df.copy()
    explore_items, exploit_items = strategy_items(mode)
    out["explore_score"] = out[explore_items].mean(axis=1)
    out["exploit_score"] = out[exploit_items].mean(axis=1)
    explore_median = out["explore_score"].median()
    exploit_median = out["exploit_score"].median()
    out["strategy"] = "passive"
    out.loc[(out["explore_score"] >= explore_median) & (out["exploit_score"] < exploit_median), "strategy"] = "exploration"
    out.loc[(out["explore_score"] < explore_median) & (out["exploit_score"] >= exploit_median), "strategy"] = "exploitation"
    out.loc[(out["explore_score"] >= explore_median) & (out["exploit_score"] >= exploit_median), "strategy"] = "ambidextrous"
    out["ambidextrous"] = (out["strategy"] == "ambidextrous").astype(int)

    def alignment(row):
        if row["has_any_support"] == 0 or row["strategy"] == "passive":
            return np.nan
        if row["strategy"] == "exploration" and row["support_type"] in ("exploration", "both"):
            return 1.0
        if row["strategy"] == "exploitation" and row["support_type"] in ("exploitation", "both"):
            return 1.0
        if row["strategy"] == "ambidextrous" and row["support_type"] == "both":
            return 1.0
        return 0.0

    out["alignment"] = out.apply(alignment, axis=1)
    out["support_alignment_status"] = "unsupported"
    out.loc[(out["has_any_support"] == 1) & (out["strategy"] == "passive"), "support_alignment_status"] = "passive_supported"
    out.loc[out["alignment"] == 0, "support_alignment_status"] = "misaligned"
    out.loc[out["alignment"] == 1, "support_alignment_status"] = "aligned"
    return out, explore_items, exploit_items


def add_imr(df, expanded=True):
    out = df.copy()
    if expanded:
        first_stage_vars = ["explore_score", "exploit_score", "sme", "firm_age", "log_employees",
                            "ind_support_rate", "metro", "rnd_personnel", "legal_corp"]
    else:
        first_stage_vars = ["explore_score", "exploit_score", "sme", "firm_age", "ind_support_rate", "metro"]
    valid = out[first_stage_vars + ["has_any_support"]].dropna()
    X = sm.add_constant(valid[first_stage_vars])
    model = Probit(valid["has_any_support"], X).fit(disp=0, maxiter=300)
    out["selection_xb"] = np.nan
    out.loc[valid.index, "selection_xb"] = model.predict(X, linear=True)
    cdf = np.clip(norm.cdf(out["selection_xb"]), 1e-10, 1 - 1e-10)
    out["imr"] = np.where(out["has_any_support"] == 1, norm.pdf(out["selection_xb"]) / cdf,
                          -norm.pdf(out["selection_xb"]) / (1 - cdf))
    return out, model, first_stage_vars


EXPANDED_CONTROLS = ["rd_active", "firm_age", "sme", "log_employees", "uncertainty",
                     "rnd_personnel", "continuous_rd", "external_rd", "legal_corp",
                     "workforce_breadth", "training_intensity", "metro"]
BASELINE_CONTROLS = ["rd_active", "firm_age", "sme", "ind_1", "ind_2", "ind_3"]


def fit_lpm(data, outcome, controls):
    cols = ["alignment"] + controls + ["imr", outcome]
    valid = data[cols].dropna()
    X = sm.add_constant(valid[["alignment"] + controls + ["imr"]])
    model = sm.OLS(valid[outcome], X).fit(cov_type="HC3")
    return model, valid


def summarize_model(model, valid):
    return {
        "coefficient": float(model.params["alignment"]),
        "se_hc3": float(model.bse["alignment"]),
        "p_hc3": float(model.pvalues["alignment"]),
        "n": int(model.nobs),
        "r2": float(model.rsquared),
        "aic_second_stage_lpm": float(model.aic),
        "model": "second-stage linear probability model with HC3 standard errors",
        "sample": "supported, strategically active firms",
    }


def run_variant(common, mode):
    classified, explore_items, exploit_items = apply_strategy_and_alignment(common, mode)
    selected, first_stage, first_stage_vars = add_imr(classified, expanded=True)
    analysis = selected[selected["alignment"].isin([0.0, 1.0])].copy()
    models = {}
    for outcome in ("prod_innov", "bp_innov"):
        model, valid = fit_lpm(analysis, outcome, EXPANDED_CONTROLS)
        models[outcome] = summarize_model(model, valid)
    flow = {
        "full_sample": int(len(selected)),
        "unsupported": int((selected["has_any_support"] == 0).sum()),
        "supported_total": int((selected["has_any_support"] == 1).sum()),
        "passive_supported": int(((selected["has_any_support"] == 1) & (selected["strategy"] == "passive")).sum()),
        "supported_non_passive_analysis": int(len(analysis)),
        "aligned": int((analysis["alignment"] == 1).sum()),
        "misaligned": int((analysis["alignment"] == 0).sum()),
    }
    return {
        "mode": mode,
        "exploration_items": explore_items,
        "exploitation_items": exploit_items,
        "strategy_distribution": {str(k): int(v) for k, v in selected["strategy"].value_counts().to_dict().items()},
        "sample_flow": flow,
        "first_stage": {
            "model": "probit of any-support receipt",
            "predictors": first_stage_vars,
            "n": int(first_stage.nobs),
            "pseudo_r2": float(first_stage.prsquared),
            "industry_support_rate_is_exclusion_restriction": True,
            "metro_is_included_in_both_stages": True,
        },
        "preferred_models": models,
        "analysis_data": analysis,
    }


def baseline_and_preferred(common, preferred_variant):
    baseline_classified, _, _ = apply_strategy_and_alignment(common, "baseline")
    baseline_selected, _, _ = add_imr(baseline_classified, expanded=False)
    baseline_analysis = baseline_selected[baseline_selected["alignment"].isin([0.0, 1.0])].copy()
    comparison = {}
    for outcome in ("prod_innov", "bp_innov"):
        baseline_model, baseline_valid = fit_lpm(baseline_analysis, outcome, BASELINE_CONTROLS)
        preferred = preferred_variant["preferred_models"][outcome]
        comparison[outcome] = {
            "published_baseline": summarize_model(baseline_model, baseline_valid),
            "preferred_expanded": preferred,
            "coefficient_change_percentage_points": float((preferred["coefficient"] - baseline_model.params["alignment"]) * 100),
        }
    return comparison


def psm_diagnostics(analysis):
    covariates = EXPANDED_CONTROLS + ["explore_score", "exploit_score", "high_uncertainty",
                                     "ambidextrous", "ind_support_rate"]
    cols = covariates + ["alignment", "prod_innov", "bp_innov", "2024제조ID"]
    psm = analysis[cols].dropna().copy()
    X = sm.add_constant(psm[covariates])
    propensity_model = Logit(psm["alignment"], X).fit(disp=0, maxiter=500)
    psm["pscore"] = propensity_model.predict(X)
    treated = psm[psm["alignment"] == 1].copy()
    controls = psm[psm["alignment"] == 0].copy()

    nn = NearestNeighbors(n_neighbors=1).fit(controls[["pscore"]].values)
    distances, positions = nn.kneighbors(treated[["pscore"]].values)
    treated["match_position"] = positions.flatten()
    treated["match_distance"] = distances.flatten()
    treated = treated[treated["match_distance"] <= 0.05].copy()
    matched_controls = controls.iloc[treated["match_position"].astype(int).values].copy()
    matched_controls.index = treated.index
    matched_control_ids = matched_controls["2024제조ID"].astype(str).tolist()
    reuse = Counter(matched_control_ids)
    weights = np.array(list(reuse.values()), dtype=float)
    control_ess = float(weights.sum() ** 2 / np.square(weights).sum())

    def smd(t, c):
        denom = np.sqrt((t.var(ddof=1) + c.var(ddof=1)) / 2)
        return 0.0 if denom == 0 else float((t.mean() - c.mean()) / denom)

    smd_before = {c: abs(smd(treated[c], controls[c])) for c in covariates}
    smd_after = {c: abs(smd(treated[c], matched_controls[c])) for c in covariates}
    att = {}
    for outcome in ("prod_innov", "bp_innov"):
        differences = treated[outcome].to_numpy() - matched_controls[outcome].to_numpy()
        intercept = np.ones((len(differences), 1))
        clustered = sm.OLS(differences, intercept).fit(
            cov_type="cluster", cov_kwds={"groups": np.array(matched_control_ids)}
        )
        att[outcome] = {
            "att": float(clustered.params[0]),
            "cluster_robust_se_by_reused_control": float(clustered.bse[0]),
            "p": float(clustered.pvalues[0]),
        }

    cost = np.abs(treated["pscore"].to_numpy()[:, None] - controls["pscore"].to_numpy()[None, :])
    treated_pos, control_pos = linear_sum_assignment(cost)
    selected_dist = cost[treated_pos, control_pos]
    keep = selected_dist <= 0.05
    treated_nr = treated.iloc[treated_pos[keep]].copy()
    controls_nr = controls.iloc[control_pos[keep]].copy()
    no_replacement = {"n_pairs": int(len(treated_nr)), "caliper": 0.05, "outcomes": {}}
    for outcome in ("prod_innov", "bp_innov"):
        differences = treated_nr[outcome].to_numpy() - controls_nr[outcome].to_numpy()
        model = sm.OLS(differences, np.ones((len(differences), 1))).fit(cov_type="HC3")
        no_replacement["outcomes"][outcome] = {
            "att": float(model.params[0]), "se_hc3": float(model.bse[0]), "p": float(model.pvalues[0])
        }

    return {
        "estimand": "ATT for aligned firms",
        "propensity_model": "logit",
        "covariates": covariates,
        "caliper": 0.05,
        "matching_ratio": "1:1 nearest neighbour",
        "replacement": True,
        "treated_available": int((psm["alignment"] == 1).sum()),
        "comparison_available": int((psm["alignment"] == 0).sum()),
        "matched_pairs": int(len(treated)),
        "unique_comparison_firms": int(len(reuse)),
        "max_comparison_reuse": int(max(reuse.values())),
        "median_comparison_reuse": float(np.median(weights)),
        "effective_comparison_sample_size": control_ess,
        "effective_total_sample_size": float(len(treated) + control_ess),
        "mean_abs_smd_before": float(np.mean(list(smd_before.values()))),
        "mean_abs_smd_after": float(np.mean(list(smd_after.values()))),
        "smd_before": smd_before,
        "smd_after": smd_after,
        "att_with_replacement": att,
        "standard_error_method": "paired outcome differences with standard errors clustered by reused comparison-firm ID",
        "no_replacement_sensitivity": no_replacement,
    }


def uncertainty_diagnostics(analysis):
    out = analysis.copy()
    macro_period_constant = 0.3771346561643081
    out["macro_calibrated_exposure"] = macro_period_constant * out["uncertainty"] / out["uncertainty"].mean()
    corr = out[["uncertainty", "macro_calibrated_exposure"]].corr().iloc[0, 1]
    out["alignment_x_uncertainty"] = out["alignment"] * out["uncertainty"]
    result = {
        "period_constant": macro_period_constant,
        "correlation_with_firm_uncertainty": float(corr),
        "interpretation": "Macro-calibrated exposure is a constant rescaling of firm-level uncertainty; it is not independently identified macroeconomic uncertainty.",
        "outcomes": {},
    }
    other_controls = [c for c in EXPANDED_CONTROLS if c != "uncertainty"]
    for outcome in ("prod_innov", "bp_innov"):
        cols = ["alignment", "uncertainty", "alignment_x_uncertainty"] + other_controls + ["imr", outcome]
        valid = out[cols].dropna()
        X = sm.add_constant(valid[["alignment", "uncertainty", "alignment_x_uncertainty"] + other_controls + ["imr"]])
        model = sm.OLS(valid[outcome], X).fit(cov_type="HC3")
        result["outcomes"][outcome] = {
            "interaction": float(model.params["alignment_x_uncertainty"]),
            "se_hc3": float(model.bse["alignment_x_uncertainty"]),
            "p_hc3": float(model.pvalues["alignment_x_uncertainty"]),
            "n": int(model.nobs),
        }
    return result


def strip_runtime_objects(variant):
    return {k: v for k, v in variant.items() if k != "analysis_data"}


def write_markdown(results):
    baseline_flow = results["strategy_robustness"]["baseline"]["sample_flow"]
    comparison = results["model_comparison"]["bp_innov"]
    psm = results["psm"]
    lines = [
        "# Revision-02 Required Analysis Results", "",
        "## Sample flow (baseline strategy coding)", "",
        "| Stage | N |", "|---|---:|",
        f"| Full KIS manufacturing sample | {baseline_flow['full_sample']:,} |",
        f"| Unsupported firms | {baseline_flow['unsupported']:,} |",
        f"| Supported firms | {baseline_flow['supported_total']:,} |",
        f"| Passive supported firms excluded from alignment analysis | {baseline_flow['passive_supported']:,} |",
        f"| Supported, strategically active analysis sample | {baseline_flow['supported_non_passive_analysis']:,} |",
        f"| Aligned | {baseline_flow['aligned']:,} |",
        f"| Misaligned | {baseline_flow['misaligned']:,} |", "",
        "## Baseline and preferred BP-innovation specifications", "",
        "| Specification | Coef. | HC3 SE | p | N | R2 | AIC (second-stage LPM) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, key in (("Published baseline", "published_baseline"), ("Preferred expanded controls", "preferred_expanded")):
        m = comparison[key]
        lines.append(f"| {label} | {m['coefficient']:+.3f} | {m['se_hc3']:.3f} | {m['p_hc3']:.3f} | {m['n']:,} | {m['r2']:.3f} | {m['aic_second_stage_lpm']:.1f} |")
    lines += ["", "## Price-competitiveness item sensitivity", "",
              "| Coding | Exploration items | Exploitation items | BP coef. | p | N | Aligned | Misaligned |",
              "|---|---|---|---:|---:|---:|---:|---:|"]
    for key in ("baseline", "price_excluded", "price_reassigned"):
        v = results["strategy_robustness"][key]
        m = v["preferred_models"]["bp_innov"]
        f = v["sample_flow"]
        lines.append(f"| {key} | {', '.join(v['exploration_items'])} | {', '.join(v['exploitation_items'])} | {m['coefficient']:+.3f} | {m['p_hc3']:.3f} | {m['n']:,} | {f['aligned']:,} | {f['misaligned']:,} |")
    lines += ["", "## PSM disclosure", "",
              f"- Matching: {psm['matching_ratio']}, caliper {psm['caliper']}, with replacement.",
              f"- Available aligned/comparison firms: {psm['treated_available']:,}/{psm['comparison_available']:,}.",
              f"- Matched pairs: {psm['matched_pairs']:,}; unique comparison firms: {psm['unique_comparison_firms']:,}.",
              f"- Maximum reuse of one comparison firm: {psm['max_comparison_reuse']}; effective comparison sample size: {psm['effective_comparison_sample_size']:.1f}.",
              f"- Mean absolute SMD: {psm['mean_abs_smd_before']:.3f} before, {psm['mean_abs_smd_after']:.3f} after.",
              f"- BP ATT with replacement: {psm['att_with_replacement']['bp_innov']['att']:+.3f} (cluster-robust SE {psm['att_with_replacement']['bp_innov']['cluster_robust_se_by_reused_control']:.3f}, p={psm['att_with_replacement']['bp_innov']['p']:.3f}).",
              f"- No-replacement sensitivity: {psm['no_replacement_sensitivity']['n_pairs']:,} pairs; BP ATT {psm['no_replacement_sensitivity']['outcomes']['bp_innov']['att']:+.3f} (p={psm['no_replacement_sensitivity']['outcomes']['bp_innov']['p']:.3f}).", "",
              "## Uncertainty interpretation", "",
              f"The correlation between the macro-calibrated exposure variable and firm-level uncertainty is {results['uncertainty']['correlation_with_firm_uncertainty']:.6f}. The former is therefore only a constant rescaling of the latter, not an independently identified macroeconomic uncertainty measure.", ""]
    with open(os.path.join(OUT, "REQUIRED_ANALYSIS_RESULTS.md"), "w") as handle:
        handle.write("\n".join(lines))


def main():
    common = load_common_data()
    baseline = run_variant(common, "baseline")
    excluded = run_variant(common, "price_excluded")
    reassigned = run_variant(common, "price_reassigned")
    comparison = baseline_and_preferred(common, baseline)
    psm = psm_diagnostics(baseline["analysis_data"])
    uncertainty = uncertainty_diagnostics(baseline["analysis_data"])
    results = {
        "strategy_robustness": {
            "baseline": strip_runtime_objects(baseline),
            "price_excluded": strip_runtime_objects(excluded),
            "price_reassigned": strip_runtime_objects(reassigned),
        },
        "model_comparison": comparison,
        "psm": psm,
        "uncertainty": uncertainty,
    }
    with open(os.path.join(OUT, "revision02_required_analyses.json"), "w") as handle:
        json.dump(results, handle, indent=2)
    write_markdown(results)
    print(json.dumps({
        "sample_flow": results["strategy_robustness"]["baseline"]["sample_flow"],
        "bp_model_comparison": results["model_comparison"]["bp_innov"],
        "price_sensitivity": {
            key: value["preferred_models"]["bp_innov"]
            for key, value in results["strategy_robustness"].items()
        },
        "psm_summary": {k: psm[k] for k in ["matched_pairs", "unique_comparison_firms", "max_comparison_reuse", "effective_comparison_sample_size", "att_with_replacement", "no_replacement_sensitivity"]},
        "uncertainty": uncertainty,
    }, indent=2))


if __name__ == "__main__":
    main()
