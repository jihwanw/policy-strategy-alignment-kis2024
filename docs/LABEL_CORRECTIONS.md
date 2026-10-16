# Label corrections (TIS 103561) and their sensitivity check

## What was wrong
The code identifiers below were given descriptive names in May 2026, when reviewer-requested controls were added,
without opening the codebook or the questionnaire. The identifiers (and the computations) were correct; the words
describing them in the manuscript were not. Discovered 13–14 October 2026 while preparing this repository, corrected
in the proofs.

| Code name | KIS items actually used | Label in submitted/accepted manuscript | Corrected label (proof) |
|---|---|---|---|
| `rnd_personnel` | Q11_2 — 2023년 말 기준, 계속 진행 중이었던 혁신활동 | "R&D-personnel indicator" | "ongoing-innovation-activity indicator" |
| `continuous_rd` | Q11_3 — 중도포기 또는 중단된 혁신활동 | "continuous-R&D dummy" | "abandoned-innovation-activity indicator" |
| `external_rd` | Q11_5 — 공동협력 R&D | "External R&D" (Table F.1) | "Collaborative R&D" |
| `workforce_breadth` | mean of Q21_1–Q21_11 — 정부 규제별 혁신 영향 정도 | "workforce-breadth index" | "regulation-impact index" |
| `training_intensity` | mean of Q22_1–Q22_4 — 기후변화 관련 요소 영향 중요도 | "training-intensity index" | "climate-exposure index" |
| `legal_corp` | 법정유형 == 1 (대기업; SBR 1 대기업/2 중기업/3 소기업) | "legal-form / corporation indicator" | "large-enterprise indicator" |
| `sme` | 종사자규모 ≤ 2 (1: 10–49, 2: 50–99 employees) | "SME (<250 employees)" | "SME (<100 employees)" |
| `metro` | 지역 ∈ {1 서울, 2 부산, 9 경기} | "Seoul, Incheon, or Gyeonggi" | "Seoul, Busan, or Gyeonggi" |
| `log_employees` | log(종사자규모 size class + 1) | "Log(employees+1)" | "Log(employee size class + 1)" |
| Table 2 labels | Q1K1_5 / Q1K1_8 and Q1K1_4 / Q1K1_7 | labels swapped pairwise | Q1K1_5 diversification, Q1K1_8 new customers, Q1K1_4 quality, Q1K1_7 existing customers |

One descriptive statistic in Section 3.3 (correlation of tax-incentive uptake with Q11_3 "r = 0.41" and with Q5_1
"r = 0.18") existed in no results file; it was replaced in the proof by the computed values
(`results/tax_uptake_correlations_sec33_20261016.json`: r = 0.40 with R&D-active status Q11_4, r = 0.27 with Q5_1,
N = 4,595, both p < 0.001). Fig. 4's axis labels were corrected with a pixel-identical replacement figure
(`figures/Fig4_psm_balance_relabelled.pdf`).

## Does anything substantive depend on the four relabelled controls?
`code/sensitivity_drop4_controls.py` re-runs the preferred model and the whole robustness battery (bootstrap, PSM,
IV, Oster) with the four relabelled controls removed (`results/sensitivity_drop4_controls.json`).

| Variant | Preferred BP coefficient (HC3 SE, p) |
|---|---|
| published (12 controls; first stage as published) | +0.0622 (0.0271, p = 0.0216) |
| drop4_2nd (four controls removed from the second stage only) | +0.0623 (0.0284, p = 0.0284) |
| drop4_both (removed from both stages; Q11_2 is also a first-stage predictor) | +0.0511 (0.0295, p = 0.0834) |

Reading (from the full JSON): the coefficient stays between +0.05 and +0.06 in every variant; the 5 % significance
of the preferred estimate depends on keeping Q11_2 (ongoing innovation activity) somewhere in the model, which the
published specification does. The published numbers are unchanged; only the words describing the controls were.
