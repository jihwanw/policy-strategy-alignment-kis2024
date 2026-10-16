# Reproduction log

## 2026-10-16 — repository assembled and verified against the archived results
Environment: macOS; Python 3.13.7, pandas 2.2.3, numpy 2.4.1, scipy 1.17.0, statsmodels 0.14.6, scikit-learn 1.8.0,
matplotlib 3.10.8, semopy 2.3.11. Data: `KIS_2024_배포용(제조업).xlsx` (STEPI public-use file, 4,595 firms) via `KIS_2024_PATH`.

| Script | Archived file | Result |
|---|---|---|
| revision02_required_analyses.py | results/revision02_required_analyses.json, REQUIRED_ANALYSIS_RESULTS.md | byte-identical |
| revision02_inference_upgrades.py | results/revision02_inference_upgrades.json | byte-identical (1000-replication bootstrap, seed 42) |
| revision_analyses.py (no ECOS key; archived CPI/FX statistics used) | results/revision_analyses/revision_analyses_results.json | 134/134 numeric leaves identical (tol 1e-9); `data_source` text corrected from "901Y009" to "901Y010 … 731Y004" |
| pca_validation.py | results/pca_validation/pca_validation.json | all statistics identical except varimax loadings (max abs diff 9.5e-4; archived rotation not fully converged); fresh output stored as pca_validation_rerun_20261016.json |
| first_stage_validation.py | results/first_stage_validation/first_stage_coefs.json | 85/85 leaves identical (tol 1e-9; float noise ~1e-15) |
| sensitivity_drop4_controls.py | results/sensitivity_drop4_controls.json | 216/216 leaves identical |
| generate_revision02_figure3.py, generate_revision02_figures4_6.py | figures/published/*.pdf | all four figures pixel-identical at 100 dpi |
| make_fig4_relabelled.py | figures/Fig4_psm_balance_relabelled.pdf | pixel-identical to the file sent with the proof corrections |
| efa_validation.py | — | not run (requires `factor_analyzer`, not installed); no article statistic depends on it |

Code changes relative to the scripts that produced the article (all listed in the first commit message and in README):
absolute paths → repository-relative; ECOS key → environment variable with archived fallback; mislabelled display labels
and comments → wording from the codebook/questionnaire; pca_validation.py: varimax rotation and CFA χ²/df/AGFI outputs
restored, SRMR print made robust, placeholder fallback removed. No estimation logic was changed.

## 2026-10-16 — results document and README summary generated from the results files
`code/make_results_md.py` writes `docs/RESULTS.md` (15 sections: every table of the article that the archived JSON files
support, each with its source file and key), converts the four figures to `figures/png/` (pdftoppm, 150 dpi) and fills the
"Study at a glance" block of the README between `GLANCE:BEGIN/END` markers. No number in these documents is typed by hand;
the study description is written in the author's own words (the article text is not reproduced). Tables whose values are
not in any results file (the Table 5 correlation matrix, the Table A.1 descriptive statistics, the support-sub-sample
columns of Table 3 and the SE/p of the portfolio-alignment row of Table 10) are not generated.
