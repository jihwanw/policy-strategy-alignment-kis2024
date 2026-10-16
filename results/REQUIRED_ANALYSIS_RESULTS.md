# Revision-02 Required Analysis Results

## Sample flow (baseline strategy coding)

| Stage | N |
|---|---:|
| Full KIS manufacturing sample | 4,595 |
| Unsupported firms | 2,919 |
| Supported firms | 1,676 |
| Passive supported firms excluded from alignment analysis | 311 |
| Supported, strategically active analysis sample | 1,365 |
| Aligned | 1,021 |
| Misaligned | 344 |

## Baseline and preferred BP-innovation specifications

| Specification | Coef. | HC3 SE | p | N | R2 | AIC (second-stage LPM) |
|---|---:|---:|---:|---:|---:|---:|
| Published baseline | +0.084 | 0.029 | 0.004 | 1,365 | 0.250 | 1515.9 |
| Preferred expanded controls | +0.062 | 0.027 | 0.022 | 1,365 | 0.393 | 1239.4 |

## Price-competitiveness item sensitivity

| Coding | Exploration items | Exploitation items | BP coef. | p | N | Aligned | Misaligned |
|---|---|---|---:|---:|---:|---:|---:|
| baseline | Q1K1_2, Q1K1_5, Q1K1_8 | Q1K1_1, Q1K1_3, Q1K1_4, Q1K1_7 | +0.062 | 0.022 | 1,365 | 1,021 | 344 |
| price_excluded | Q1K1_2, Q1K1_5, Q1K1_8 | Q1K1_1, Q1K1_4, Q1K1_7 | +0.061 | 0.024 | 1,379 | 1,037 | 342 |
| price_reassigned | Q1K1_2, Q1K1_5, Q1K1_8, Q1K1_3 | Q1K1_1, Q1K1_4, Q1K1_7 | +0.056 | 0.036 | 1,367 | 1,026 | 341 |

## PSM disclosure

- Matching: 1:1 nearest neighbour, caliper 0.05, with replacement.
- Available aligned/comparison firms: 1,021/344.
- Matched pairs: 1,021; unique comparison firms: 253.
- Maximum reuse of one comparison firm: 28; effective comparison sample size: 123.5.
- Mean absolute SMD: 0.173 before, 0.069 after.
- BP ATT with replacement: +0.027 (cluster-robust SE 0.043, p=0.519).
- No-replacement sensitivity: 306 pairs; BP ATT +0.049 (p=0.216).

## Uncertainty interpretation

The correlation between the macro-calibrated exposure variable and firm-level uncertainty is 1.000000. The former is therefore only a constant rescaling of the latter, not an independently identified macroeconomic uncertainty measure.
