"""Generate docs/RESULTS.md and the README "Study at a glance" block from the archived results JSON files.

Every number in the generated Markdown is read from a results file; the source file and key are printed under
each table. Figures are converted from figures/*.pdf to figures/png/*.png with pdftoppm (poppler) so that GitHub
can render them. Run from anywhere:

    python code/make_results_md.py
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = ROOT / "figures"
PNG = FIG / "png"
DOCS = ROOT / "docs"
PNG.mkdir(exist_ok=True)

J = lambda p: json.loads((RES / p).read_text())
r02 = J("revision02_required_analyses.json")
r1 = J("revision_analyses/revision_analyses_results.json")
inf = J("revision02_inference_upgrades.json")
kis = J("kis_analysis_results.json")
rob = J("robustness_results.json")
fs = J("first_stage_validation/first_stage_coefs.json")
pca = J("pca_validation/pca_validation.json")
sens = J("sensitivity_drop4_controls.json")
corr = J("tax_uptake_correlations_sec33_20261016.json")
imap = json.loads((ROOT / "data/item_map_2024.json").read_text())

SRC = {"r02": "results/revision02_required_analyses.json", "r1": "results/revision_analyses/revision_analyses_results.json",
       "inf": "results/revision02_inference_upgrades.json", "kis": "results/kis_analysis_results.json",
       "rob": "results/robustness_results.json", "fs": "results/first_stage_validation/first_stage_coefs.json",
       "pca": "results/pca_validation/pca_validation.json", "sens": "results/sensitivity_drop4_controls.json",
       "corr": "results/tax_uptake_correlations_sec33_20261016.json"}

def c(x): return f"{x:+.3f}"
def f3(x): return f"{x:.3f}"
def f2(x): return f"{x:.2f}"
def p(x): return "< 0.001" if x < 0.0005 else f"{x:.3f}"
def pp(x): return f"{100*x:.1f} pp"
def stars(x): return "***" if x < 0.01 else "**" if x < 0.05 else "*" if x < 0.10 else ""
def src(*keys): return "*Source: " + "; ".join(f"`{SRC[k]}` → `{path}`" for k, path in keys) + "*\n"
def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out) + "\n\n"

# ----------------------------------------------------------------------------------------------- figures -> png
FIGS = [("Fig1_figure3_interactions", "figure3_interactions.pdf", "Fig. 1. Marginal effect of alignment on business-process innovation at low, mean and high firm-level uncertainty exposure (preferred specification; 95% CIs from the HC3 covariance)."),
        ("Fig2_figure4_marginal_effects", "figure4_marginal_effects.pdf", "Fig. 2. Conditional alignment effects on business-process innovation by moderator level from the unified interaction model (other moderators at sample means; delta-method 95% CIs)."),
        ("Fig3_figure5_ambidextrous_ushape", "figure5_ambidextrous_ushape.pdf", "Fig. 3. Fitted quadratic component for ambidextrous firms across the standardized continuous-alignment range (exploratory)."),
        ("Fig4_psm_balance_relabelled", "Fig4_psm_balance_relabelled.pdf", "Fig. 4. Covariate balance before and after propensity-score matching on 17 covariates (axis labels as corrected at proof stage).")]
have_pdftoppm = shutil.which("pdftoppm") is not None
for name, pdf, _ in FIGS:
    src_pdf = FIG / pdf
    if not src_pdf.exists():
        print("missing figure", src_pdf); continue
    if have_pdftoppm:
        subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", str(src_pdf), str(PNG / name)], check=True)
    elif not (PNG / f"{name}.png").exists():
        print("pdftoppm not found and no PNG present for", name)

# ----------------------------------------------------------------------------------------------- tables
base = r02["strategy_robustness"]["baseline"]
flow = base["sample_flow"]; dist = base["strategy_distribution"]
mc = r02["model_comparison"]; psm = r02["psm"]; unc = r02["uncertainty"]
sel = r1["R1_5_alt_selection"]; tax = r1["R1_1_tax_dual"]; quad = r1["R1_7_quadratic_ambidextrous"]
ident = r1["R2_3_identification"]; uni = r1["R2_6_unified_interaction"]; pd_ = r1["R2_7_portfolio_diversity"]; ap = r1["R2_8_ambidextrous_portfolio"]
ce = inf["unified_interaction"]["conditional_effects_at_other_moderator_means"]
bp_pref = mc["bp_innov"]["preferred_expanded"]; bp_base = mc["bp_innov"]["published_baseline"]
pr_pref = mc["prod_innov"]["preferred_expanded"]; pr_base = mc["prod_innov"]["published_baseline"]

parts = []
parts.append(f"""# Results of the article, regenerated from the archived results files

Every number below is read from a file in `results/` by `code/make_results_md.py`; the source file and key are given
under each table. Table numbers in brackets refer to the published article (Technology in Society, article 103561,
https://doi.org/10.1016/j.techsoc.2026.103561). Coefficients are linear-probability-model estimates (probability points;
×100 = percentage points), standard errors are HC3 unless stated, and *** / ** / * mark p < 0.01 / 0.05 / 0.10.
Variable labels follow the proof-stage corrections documented in `docs/LABEL_CORRECTIONS.md`.

## 1. Sample flow and strategy types [Tables 3–4]

""")
parts.append(table(["Stage", "N"], [
    ["Full KIS 2024 manufacturing sample", f"{flow['full_sample']:,}"],
    ["Unsupported firms (excluded from the alignment analysis; kept in the first stage)", f"{flow['unsupported']:,}"],
    ["Supported firms", f"{flow['supported_total']:,}"],
    ["— passive supported firms (no identifiable strategic orientation; excluded)", f"{flow['passive_supported']:,}"],
    ["— supported, strategically active firms (analysis sample)", f"{flow['supported_non_passive_analysis']:,}"],
    ["— — aligned", f"{flow['aligned']:,}"], ["— — misaligned", f"{flow['misaligned']:,}"]]))
parts.append(src(("r02", "strategy_robustness.baseline.sample_flow")))
parts.append(table(["Strategy type (full sample)", "N", "%"], [[k.capitalize(), f"{v:,}", f"{100*v/flow['full_sample']:.1f}"] for k, v in
             [("exploration", dist["exploration"]), ("exploitation", dist["exploitation"]), ("ambidextrous", dist["ambidextrous"]), ("passive", dist["passive"])]]))
parts.append(src(("r02", "strategy_robustness.baseline.strategy_distribution")))
parts.append(table(["Support portfolio received (full sample)", "N"], [[k, f"{v:,}"] for k, v in kis["support_dist"].items()]))
parts.append(src(("kis", "support_dist")) + "\n")

parts.append("## 2. Strategy items: principal components, reliability and CFA [Table 2, Appendix D]\n\n")
items = pca["items"]; lab = {it["variable"]: it.get("short_label_en", "") for it in imap["items"]}
Lv = pca["loadings_varimax"]
parts.append(table(["Item", "Label", "PC1 (exploration)", "PC2 (exploitation)", "Communality"],
             [[it, lab.get(it, ""), c(Lv[i][0]), c(Lv[i][1]), f2(Lv[i][0]**2 + Lv[i][1]**2)] for i, it in enumerate(items)] +
             [["Eigenvalue", "", f2(pca["eigenvalues"][0]), f2(pca["eigenvalues"][1]), ""]]))
parts.append(f"KMO = {f3(pca['kmo'])}; Bartlett χ²({pca['bartlett_df']}) = {pca['bartlett_chi2']:.1f} (p {p(pca['bartlett_p'])}); "
             f"Cronbach's α: exploration {f2(pca['cronbach_explore'])}, exploitation {f2(pca['cronbach_exploit'])}, uncertainty index {f3(pca['cronbach_uncertainty'])}. "
             f"Two-correlated-factor CFA (semopy, ML): χ²({int(pca['cfa_df'])}) = {pca['cfa_chi2']:.1f}, CFI = {f2(pca['cfa_cfi'])}, TLI = {f2(pca['cfa_tli'])}, RMSEA = {f2(pca['cfa_rmsea'])}, AGFI = {f2(pca['cfa_agfi'])}.\n\n")
parts.append(src(("pca", "loadings_varimax, eigenvalues, kmo, bartlett_*, cronbach_*, cfa_*")) +
             "The archived rotation was not fully converged; a re-run (`pca_validation_rerun_20261016.json`) moves two loadings by < 0.001 (see README).\n\n")

parts.append("## 3. Main estimates: alignment and innovation outcomes [Tables 6–7]\n\n")
parts.append(table(["Specification", "Product innovation", "BP innovation"], [
    ["Baseline (R&D-active, age, SME, 3 industry indicators)", f"{c(pr_base['coefficient'])} ({f3(pr_base['se_hc3'])}), p = {p(pr_base['p_hc3'])}", f"{c(bp_base['coefficient'])}{stars(bp_base['p_hc3'])} ({f3(bp_base['se_hc3'])}), p = {p(bp_base['p_hc3'])}"],
    ["Preferred (12 controls)", f"{c(pr_pref['coefficient'])} ({f3(pr_pref['se_hc3'])}), p = {p(pr_pref['p_hc3'])}", f"{c(bp_pref['coefficient'])}{stars(bp_pref['p_hc3'])} ({f3(bp_pref['se_hc3'])}), p = {p(bp_pref['p_hc3'])}"],
    ["R² baseline → preferred", f"{f3(pr_base['r2'])} → {f3(pr_pref['r2'])}", f"{f3(bp_base['r2'])} → {f3(bp_pref['r2'])}"],
    ["AIC (second-stage LPM) baseline → preferred", f"{pr_base['aic_second_stage_lpm']:.1f} → {pr_pref['aic_second_stage_lpm']:.1f}", f"{bp_base['aic_second_stage_lpm']:.1f} → {bp_pref['aic_second_stage_lpm']:.1f}"],
    ["N", f"{pr_pref['n']:,}", f"{bp_pref['n']:,}"]]))
parts.append(f"Reading: in the preferred specification, aligned firms are {pp(bp_pref['coefficient'])} more likely to report a business-process innovation "
             f"than misaligned firms (p = {p(bp_pref['p_hc3'])}); the product-innovation estimate is small and not significant. "
             f"Moving from the baseline to the preferred controls lowers the BP estimate by {abs(mc['bp_innov']['coefficient_change_percentage_points']):.1f} pp.\n\n")
parts.append(src(("r02", "model_comparison")) + "\n")

bs = inf["bootstrap"]; loo = inf["loo_support_rate"]
parts.append("## 4. Inference checks on the preferred BP estimate [Section 5.1]\n\n")
parts.append(table(["Check", "Estimate", "SE", "95% CI / p"], [
    ["HC3 (point estimate)", c(inf["point_estimate"]["coefficient"]), f3(inf["point_estimate"]["se_hc3"]), f"p = {p(inf['point_estimate']['p_hc3'])}"],
    [f"Nonparametric bootstrap of the full two-stage procedure ({bs['replications_successful']:,} replications)", c(bs["boot_mean"]) + " (mean)", f3(bs["bootstrap_se"]), f"[{c(bs['percentile_ci_95'][0])}, {c(bs['percentile_ci_95'][1])}]; p ≈ {p(bs['normal_p_using_bootstrap_se'])}"],
    ["Leave-one-out industry support rate in the selection equation", c(loo["coefficient"]), f3(loo["se_hc3"]), f"p = {p(loo['p_hc3'])} (N = {loo['n']:,})"]]))
parts.append(src(("inf", "point_estimate, bootstrap, loo_support_rate")) + "\n")

parts.append("## 5. Alternative selection equations [Table 8, Table E.1]\n\n")
pr2 = fs["pseudo_r2"]
rows = []
for key, label, prk in [("spec_A_any", "A: any support (main)", "spec_A"), ("spec_B_explore", "B-explore: exploration support", "spec_B_explore"), ("spec_B_exploitation", "B-exploit: exploitation support", "spec_B_exploit")]:
    s_ = sel[key]
    rows.append([label, f3(pr2[prk]), f"{c(s_['bp_innov']['coef'])}{stars(s_['bp_innov']['p'])} ({f3(s_['bp_innov']['se'])}), p = {p(s_['bp_innov']['p'])}", f"{c(s_['prod_innov']['coef'])}{stars(s_['prod_innov']['p'])} ({f3(s_['prod_innov']['se'])}), p = {p(s_['prod_innov']['p'])}"])
parts.append(table(["First-stage specification", "First-stage pseudo-R²", "Alignment → BP innovation", "Alignment → product innovation"], rows))
parts.append(src(("r1", "R1_5_alt_selection"), ("fs", "pseudo_r2")) + "\n")
fs_rows = []
for var in fs["spec_A_first_stage"]:
    a, b, e = fs["spec_A_first_stage"][var], fs["spec_B_explore_first_stage"][var], fs["spec_B_exploit_first_stage"][var]
    name = next((cn for cn, cc in imap["constructs"].items() if cn == var), var)
    label = imap["constructs"].get(var, {}).get("paper_label", var).split(" (label corrected")[0]
    fs_rows.append([f"{label} (`{var}`)", f"{c(a['coef'])}{stars(a['p'])}", f"{c(b['coef'])}{stars(b['p'])}", f"{c(e['coef'])}{stars(e['p'])}"])
fs_rows.append(["Pseudo-R²", f3(pr2["spec_A"]), f3(pr2["spec_B_explore"]), f3(pr2["spec_B_exploit"])])
fs_rows.append(["N", f"{fs['n_obs']:,}", f"{fs['n_obs']:,}", f"{fs['n_obs']:,}"])
parts.append("First-stage probit coefficients (Table E.1):\n\n" + table(["First-stage covariate", "Spec A (any support)", "Spec B-explore", "Spec B-exploit"], fs_rows))
parts.append(src(("fs", "spec_*_first_stage, pseudo_r2")) + "\n")

parts.append("## 6. Sensitivity to the price-competitiveness item [Table 9 / B.2]\n\n")
rows = []
for key, label in [("baseline", "Baseline theoretical assignment"), ("price_excluded", "Q1K1_3 excluded"), ("price_reassigned", "Q1K1_3 assigned to exploration")]:
    v = r02["strategy_robustness"][key]; m = v["preferred_models"]["bp_innov"]; sf = v["sample_flow"]
    rows.append([label, f"{c(m['coefficient'])}{stars(m['p_hc3'])}", f3(m["se_hc3"]), p(m["p_hc3"]), f"{m['n']:,}", f"{sf['aligned']:,}/{sf['misaligned']:,}"])
parts.append(table(["Strategy coding", "BP coef.", "HC3 SE", "p", "N", "Aligned/misaligned"], rows))
parts.append(src(("r02", "strategy_robustness.{baseline,price_excluded,price_reassigned}.preferred_models.bp_innov")) + "\n")

parts.append("## 7. Tax-incentive reclassification [Table B.1, Section 5.4]\n\n")
parts.append(table(["Coding of tax incentives (Q20_1)", "BP innovation", "Product innovation"], [
    ["Exploitation-oriented only (published; baseline controls)", f"{c(bp_base['coefficient'])}{stars(bp_base['p_hc3'])} ({f3(bp_base['se_hc3'])}), p = {p(bp_base['p_hc3'])}", f"{c(pr_base['coefficient'])} ({f3(pr_base['se_hc3'])}), p = {p(pr_base['p_hc3'])}"],
    ["Dual-purpose (matches both orientations)", f"{c(tax['bp_innov']['coef'])} ({f3(tax['bp_innov']['se'])}), p = {p(tax['bp_innov']['p'])}", f"{c(tax['prod_innov']['coef'])} ({f3(tax['prod_innov']['se'])}), p = {p(tax['prod_innov']['p'])}"]]))
parts.append("Reading: the preferred association depends on classifying tax incentives as exploitation-oriented; under the dual-purpose coding it vanishes.\n\n")
parts.append(src(("r1", "R1_1_tax_dual"), ("r02", "model_comparison.*.published_baseline")) + "\n")

parts.append("## 8. Alternative operationalisations of alignment [Table 10] and portfolio analyses [Section 5.11]\n\n")
parts.append(table(["Alignment measure (baseline four-control specification)", "BP coef.", "p", "N"], [
    ["Binary {0,1} (baseline)", c(rob["baseline_bp_innov"]["coef"]) + stars(rob["baseline_bp_innov"]["p"]), p(rob["baseline_bp_innov"]["p"]), f"{rob['baseline_bp_innov']['n']:,}"],
    ["Continuous cosine similarity", c(rob["continuous_bp_innov"]["coef"]) + stars(rob["continuous_bp_innov"]["p"]), p(rob["continuous_bp_innov"]["p"]), f"{rob['continuous_bp_innov']['n']:,}"],
    ["Strict (firms receiving both support types)", c(rob["strict_bp_innov"]["coef"]) + stars(rob["strict_bp_innov"]["p"]), p(rob["strict_bp_innov"]["p"]), f"{rob['strict_bp_innov']['n']:,}"],
    ["Portfolio alignment (share of received instruments matching strategy), main effect", c(pd_["bp_innov"]["portfolio_main"]), "see article Table 10 (p < 0.01); SE/p not stored in the archived file", f"{pd_['bp_innov']['n']:,}"]]))
parts.append(src(("rob", "baseline_bp_innov, continuous_bp_innov, strict_bp_innov"), ("r1", "R2_7_portfolio_diversity.bp_innov.portfolio_main")) + "\n")
parts.append(table(["Portfolio alignment × instrument diversity", "Coefficient", "p", "N"], [
    ["BP innovation", c(pd_["bp_innov"]["interaction"]), p(pd_["bp_innov"]["interaction_p"]), f"{pd_['bp_innov']['n']:,}"],
    ["Product innovation", c(pd_["prod_innov"]["interaction"]), p(pd_["prod_innov"]["interaction_p"]), f"{pd_['prod_innov']['n']:,}"]]))
parts.append(src(("r1", "R2_7_portfolio_diversity")) + "\n")

parts.append("## 9. Uncertainty exposure as a moderator (H2) [Section 5.7, Fig. 1]\n\n")
parts.append(table(["Alignment × firm-level uncertainty (preferred specification)", "Coefficient", "HC3 SE", "p", "N"], [
    ["BP innovation", c(unc["outcomes"]["bp_innov"]["interaction"]) + stars(unc["outcomes"]["bp_innov"]["p_hc3"]), f3(unc["outcomes"]["bp_innov"]["se_hc3"]), p(unc["outcomes"]["bp_innov"]["p_hc3"]), f"{unc['outcomes']['bp_innov']['n']:,}"],
    ["Product innovation", c(unc["outcomes"]["prod_innov"]["interaction"]), f3(unc["outcomes"]["prod_innov"]["se_hc3"]), p(unc["outcomes"]["prod_innov"]["p_hc3"]), f"{unc['outcomes']['prod_innov']['n']:,}"]]))
parts.append(f"The 'macro-calibrated exposure' variable equals {unc['period_constant']:.3f} × firm uncertainty / mean (correlation with firm-level uncertainty = {unc['correlation_with_firm_uncertainty']:.3f}); "
             "it carries no independent macro variation, so inference on H2 rests on the firm-level interaction above.\n\n")
parts.append(src(("r02", "uncertainty")) + "\n")
parts.append(f"![{FIGS[0][2]}](../figures/png/{FIGS[0][0]}.png)\n\n*{FIGS[0][2]}*\n\n")

parts.append("## 10. Unified interaction model: size, uncertainty and R&D activity (H3 and exploratory) [Table 11, Fig. 2]\n\n")
rows = [["Alignment (main effect; extrapolated baseline at zero moderators)", c(uni["prod_innov"]["align_main"]), "", c(uni["bp_innov"]["align_main"]), ""],
        ["Alignment × log(employee size class + 1)", c(uni["prod_innov"]["int_size"]), p(uni["prod_innov"]["int_size_p"]), c(uni["bp_innov"]["int_size"]), p(uni["bp_innov"]["int_size_p"])],
        ["Alignment × micro-uncertainty", c(uni["prod_innov"]["int_uncertainty"]), p(uni["prod_innov"]["int_unc_p"]), c(uni["bp_innov"]["int_uncertainty"]) + stars(uni["bp_innov"]["int_unc_p"]), p(uni["bp_innov"]["int_unc_p"])],
        ["Alignment × R&D-active", c(uni["prod_innov"]["int_rd"]) + stars(uni["prod_innov"]["int_rd_p"]), p(uni["prod_innov"]["int_rd_p"]), c(uni["bp_innov"]["int_rd"]) + stars(uni["bp_innov"]["int_rd_p"]), p(uni["bp_innov"]["int_rd_p"])],
        ["N", f"{uni['prod_innov']['n']:,}", "", f"{uni['bp_innov']['n']:,}", ""]]
parts.append(table(["Term", "Product innovation", "p", "BP innovation", "p"], rows))
parts.append(src(("r1", "R2_6_unified_interaction")) + "\n")
def ce_row(name, label):
    e = ce[name]; return [label, c(e["effect"]), f"[{c(e['ci95'][0])}, {c(e['ci95'][1])}]", p(e["p"])]
parts.append("Conditional alignment effects on BP innovation (other moderators at their sample means; delta-method 95% CIs):\n\n" +
             table(["Evaluation point", "Effect", "95% CI", "p"], [ce_row(k, l) for k, l in [("all_at_means", "all moderators at means"), ("uncertainty_low_minus1sd", "uncertainty −1 SD"), ("uncertainty_high_plus1sd", "uncertainty +1 SD")] + [(k, {"rd_active_0": "not R&D-active", "rd_active_1": "R&D-active", "size_p25": "firm size at the 25th percentile", "size_p75": "firm size at the 75th percentile"}.get(k, k.replace("_", " "))) for k in ce if k not in ("all_at_means", "uncertainty_low_minus1sd", "uncertainty_high_plus1sd")]]))
parts.append(src(("inf", "unified_interaction.conditional_effects_at_other_moderator_means")) + "\n")
parts.append(f"![{FIGS[1][2]}](../figures/png/{FIGS[1][0]}.png)\n\n*{FIGS[1][2]}*\n\n")

parts.append("## 11. Exploratory: ambidextrous firms [Tables 12–13, Fig. 3]\n\n")
parts.append(table(["Quadratic specification on ambidextrous firms", "Product innovation", "p", "BP innovation", "p"], [
    ["Continuous alignment (linear)", c(quad["prod_innov"]["linear"]), p(quad["prod_innov"]["linear_p"]), c(quad["bp_innov"]["linear"]), p(quad["bp_innov"]["linear_p"])],
    ["Continuous alignment² (quadratic)", c(quad["prod_innov"]["quadratic"]) + stars(quad["prod_innov"]["quad_p"]), p(quad["prod_innov"]["quad_p"]), c(quad["bp_innov"]["quadratic"]) + stars(quad["bp_innov"]["quad_p"]), p(quad["bp_innov"]["quad_p"])],
    ["Turning point (standardized alignment)", f2(quad["prod_innov"]["turning"]), "", f2(quad["bp_innov"]["turning"]), ""],
    ["N", f"{quad['prod_innov']['n']:,}", "", f"{quad['bp_innov']['n']:,}", ""]]))
parts.append(src(("r1", "R1_7_quadratic_ambidextrous")) + "\n")
parts.append(table(["Portfolio alignment × ambidextrous (full analysis sample)", "Product innovation", "p", "BP innovation", "p"], [
    ["Portfolio alignment (main effect)", c(ap["prod_innov"]["portfolio_main"]), "", c(ap["bp_innov"]["portfolio_main"]), ""],
    ["Ambidextrous (main effect)", c(ap["prod_innov"]["amb_main"]), "", c(ap["bp_innov"]["amb_main"]), ""],
    ["Portfolio alignment × ambidextrous", c(ap["prod_innov"]["interaction"]), p(ap["prod_innov"]["interaction_p"]), c(ap["bp_innov"]["interaction"]) + stars(ap["bp_innov"]["interaction_p"]), p(ap["bp_innov"]["interaction_p"])],
    ["N", f"{ap['prod_innov']['n']:,}", "", f"{ap['bp_innov']['n']:,}", ""]]))
parts.append(src(("r1", "R2_8_ambidextrous_portfolio")) + "\n")
parts.append(f"![{FIGS[2][2]}](../figures/png/{FIGS[2][0]}.png)\n\n*{FIGS[2][2]}*\n\n")

parts.append("## 12. Identification exercises: PSM, IV and Oster sensitivity [Section 5.10, Tables B.3–B.5, Fig. 4]\n\n")
att = psm["att_with_replacement"]; nr = psm["no_replacement_sensitivity"]
parts.append(table(["Propensity-score matching diagnostic", "Value"], [
    ["Treated (aligned) / comparison (misaligned) firms available", f"{psm['treated_available']:,} / {psm['comparison_available']}"],
    ["Matching", f"{psm['matching_ratio']}, with replacement, caliper {psm['caliper']}, logit propensity score on 17 covariates"],
    ["Matched pairs / unique comparison firms", f"{psm['matched_pairs']:,} / {psm['unique_comparison_firms']}"],
    ["Maximum / median reuse of a comparison firm", f"{psm['max_comparison_reuse']} / {psm['median_comparison_reuse']:.0f}"],
    ["Effective comparison sample size / effective total", f"{psm['effective_comparison_sample_size']:.1f} / {psm['effective_total_sample_size']:.1f}"],
    ["Mean \\|SMD\\| before → after matching", f"{f3(psm['mean_abs_smd_before'])} → {f3(psm['mean_abs_smd_after'])}"],
    ["ATT on BP innovation (SE clustered by reused comparison firm)", f"{c(att['bp_innov']['att'])} (SE {f3(att['bp_innov']['cluster_robust_se_by_reused_control'])}, p = {p(att['bp_innov']['p'])})"],
    ["ATT on product innovation", f"{c(att['prod_innov']['att'])} (SE {f3(att['prod_innov']['cluster_robust_se_by_reused_control'])}, p = {p(att['prod_innov']['p'])})"],
    ["Without replacement: pairs; ATT on BP / product", f"{nr['n_pairs']}; {c(nr['outcomes']['bp_innov']['att'])} (p = {p(nr['outcomes']['bp_innov']['p'])}) / {c(nr['outcomes']['prod_innov']['att'])} (p = {p(nr['outcomes']['prod_innov']['p'])})"]]))
parts.append(src(("r02", "psm")) + "\n")
parts.append(f"![{FIGS[3][2]}](../figures/png/{FIGS[3][0]}.png)\n\n*{FIGS[3][2]}*\n\n")
iv = ident["iv_2sls"]
parts.append(table(["Instrumental variables (2SLS; three leave-one-out alignment-rate instruments)", "Value"], [
    ["First-stage coefficients: regional / industry-by-cohort / cohort-decade alignment rate", f"{c(iv['instrument_coefs']['regional'])} / {c(iv['instrument_coefs']['ind_cohort'])} / {c(iv['instrument_coefs']['cohort'])}"],
    ["First-stage joint F / R²", f"{iv['first_stage_F']:.1f} / {f3(iv['first_stage_R2'])}"],
    ["Hansen J (df = 2) / p", f"{iv['hansen_J']:.1f} / {p(iv['hansen_p'])}"],
    ["2SLS alignment coefficient, BP innovation", f"{c(iv['second_stage']['bp_innov']['iv_coef'])} (SE {f3(iv['second_stage']['bp_innov']['iv_se'])}, p = {p(iv['second_stage']['bp_innov']['iv_p'])})"],
    ["2SLS alignment coefficient, product innovation", f"{c(iv['second_stage']['prod_innov']['iv_coef'])} (SE {f3(iv['second_stage']['prod_innov']['iv_se'])}, p = {p(iv['second_stage']['prod_innov']['iv_p'])})"]]))
parts.append("Reading: the instruments are weak (F < 10) and the over-identification test is rejected; the IV estimates are reported only as a diagnostic.\n\n")
parts.append(src(("r1", "R2_3_identification.iv_2sls")) + "\n")
os_ = ident["oster_sensitivity"]
parts.append(table(["Oster (2019) sensitivity, BP innovation", "Value"], [
    ["Restricted-model β (no controls) / R²", f"{c(os_['beta_restricted'])} / {f3(os_['r2_restricted'])}"],
    ["Full-model β (12 controls + IMR) / R²", f"{c(os_['beta_full'])} / {f3(os_['r2_full'])}"],
    ["R_max = 1.3 × R²_full", f3(os_["r_max"])], ["δ*", f2(os_["delta_star"])]]))
parts.append(f"Reading: selection on unobservables would have to be {os_['delta_star']:.2f} times as strong as selection on the included controls to drive the BP estimate to zero.\n\n")
parts.append(src(("r1", "R2_3_identification.oster_sensitivity")) + "\n")

parts.append("## 13. Descriptive correlation quoted in Section 3.3 (corrected at proof stage)\n\n")
fsm = corr["samples"]["full_sample"]
parts.append(table(["Pearson correlation with tax-incentive uptake (Q20_1 > 0), full sample", "r", "p"], [
    ["R&D-active status (Q11_4, in-house R&D)", f2(fsm["r_tax_uptake_Q11_4"]), p(fsm["p_tax_uptake_Q11_4"])],
    ["New-product launch (Q5_1)", f2(fsm["r_tax_uptake_Q5_1"]), p(fsm["p_tax_uptake_Q5_1"])],
    ["Abandoned/suspended innovation activity (Q11_3)", f2(fsm["r_tax_uptake_Q11_3"]), p(fsm["p_tax_uptake_Q11_3"])],
    ["N", f"{fsm['N']:,}", ""]]))
parts.append(src(("corr", "samples.full_sample")) + "\n")

parts.append("## 14. Hypothesis verdicts [Table 14]\n\n")
parts.append(table(["Hypothesis", "Evidence (from the tables above)", "Verdict"], [
    ["H1 — aligned firms have higher innovation outcomes", f"BP: {c(bp_pref['coefficient'])} (p = {p(bp_pref['p_hc3'])}); product: {c(pr_pref['coefficient'])} (p = {p(pr_pref['p_hc3'])})", "Partially supported (BP innovation only)"],
    ["H2 — under higher uncertainty exposure the alignment effect shifts toward BP innovation", f"BP interaction {c(unc['outcomes']['bp_innov']['interaction'])} (p = {p(unc['outcomes']['bp_innov']['p_hc3'])}); product interaction {c(unc['outcomes']['prod_innov']['interaction'])} (p = {p(unc['outcomes']['prod_innov']['p_hc3'])})", "Partially supported (BP side only; firm-level, not macro, uncertainty)"],
    ["H3 — firm size moderates (large firms → product, SMEs → BP)", f"BP size interaction {c(uni['bp_innov']['int_size'])} (p = {p(uni['bp_innov']['int_size_p'])}); product {c(uni['prod_innov']['int_size'])} (p = {p(uni['prod_innov']['int_size_p'])})", "Not supported"]]))
parts.append("The R&D-activity moderation and the ambidextrous-firm results are exploratory and hypothesis-generating; none of the identification exercises resolves reverse causality, so the evidence is read as associational.\n\n")

s4 = sens
parts.append("## 15. Internal check: dropping the four relabelled controls (not in the article)\n\n")
parts.append(table(["Variant", "Preferred BP coefficient", "HC3 SE", "p", "Bootstrap 95% CI", "Oster δ*"], [
    [k, c(v["lpm"]["bp_innov"]["coef"]), f3(v["lpm"]["bp_innov"]["se_hc3"]), p(v["lpm"]["bp_innov"]["p_hc3"]),
     f"[{c(v['bootstrap']['ci95'][0])}, {c(v['bootstrap']['ci95'][1])}]" if "ci95" in v.get("bootstrap", {}) else "", f2(v["oster"]["delta_star"]) if "delta_star" in v.get("oster", {}) else ""]
    for k, v in s4.items()]))
parts.append(src(("sens", "{published,drop4_2nd,drop4_both}.lpm.bp_innov, bootstrap, oster")) + "See `docs/LABEL_CORRECTIONS.md`.\n")

(DOCS / "RESULTS.md").write_text("".join(parts))
print("wrote docs/RESULTS.md")

# ----------------------------------------------------------------------------------------------- README glance block
glance = f"""<!-- GLANCE:BEGIN (generated by code/make_results_md.py from results/*.json — do not edit by hand) -->
## Study at a glance

**Question.** Does the *type* of public innovation support a firm receives matter beyond the fact of receiving it? The
article defines *policy–strategy alignment* as the match between the orientation of the support instruments a firm
received (exploration-oriented: R&D grants and subsidies, technology support, financial guarantees; exploitation-oriented:
tax incentives, workforce training, certification support, public procurement) and the firm's own strategic orientation
(exploration, exploitation, or ambidextrous — above the sample median on both — measured from the KIS strategy items), and
asks whether aligned firms are more likely to report product or business-process (BP) innovation.

**Data and design.** 2024 Korean Innovation Survey, manufacturing, {flow['full_sample']:,} firms (reference period 2021–2023).
A Heckman two-stage model: a probit for receipt of any support on all {flow['full_sample']:,} firms (industry support rate as the
exclusion restriction), then linear probability models with HC3 standard errors on the {flow['supported_non_passive_analysis']:,} supported,
strategically active firms ({flow['aligned']:,} aligned, {flow['misaligned']:,} misaligned; {flow['passive_supported']} passive recipients excluded).
Hypotheses: H1 aligned firms show higher innovation outcomes; H2 under higher uncertainty exposure the alignment effect is
stronger for BP than for product innovation; H3 firm size moderates the effect (large firms → product, SMEs → BP).

**Headline results** (full tables and figures: [`docs/RESULTS.md`](docs/RESULTS.md)).

| Result | Estimate |
|---|---|
| Alignment → BP innovation, preferred specification (12 controls) | {c(bp_pref['coefficient'])} ({pp(bp_pref['coefficient'])}), HC3 SE {f3(bp_pref['se_hc3'])}, p = {p(bp_pref['p_hc3'])}, N = {bp_pref['n']:,} |
| Alignment → BP innovation, baseline specification (4 controls) | {c(bp_base['coefficient'])} ({pp(bp_base['coefficient'])}), p = {p(bp_base['p_hc3'])} |
| Alignment → product innovation, preferred | {c(pr_pref['coefficient'])}, p = {p(pr_pref['p_hc3'])} (not significant) |
| Bootstrap 95% CI of the preferred BP estimate ({bs['replications_successful']:,} replications) | [{c(bs['percentile_ci_95'][0])}, {c(bs['percentile_ci_95'][1])}] |
| Alignment × firm-level uncertainty → BP innovation | {c(unc['outcomes']['bp_innov']['interaction'])}, p = {p(unc['outcomes']['bp_innov']['p_hc3'])} |
| Alignment × firm size (unified model) → BP innovation | {c(uni['bp_innov']['int_size'])}, p = {p(uni['bp_innov']['int_size_p'])} (H3 not supported) |
| PSM ATT on BP innovation (comparison-firm reuse accounted for) | {c(att['bp_innov']['att'])}, p = {p(att['bp_innov']['p'])} (inconclusive) |
| IV first-stage F / Hansen J p | {iv['first_stage_F']:.1f} / {p(iv['hansen_p'])} (weak, over-identification rejected) |
| Oster δ* | {os_['delta_star']:.2f} |
| Tax incentives coded as dual-purpose instead of exploitation-only → BP | {c(tax['bp_innov']['coef'])}, p = {p(tax['bp_innov']['p'])} (association disappears) |

**Verdicts.** H1 partially supported (BP innovation only); H2 partially supported (BP side; firm-level, not macro,
uncertainty); H3 not supported. The R&D-activity and ambidextrous-firm patterns are exploratory. The matching and IV
results are inconclusive and the design is cross-sectional, so the article reads the evidence as an association, not a
causal effect, and the association is sensitive to how tax incentives are classified.

| | |
|---|---|
| ![Fig. 1](figures/png/{FIGS[0][0]}.png) | ![Fig. 2](figures/png/{FIGS[1][0]}.png) |
| ![Fig. 3](figures/png/{FIGS[2][0]}.png) | ![Fig. 4](figures/png/{FIGS[3][0]}.png) |

<!-- GLANCE:END -->"""
readme = (ROOT / "README.md").read_text()
if "<!-- GLANCE:BEGIN" in readme:
    readme = re.sub(r"<!-- GLANCE:BEGIN.*?<!-- GLANCE:END -->", lambda m: glance, readme, flags=re.S)
else:
    anchor = "## Data (licensed; not redistributed)"
    assert anchor in readme
    readme = readme.replace(anchor, glance + "\n\n" + anchor, 1)
(ROOT / "README.md").write_text(readme)
print("README glance block updated")
