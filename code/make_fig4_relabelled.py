"""Label-only regeneration of published Fig. 4 (covariate balance plot).

Identical to the figure code in Revision-02/code/generate_revision02_figures4_6.py
(block that writes figure6_psm_balance.pdf): same results JSON, same SMD values,
same figure size, colours, markers, title, legend, tight_layout and
bbox_inches='tight'.  The ONLY change is the y-axis tick text for six covariates
whose code identifiers did not describe the KIS items actually used (verified
against the KIS 2024 codebook sheet '코드북' in data/KIS_2024_배포용(제조업).xlsx and
the official questionnaire '혁신조사 2024(제조업) 설문지.pdf' [문11, 문21, 문22],
2026-10-16):

  rnd_personnel      -> innov_ongoing      # Q11_2: 2023년 말 기준 계속 진행 중이었던 혁신활동 [코드북 문11_2; 설문지 문11-②]
  continuous_rd      -> innov_abandoned    # Q11_3: 중도포기 또는 중단된 혁신활동 [코드북 문11_3; 설문지 문11-③]
  external_rd        -> collaborative_rd   # Q11_5: 공동협력 R&D [코드북 문11_5; 설문지 문11-⑤]
  legal_corp         -> large_enterprise   # 법정유형 == 1 (대기업) [코드북 리스트 정보: 1 대기업/2 중기업/3 소기업]
  workforce_breadth  -> regulation_impact  # mean Q21_1..Q21_11: 정부 규제별 혁신 영향 정도 [코드북 문21; 설문지 문21]
  training_intensity -> climate_exposure   # mean Q22_1..Q22_4: 기후변화 관련 요소 영향 [코드북 문22; 설문지 문22]

Geometry: the figure is laid out with the ORIGINAL labels exactly as the published
script did (tight_layout).  The tight crop is computed with the PDF renderer while invisible
copies of the original labels are present; the copies are then removed, the tick
text is swapped in place (no re-layout) and the figure is saved with that crop.  Everything except
the y-tick glyphs is pixel-identical to the accepted figure (verified by image
comparison, 2026-10-16).
"""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent   # repository root
R02_RESULTS = PROJECT / "results/revision02_required_analyses.json"
FIGDIR = PROJECT / "figures"

DISPLAY = {
    "rnd_personnel": "innov_ongoing",
    "continuous_rd": "innov_abandoned",
    "external_rd": "collaborative_rd",
    "legal_corp": "large_enterprise",
    "workforce_breadth": "regulation_impact",
    "training_intensity": "climate_exposure",
}

with R02_RESULTS.open() as f:
    psm = json.load(f)["psm"]

covariates = psm["covariates"]
before = np.array([abs(psm["smd_before"][name]) for name in covariates])
after = np.array([abs(psm["smd_after"][name]) for name in covariates])
y = np.arange(len(covariates))

# --- exact replica of the published figure code (original labels) ---------------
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
    0.99, 0.98,
    f"Mean |SMD|: {psm['mean_abs_smd_before']:.3f} → {psm['mean_abs_smd_after']:.3f}",
    transform=ax.transAxes, ha="right", va="top", fontsize=10,
)
ax.legend(loc="lower right")
ax.grid(alpha=0.3, axis="x")
fig.tight_layout()
# -------------------------------------------------------------------------------

# Pin the crop without leaving anything extra in the file.  Step 1: add invisible
# copies of the ORIGINAL tick labels (same strings, font, positions, transform) and
# compute the tight bounding box with the PDF backend's own renderer, exactly as
# savefig(bbox_inches='tight') does for the published file.  Step 2: remove the
# copies, swap the visible tick text, and save with that bounding box.  The saved
# PDF therefore has the identical crop and axes geometry and contains no ghost text.
import functools, io
import matplotlib.text as mtext
from matplotlib import cbook
from matplotlib.backend_bases import _get_renderer
from matplotlib.backends.backend_pdf import FigureCanvasPdf

fig.canvas.draw()
ghosts = []
for t in ax.get_yticklabels():
    g = mtext.Text(*t.get_position(), text=t.get_text(), ha=t.get_ha(), va=t.get_va(),
                   fontsize=t.get_fontsize(), fontproperties=t.get_fontproperties(),
                   rotation=t.get_rotation(), transform=t.get_transform(), alpha=0.0)
    g.set_clip_on(False)   # add_artist would clip to the axes and drop it from the tight bbox
    ax.add_artist(g)
    ghosts.append(g)
pdf_canvas = FigureCanvasPdf(fig)
with cbook._setattr_cm(fig, dpi=fig.dpi):
    pdf_renderer = _get_renderer(fig, functools.partial(pdf_canvas.print_pdf))
    crop_box = fig.get_tightbbox(pdf_renderer).padded(matplotlib.rcParams["savefig.pad_inches"])
for g in ghosts:
    g.remove()
ax.set_yticklabels([DISPLAY.get(name, name) for name in covariates], fontsize=9)

fig.savefig(FIGDIR / "Fig4_psm_balance_relabelled.pdf", bbox_inches=crop_box)
fig.savefig(FIGDIR / "Fig4_psm_balance_relabelled.png", dpi=600, bbox_inches=crop_box)
plt.close(fig)

record = {
    "source_json": str(R02_RESULTS.relative_to(PROJECT)),
    "json_key": "psm.smd_before / psm.smd_after",
    "tick_label_changes": DISPLAY,
    "values_plotted": {DISPLAY.get(c, c): {"before": round(float(b), 4), "after": round(float(a), 4)}
                       for c, b, a in zip(covariates, before, after)},
    "mean_abs_smd_before": psm["mean_abs_smd_before"],
    "mean_abs_smd_after": psm["mean_abs_smd_after"],
}
(FIGDIR / "Fig4_relabelled_record.json").write_text(json.dumps(record, indent=1, ensure_ascii=False))
print("wrote Fig4_psm_balance_relabelled.pdf/.png and Fig4_relabelled_record.json")
