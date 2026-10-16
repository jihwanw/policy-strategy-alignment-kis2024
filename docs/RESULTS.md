# Results of the article, regenerated from the archived results files

Every number below is read from a file in `results/` by `code/make_results_md.py`; the source file and key are given
under each table. Table numbers in brackets refer to the published article (Technology in Society, article 103561,
https://doi.org/10.1016/j.techsoc.2026.103561). Coefficients are linear-probability-model estimates (probability points;
×100 = percentage points), standard errors are HC3 unless stated, and *** / ** / * mark p < 0.01 / 0.05 / 0.10.
Variable labels follow the proof-stage corrections documented in `docs/LABEL_CORRECTIONS.md`.

## 1. Sample flow and strategy types [Tables 3–4]

| Stage | N |
|---|---|
| Full KIS 2024 manufacturing sample | 4,595 |
| Unsupported firms (excluded from the alignment analysis; kept in the first stage) | 2,919 |
| Supported firms | 1,676 |
| — passive supported firms (no identifiable strategic orientation; excluded) | 311 |
| — supported, strategically active firms (analysis sample) | 1,365 |
| — — aligned | 1,021 |
| — — misaligned | 344 |

*Source: `results/revision02_required_analyses.json` → `strategy_robustness.baseline.sample_flow`*
| Strategy type (full sample) | N | % |
|---|---|---|
| Exploration | 605 | 13.2 |
| Exploitation | 862 | 18.8 |
| Ambidextrous | 1,760 | 38.3 |
| Passive | 1,368 | 29.8 |

*Source: `results/revision02_required_analyses.json` → `strategy_robustness.baseline.strategy_distribution`*
| Support portfolio received (full sample) | N |
|---|---|
| none | 2,919 |
| both | 1,037 |
| exploitation | 499 |
| exploration | 140 |

*Source: `results/kis_analysis_results.json` → `support_dist`*

## 2. Strategy items: principal components, reliability and CFA [Table 2, Appendix D]

| Item | Label | PC1 (exploration) | PC2 (exploitation) | Communality |
|---|---|---|---|---|
| Q1K1_2 | new products | +0.803 | +0.131 | 0.66 |
| Q1K1_5 | diversification | +0.788 | +0.115 | 0.63 |
| Q1K1_8 | new customers | +0.639 | +0.202 | 0.45 |
| Q1K1_1 | existing prod. | +0.005 | +0.732 | 0.54 |
| Q1K1_3 | price comp. | +0.780 | +0.021 | 0.61 |
| Q1K1_4 | quality | +0.116 | +0.786 | 0.63 |
| Q1K1_7 | existing cust. | +0.221 | +0.711 | 0.55 |
| Eigenvalue |  | 2.71 | 1.37 |  |

KMO = 0.668; Bartlett χ²(21) = 8027.2 (p < 0.001); Cronbach's α: exploration 0.71, exploitation 0.55, uncertainty index 0.797. Two-correlated-factor CFA (semopy, ML): χ²(13) = 2716.5, CFI = 0.66, TLI = 0.46, RMSEA = 0.21, AGFI = 0.45.

*Source: `results/pca_validation/pca_validation.json` → `loadings_varimax, eigenvalues, kmo, bartlett_*, cronbach_*, cfa_*`*
The archived rotation was not fully converged; a re-run (`pca_validation_rerun_20261016.json`) moves two loadings by < 0.001 (see README).

## 3. Main estimates: alignment and innovation outcomes [Tables 6–7]

| Specification | Product innovation | BP innovation |
|---|---|---|
| Baseline (R&D-active, age, SME, 3 industry indicators) | +0.036 (0.025), p = 0.148 | +0.084*** (0.029), p = 0.004 |
| Preferred (12 controls) | +0.009 (0.023), p = 0.711 | +0.062** (0.027), p = 0.022 |
| R² baseline → preferred | 0.371 → 0.467 | 0.250 → 0.393 |
| AIC (second-stage LPM) baseline → preferred | 1085.4 → 871.1 | 1515.9 → 1239.4 |
| N | 1,365 | 1,365 |

Reading: in the preferred specification, aligned firms are 6.2 pp more likely to report a business-process innovation than misaligned firms (p = 0.022); the product-innovation estimate is small and not significant. Moving from the baseline to the preferred controls lowers the BP estimate by 2.2 pp.

*Source: `results/revision02_required_analyses.json` → `model_comparison`*

## 4. Inference checks on the preferred BP estimate [Section 5.1]

| Check | Estimate | SE | 95% CI / p |
|---|---|---|---|
| HC3 (point estimate) | +0.062 | 0.027 | p = 0.022 |
| Nonparametric bootstrap of the full two-stage procedure (1,000 replications) | +0.062 (mean) | 0.027 | [+0.012, +0.116]; p ≈ 0.023 |
| Leave-one-out industry support rate in the selection equation | +0.062 | 0.027 | p = 0.022 (N = 1,365) |

*Source: `results/revision02_inference_upgrades.json` → `point_estimate, bootstrap, loo_support_rate`*

## 5. Alternative selection equations [Table 8, Table E.1]

| First-stage specification | First-stage pseudo-R² | Alignment → BP innovation | Alignment → product innovation |
|---|---|---|---|
| A: any support (main) | 0.225 | +0.062** (0.027), p = 0.022 | +0.009 (0.023), p = 0.711 |
| B-explore: exploration support | 0.223 | +0.053 (0.038), p = 0.156 | +0.054* (0.031), p = 0.084 |
| B-exploit: exploitation support | 0.230 | +0.091*** (0.029), p = 0.002 | +0.020 (0.025), p = 0.419 |

*Source: `results/revision_analyses/revision_analyses_results.json` → `R1_5_alt_selection`; `results/first_stage_validation/first_stage_coefs.json` → `pseudo_r2`*

First-stage probit coefficients (Table E.1):

| First-stage covariate | Spec A (any support) | Spec B-explore | Spec B-exploit |
|---|---|---|---|
| Exploration score (`explore_score`) | +0.310*** | +0.331*** | +0.301*** |
| Exploitation score (`exploit_score`) | +0.053** | +0.119*** | +0.096*** |
| SME (<100 employees) (`sme`) | +0.042 | -0.131 | +0.127 |
| Firm age (years since founding) (`firm_age`) | +0.003* | +0.003* | +0.002 |
| Log(employee size class + 1) (`log_employees`) | +0.772*** | +0.300** | +0.843*** |
| Industry support rate (exclusion restriction) (`ind_support_rate`) | +2.195*** | +1.423*** | +2.294*** |
| Metropolitan region (Seoul, Busan, or Gyeonggi) (`metro`) | -0.040 | -0.077* | -0.056 |
| Ongoing-innovation-activity indicator (`rnd_personnel`) | +0.705*** | +0.604*** | +0.648*** |
| Large-enterprise indicator (`legal_corp`) | -0.070 | -0.010 | -0.012 |
| Pseudo-R² | 0.225 | 0.223 | 0.230 |
| N | 4,595 | 4,595 | 4,595 |

*Source: `results/first_stage_validation/first_stage_coefs.json` → `spec_*_first_stage, pseudo_r2`*

## 6. Sensitivity to the price-competitiveness item [Table 9 / B.2]

| Strategy coding | BP coef. | HC3 SE | p | N | Aligned/misaligned |
|---|---|---|---|---|---|
| Baseline theoretical assignment | +0.062** | 0.027 | 0.022 | 1,365 | 1,021/344 |
| Q1K1_3 excluded | +0.061** | 0.027 | 0.024 | 1,379 | 1,037/342 |
| Q1K1_3 assigned to exploration | +0.056** | 0.027 | 0.036 | 1,367 | 1,026/341 |

*Source: `results/revision02_required_analyses.json` → `strategy_robustness.{baseline,price_excluded,price_reassigned}.preferred_models.bp_innov`*

## 7. Tax-incentive reclassification [Table B.1, Section 5.4]

| Coding of tax incentives (Q20_1) | BP innovation | Product innovation |
|---|---|---|
| Exploitation-oriented only (published; baseline controls) | +0.084*** (0.029), p = 0.004 | +0.036 (0.025), p = 0.148 |
| Dual-purpose (matches both orientations) | -0.012 (0.034), p = 0.724 | +0.007 (0.032), p = 0.834 |

Reading: the preferred association depends on classifying tax incentives as exploitation-oriented; under the dual-purpose coding it vanishes.

*Source: `results/revision_analyses/revision_analyses_results.json` → `R1_1_tax_dual`; `results/revision02_required_analyses.json` → `model_comparison.*.published_baseline`*

## 8. Alternative operationalisations of alignment [Table 10] and portfolio analyses [Section 5.11]

| Alignment measure (baseline four-control specification) | BP coef. | p | N |
|---|---|---|---|
| Binary {0,1} (baseline) | +0.084*** | 0.004 | 1,365 |
| Continuous cosine similarity | +0.022* | 0.066 | 1,365 |
| Strict (firms receiving both support types) | -0.129** | 0.034 | 326 |
| Portfolio alignment (share of received instruments matching strategy), main effect | +0.172 | see article Table 10 (p < 0.01); SE/p not stored in the archived file | 1,365 |

*Source: `results/robustness_results.json` → `baseline_bp_innov, continuous_bp_innov, strict_bp_innov`; `results/revision_analyses/revision_analyses_results.json` → `R2_7_portfolio_diversity.bp_innov.portfolio_main`*

| Portfolio alignment × instrument diversity | Coefficient | p | N |
|---|---|---|---|
| BP innovation | -0.015 | 0.506 | 1,365 |
| Product innovation | -0.002 | 0.927 | 1,365 |

*Source: `results/revision_analyses/revision_analyses_results.json` → `R2_7_portfolio_diversity`*

## 9. Uncertainty exposure as a moderator (H2) [Section 5.7, Fig. 1]

| Alignment × firm-level uncertainty (preferred specification) | Coefficient | HC3 SE | p | N |
|---|---|---|---|---|
| BP innovation | +0.087*** | 0.029 | 0.003 | 1,365 |
| Product innovation | -0.004 | 0.025 | 0.880 | 1,365 |

The 'macro-calibrated exposure' variable equals 0.377 × firm uncertainty / mean (correlation with firm-level uncertainty = 1.000); it carries no independent macro variation, so inference on H2 rests on the firm-level interaction above.

*Source: `results/revision02_required_analyses.json` → `uncertainty`*

![Fig. 1. Marginal effect of alignment on business-process innovation at low, mean and high firm-level uncertainty exposure (preferred specification; 95% CIs from the HC3 covariance).](../figures/png/Fig1_figure3_interactions.png)

*Fig. 1. Marginal effect of alignment on business-process innovation at low, mean and high firm-level uncertainty exposure (preferred specification; 95% CIs from the HC3 covariance).*

## 10. Unified interaction model: size, uncertainty and R&D activity (H3 and exploratory) [Table 11, Fig. 2]

| Term | Product innovation | p | BP innovation | p |
|---|---|---|---|---|
| Alignment (main effect; extrapolated baseline at zero moderators) | -0.176 |  | -0.229 |  |
| Alignment × log(employee size class + 1) | +0.060 | 0.307 | -0.057 | 0.400 |
| Alignment × micro-uncertainty | -0.006 | 0.799 | +0.088*** | 0.002 |
| Alignment × R&D-active | +0.156** | 0.012 | +0.162** | 0.011 |
| N | 1,365 |  | 1,365 |  |

*Source: `results/revision_analyses/revision_analyses_results.json` → `R2_6_unified_interaction`*

Conditional alignment effects on BP innovation (other moderators at their sample means; delta-method 95% CIs):

| Evaluation point | Effect | 95% CI | p |
|---|---|---|---|
| all moderators at means | +0.070 | [+0.018, +0.122] | 0.008 |
| uncertainty −1 SD | -0.009 | [-0.079, +0.061] | 0.799 |
| uncertainty +1 SD | +0.149 | [+0.074, +0.224] | < 0.001 |
| not R&D-active | -0.062 | [-0.171, +0.048] | 0.268 |
| R&D-active | +0.100 | [+0.041, +0.159] | 0.001 |
| firm size at the 25th percentile | +0.099 | [+0.012, +0.185] | 0.025 |
| firm size at the 75th percentile | +0.059 | [+0.002, +0.116] | 0.041 |

*Source: `results/revision02_inference_upgrades.json` → `unified_interaction.conditional_effects_at_other_moderator_means`*

![Fig. 2. Conditional alignment effects on business-process innovation by moderator level from the unified interaction model (other moderators at sample means; delta-method 95% CIs).](../figures/png/Fig2_figure4_marginal_effects.png)

*Fig. 2. Conditional alignment effects on business-process innovation by moderator level from the unified interaction model (other moderators at sample means; delta-method 95% CIs).*

## 11. Exploratory: ambidextrous firms [Tables 12–13, Fig. 3]

| Quadratic specification on ambidextrous firms | Product innovation | p | BP innovation | p |
|---|---|---|---|---|
| Continuous alignment (linear) | -0.242 | 0.187 | -0.115 | 0.588 |
| Continuous alignment² (quadratic) | +0.235* | 0.098 | +0.285* | 0.087 |
| Turning point (standardized alignment) | 0.51 |  | 0.20 |  |
| N | 1,039 |  | 1,039 |  |

*Source: `results/revision_analyses/revision_analyses_results.json` → `R1_7_quadratic_ambidextrous`*

| Portfolio alignment × ambidextrous (full analysis sample) | Product innovation | p | BP innovation | p |
|---|---|---|---|---|
| Portfolio alignment (main effect) | +0.097 |  | -0.018 |  |
| Ambidextrous (main effect) | -0.045 |  | -0.227 |  |
| Portfolio alignment × ambidextrous | -0.090 | 0.182 | +0.154* | 0.054 |
| N | 1,365 |  | 1,365 |  |

*Source: `results/revision_analyses/revision_analyses_results.json` → `R2_8_ambidextrous_portfolio`*

![Fig. 3. Fitted quadratic component for ambidextrous firms across the standardized continuous-alignment range (exploratory).](../figures/png/Fig3_figure5_ambidextrous_ushape.png)

*Fig. 3. Fitted quadratic component for ambidextrous firms across the standardized continuous-alignment range (exploratory).*

## 12. Identification exercises: PSM, IV and Oster sensitivity [Section 5.10, Tables B.3–B.5, Fig. 4]

| Propensity-score matching diagnostic | Value |
|---|---|
| Treated (aligned) / comparison (misaligned) firms available | 1,021 / 344 |
| Matching | 1:1 nearest neighbour, with replacement, caliper 0.05, logit propensity score on 17 covariates |
| Matched pairs / unique comparison firms | 1,021 / 253 |
| Maximum / median reuse of a comparison firm | 28 / 3 |
| Effective comparison sample size / effective total | 123.5 / 1144.5 |
| Mean \|SMD\| before → after matching | 0.173 → 0.069 |
| ATT on BP innovation (SE clustered by reused comparison firm) | +0.027 (SE 0.043, p = 0.519) |
| ATT on product innovation | +0.044 (SE 0.044, p = 0.321) |
| Without replacement: pairs; ATT on BP / product | 306; +0.049 (p = 0.216) / -0.007 (p = 0.864) |

*Source: `results/revision02_required_analyses.json` → `psm`*

![Fig. 4. Covariate balance before and after propensity-score matching on 17 covariates (axis labels as corrected at proof stage).](../figures/png/Fig4_psm_balance_relabelled.png)

*Fig. 4. Covariate balance before and after propensity-score matching on 17 covariates (axis labels as corrected at proof stage).*

| Instrumental variables (2SLS; three leave-one-out alignment-rate instruments) | Value |
|---|---|
| First-stage coefficients: regional / industry-by-cohort / cohort-decade alignment rate | +0.213 / +0.255 / -0.806 |
| First-stage joint F / R² | 5.7 / 0.090 |
| Hansen J (df = 2) / p | 534.7 / < 0.001 |
| 2SLS alignment coefficient, BP innovation | +0.152 (SE 0.209, p = 0.467) |
| 2SLS alignment coefficient, product innovation | -0.091 (SE 0.187, p = 0.625) |

Reading: the instruments are weak (F < 10) and the over-identification test is rejected; the IV estimates are reported only as a diagnostic.

*Source: `results/revision_analyses/revision_analyses_results.json` → `R2_3_identification.iv_2sls`*

| Oster (2019) sensitivity, BP innovation | Value |
|---|---|
| Restricted-model β (no controls) / R² | +0.069 / 0.004 |
| Full-model β (12 controls + IMR) / R² | +0.062 / 0.393 |
| R_max = 1.3 × R²_full | 0.511 |
| δ* | 2.82 |

Reading: selection on unobservables would have to be 2.82 times as strong as selection on the included controls to drive the BP estimate to zero.

*Source: `results/revision_analyses/revision_analyses_results.json` → `R2_3_identification.oster_sensitivity`*

## 13. Descriptive correlation quoted in Section 3.3 (corrected at proof stage)

| Pearson correlation with tax-incentive uptake (Q20_1 > 0), full sample | r | p |
|---|---|---|
| R&D-active status (Q11_4, in-house R&D) | 0.40 | < 0.001 |
| New-product launch (Q5_1) | 0.27 | < 0.001 |
| Abandoned/suspended innovation activity (Q11_3) | 0.09 | < 0.001 |
| N | 4,595 |  |

*Source: `results/tax_uptake_correlations_sec33_20261016.json` → `samples.full_sample`*

## 14. Hypothesis verdicts [Table 14]

| Hypothesis | Evidence (from the tables above) | Verdict |
|---|---|---|
| H1 — aligned firms have higher innovation outcomes | BP: +0.062 (p = 0.022); product: +0.009 (p = 0.711) | Partially supported (BP innovation only) |
| H2 — under higher uncertainty exposure the alignment effect shifts toward BP innovation | BP interaction +0.087 (p = 0.003); product interaction -0.004 (p = 0.880) | Partially supported (BP side only; firm-level, not macro, uncertainty) |
| H3 — firm size moderates (large firms → product, SMEs → BP) | BP size interaction -0.057 (p = 0.400); product +0.060 (p = 0.307) | Not supported |

The R&D-activity moderation and the ambidextrous-firm results are exploratory and hypothesis-generating; none of the identification exercises resolves reverse causality, so the evidence is read as associational.

## 15. Internal check: dropping the four relabelled controls (not in the article)

| Variant | Preferred BP coefficient | HC3 SE | p | Bootstrap 95% CI | Oster δ* |
|---|---|---|---|---|---|
| published | +0.062 | 0.027 | 0.022 | [+0.012, +0.116] | 2.82 |
| drop4_2nd | +0.062 | 0.028 | 0.028 | [+0.005, +0.118] | 2.87 |
| drop4_both | +0.051 | 0.030 | 0.083 | [-0.006, +0.112] | 0.87 |

*Source: `results/sensitivity_drop4_controls.json` → `{published,drop4_2nd,drop4_both}.lpm.bp_innov, bootstrap, oster`*
See `docs/LABEL_CORRECTIONS.md`.
