"""Regenerate Revision-02 Figures 4–6 without reviewer-response labels.

Figure 4 refits the unified interaction model in the audited pipeline and
plots conditional alignment effects with delta-method 95% CIs, holding the
other moderators at their sample means.
Figure 5 plots the fitted quadratic component relative to alignment = 0; it
does not add an arbitrary intercept or label the vertical axis as probability.
Figure 6 uses the actual covariate-level SMDs from the corrected PSM analysis.
"""
from pathlib import Path
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision02_required_analyses as r

ROOT = Path(__file__).resolve().parents[1]   # repository root
LEGACY_RESULTS = ROOT / "results/revision_analyses/revision_analyses_results.json"
R02_RESULTS = ROOT / "results/revision02_required_analyses.json"
OUTPUT_DIRS = [ROOT / "figures"]   # figure4_marginal_effects = Fig. 2, figure5_ambidextrous_ushape = Fig. 3, figure6_psm_balance = Fig. 4 (published numbering)

with LEGACY_RESULTS.open() as f:
    legacy = json.load(f)
with R02_RESULTS.open() as f:
    revision02 = json.load(f)

for output_dir in OUTPUT_DIRS:
    output_dir.mkdir(parents=True, exist_ok=True)

unified = legacy["R2_6_unified_interaction"]["bp_innov"]
int_size = unified["int_size"]
int_uncertainty = unified["int_uncertainty"]
int_rd = unified["int_rd"]

# Refit the unified interaction model in the audited pipeline to recover the
# full HC3 covariance matrix for delta-method confidence intervals.
_common = r.load_common_data()
_variant = r.run_variant(_common, "baseline")
_ai = _variant["analysis_data"].copy()
_ai["align_x_size"] = _ai["alignment"] * _ai["log_employees"]
_ai["align_x_unc"] = _ai["alignment"] * _ai["uncertainty"]
_ai["align_x_rd"] = _ai["alignment"] * _ai["rd_active"]
_other = [c for c in r.EXPANDED_CONTROLS if c not in ("log_employees", "uncertainty", "rd_active")]
_regs = (["alignment", "log_employees", "uncertainty", "rd_active",
          "align_x_size", "align_x_unc", "align_x_rd"] + _other + ["imr"])
_dat = _ai[_regs + ["bp_innov"]].dropna()
_model = sm.OLS(_dat["bp_innov"], sm.add_constant(_dat[_regs])).fit(cov_type="HC3")
_params, _cov = _model.params, _model.cov_params()
MEAN_SIZE = float(_dat["log_employees"].mean())
MEAN_UNC = float(_dat["uncertainty"].mean())
SD_UNC = float(_dat["uncertainty"].std())
MEAN_RD = float(_dat["rd_active"].mean())

# Verify refit matches the published unified coefficients.
assert abs(float(_params["align_x_unc"]) - int_uncertainty) < 1e-9
assert abs(float(_params["align_x_rd"]) - int_rd) < 1e-9


def conditional_effect(size, unc, rd):
    g = pd.Series(0.0, index=_params.index)
    g["alignment"] = 1.0
    g["align_x_size"] = size
    g["align_x_unc"] = unc
    g["align_x_rd"] = rd
    effect = float(g @ _params)
    se = float(np.sqrt(g @ _cov @ g))
    return effect, se


fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
log_employees = np.linspace(0.7, 1.8, 100)
size_eff, size_se = zip(*[conditional_effect(s, MEAN_UNC, MEAN_RD) for s in log_employees])
size_eff, size_se = np.array(size_eff), np.array(size_se)
axes[0].plot(log_employees, size_eff, color="#1F4E79", linewidth=2.5)
axes[0].fill_between(log_employees, size_eff - 1.96 * size_se, size_eff + 1.96 * size_se,
                     color="#1F4E79", alpha=0.15)
axes[0].axhline(0, color="gray", linewidth=0.7, linestyle="--")
axes[0].set_xlabel("log(employees + 1)")
axes[0].set_ylabel("Conditional effect of alignment\non BP innovation")
axes[0].set_title(
    f"(a) Size moderation\n$\\beta_{{int}}={int_size:+.3f}$ "
    f"($p={unified['int_size_p']:.3f}$, n.s.)"
)
axes[0].grid(alpha=0.3)

uncertainty = np.linspace(max(0.0, MEAN_UNC - 2 * SD_UNC), MEAN_UNC + 2 * SD_UNC, 100)
unc_eff, unc_se = zip(*[conditional_effect(MEAN_SIZE, u, MEAN_RD) for u in uncertainty])
unc_eff, unc_se = np.array(unc_eff), np.array(unc_se)
axes[1].plot(uncertainty, unc_eff, color="#2D6A4F", linewidth=2.5)
axes[1].fill_between(uncertainty, unc_eff - 1.96 * unc_se, unc_eff + 1.96 * unc_se,
                     color="#2D6A4F", alpha=0.15)
axes[1].axhline(0, color="gray", linewidth=0.7, linestyle="--")
axes[1].set_xlabel("Firm-level uncertainty exposure")
axes[1].set_ylabel("Conditional effect of alignment\non BP innovation")
axes[1].set_title(
    f"(b) Uncertainty moderation\n$\\beta_{{int}}={int_uncertainty:+.3f}$ "
    f"($p={unified['int_unc_p']:.3f}$)"
)
axes[1].grid(alpha=0.3)

rd_stats = [conditional_effect(MEAN_SIZE, MEAN_UNC, 0.0), conditional_effect(MEAN_SIZE, MEAN_UNC, 1.0)]
rd_effects = [s[0] for s in rd_stats]
rd_ci = [1.96 * s[1] for s in rd_stats]
axes[2].bar([0, 1], rd_effects, color=["#9E9E9E", "#D4A017"], alpha=0.85, edgecolor="black")
axes[2].errorbar([0, 1], rd_effects, yerr=rd_ci, fmt="none", ecolor="black",
                 capsize=5, linewidth=1.2)
for x, (value, ci) in enumerate(zip(rd_effects, rd_ci)):
    axes[2].text(x + 0.26, value, f"{value:+.3f}", ha="left", va="center",
                 fontweight="bold")
ylim_lo = min(v - c for v, c in zip(rd_effects, rd_ci)) - 0.04
ylim_hi = max(v + c for v, c in zip(rd_effects, rd_ci)) + 0.04
axes[2].set_ylim(ylim_lo, ylim_hi)
axes[2].set_xlim(-0.6, 1.75)
axes[2].axhline(0, color="gray", linewidth=0.7, linestyle="--")
axes[2].set_xticks([0, 1], ["Not R&D-active", "R&D-active"])
axes[2].set_ylabel("Conditional effect of alignment\non BP innovation")
axes[2].set_title(
    f"(c) R&D moderation\n$\\beta_{{int}}={int_rd:+.3f}$ "
    f"($p={unified['int_rd_p']:.3f}$)"
)
axes[2].grid(alpha=0.3, axis="y")

fig.suptitle(
    "Conditional Alignment Effects from the Unified Interaction Model\n"
    "(other moderators at sample means; delta-method 95% CIs)",
    fontsize=12,
    fontweight="bold",
)
fig.tight_layout()
for output_dir in OUTPUT_DIRS:
    fig.savefig(output_dir / "figure4_marginal_effects.pdf", bbox_inches="tight")
plt.close(fig)

quadratic = legacy["R1_7_quadratic_ambidextrous"]
alignment = np.linspace(-2, 2, 200)
fig, ax = plt.subplots(figsize=(8, 5))
for outcome, color, linestyle, label in [
    ("bp_innov", "#1F4E79", "-", "BP innovation"),
    ("prod_innov", "#B91C1C", "--", "Product innovation"),
]:
    model = quadratic[outcome]
    component = model["linear"] * alignment + model["quadratic"] * alignment**2
    ax.plot(
        alignment,
        component,
        color=color,
        linestyle=linestyle,
        linewidth=2.5,
        label=(
            f"{label} ($\\beta_1={model['linear']:+.3f}$, "
            f"$\\beta_2={model['quadratic']:+.3f}$)"
        ),
    )
    turning = model["turning"]
    turning_value = model["linear"] * turning + model["quadratic"] * turning**2
    ax.scatter([turning], [turning_value], color=color, s=45, zorder=3)
    annotation_offset = (-105, 14) if outcome == "bp_innov" else (14, 18)
    ax.annotate(
        f"turning point = {turning:.2f}",
        (turning, turning_value),
        xytext=annotation_offset,
        textcoords="offset points",
        color=color,
        fontsize=9,
    )
ax.axhline(0, color="gray", linewidth=0.7, linestyle="--")
ax.axvline(0, color="gray", linewidth=0.5, linestyle=":")
ax.set_xlabel("Continuous alignment (standardized)")
ax.set_ylabel("Fitted quadratic component\n(relative to alignment = 0)")
ax.set_title(
    "Exploratory Quadratic Alignment Pattern for Ambidextrous Firms",
    fontsize=12,
    fontweight="bold",
)
ax.grid(alpha=0.3)
ax.legend(loc="upper left")
fig.tight_layout()
for output_dir in OUTPUT_DIRS:
    fig.savefig(output_dir / "figure5_ambidextrous_ushape.pdf", bbox_inches="tight")
plt.close(fig)

psm = revision02["psm"]
covariates = psm["covariates"]
before = np.array([abs(psm["smd_before"][name]) for name in covariates])
after = np.array([abs(psm["smd_after"][name]) for name in covariates])
y = np.arange(len(covariates))

fig, ax = plt.subplots(figsize=(10, 6))
ax.scatter(before, y, color="#B91C1C", alpha=0.75, s=70, label="Before matching")
ax.scatter(after, y, color="#1F4E79", alpha=0.9, s=70, marker="s", label="After matching")
for row, before_value, after_value in zip(y, before, after):
    ax.plot([before_value, after_value], [row, row], color="gray", linewidth=0.6, alpha=0.6)
ax.axvline(0.10, color="black", linewidth=1, linestyle="--", label="0.10 threshold")
ax.set_yticks(y, covariates, fontsize=9)
ax.set_xlabel("|Standardized mean difference|")
ax.set_title(
    "Covariate Balance Before and After Propensity-Score Matching\n"
    f"(17 covariates; {psm['matched_pairs']:,} pairs; "
    f"{psm['unique_comparison_firms']} unique comparison firms)",
    fontsize=12,
    fontweight="bold",
)
ax.text(
    0.99,
    0.98,
    f"Mean |SMD|: {psm['mean_abs_smd_before']:.3f} → "
    f"{psm['mean_abs_smd_after']:.3f}",
    transform=ax.transAxes,
    ha="right",
    va="top",
    fontsize=10,
)
ax.legend(loc="lower right")
ax.grid(alpha=0.3, axis="x")
fig.tight_layout()
for output_dir in OUTPUT_DIRS:
    fig.savefig(output_dir / "figure6_psm_balance.pdf", bbox_inches="tight")
plt.close(fig)

print("Regenerated Revision-02 Figures 4–6 from saved model results and actual PSM SMDs.")
