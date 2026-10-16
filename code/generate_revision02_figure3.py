#!/usr/bin/env python3
"""Regenerate Revision-02 Figure 3 from the preferred firm-uncertainty model."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import statsmodels.api as sm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import revision02_required_analyses as r

common = r.load_common_data()
variant = r.run_variant(common, "baseline")
data = variant["analysis_data"].copy()
data["alignment_x_uncertainty"] = data["alignment"] * data["uncertainty"]
other_controls = [c for c in r.EXPANDED_CONTROLS if c != "uncertainty"]
columns = ["alignment", "uncertainty", "alignment_x_uncertainty"] + other_controls + ["imr", "bp_innov"]
valid = data[columns].dropna()
regressors = ["alignment", "uncertainty", "alignment_x_uncertainty"] + other_controls + ["imr"]
model = sm.OLS(valid["bp_innov"], sm.add_constant(valid[regressors])).fit(cov_type="HC3")

mean_u = valid["uncertainty"].mean()
sd_u = valid["uncertainty"].std()
levels = np.array([mean_u - sd_u, mean_u, mean_u + sd_u])
labels = ["Low\n(-1 SD)", "Mean", "High\n(+1 SD)"]

b_align = model.params["alignment"]
b_interaction = model.params["alignment_x_uncertainty"]
cov = model.cov_params().loc[["alignment", "alignment_x_uncertainty"], ["alignment", "alignment_x_uncertainty"]].to_numpy()
effects = b_align + b_interaction * levels
ses = np.array([np.sqrt(np.array([1.0, u]) @ cov @ np.array([1.0, u])) for u in levels])
ci = 1.96 * ses

fig, ax = plt.subplots(figsize=(7.4, 4.8))
x = np.arange(3)
ax.errorbar(x, effects, yerr=ci, fmt="o-", color="#1F4E79", ecolor="#1F4E79", lw=2.0, capsize=5, markersize=7)
ax.axhline(0, color="gray", lw=0.9, ls="--")
for xi, effect in zip(x, effects):
    ax.annotate(f"{effect:+.3f}", (xi, effect), xytext=(0, 11), textcoords="offset points", ha="center", fontsize=10, fontweight="bold")
ax.set_xticks(x, labels)
ax.set_ylabel("Marginal effect of alignment\non BP innovation")
ax.set_xlabel("Firm-level uncertainty exposure")
ax.set_title("Alignment effect across firm-level uncertainty\n" + rf"interaction $\beta={b_interaction:+.3f}$, $p={model.pvalues['alignment_x_uncertainty']:.3f}$")
ax.grid(axis="y", alpha=0.25)
ax.set_ylim(min(-0.12, np.min(effects-ci)-0.02), max(0.25, np.max(effects+ci)+0.03))
fig.tight_layout()

output = HERE.parent / "figures" / "figure3_interactions.pdf"   # published as Fig. 1
fig.savefig(output, bbox_inches="tight")
plt.close(fig)
print(output)
