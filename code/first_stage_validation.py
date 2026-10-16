#!/usr/bin/env python3
"""
Compute the actual first-stage coefficients for the three selection
specifications (Spec A, B-explore, B-exploit) reported in Table 19
of the manuscript.
"""
import os, json, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.stats import norm
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Probit

# Repository-relative paths (override with environment variables PSA_ROOT / KIS_2024_PATH).
# The KIS 2024 microdata file is NOT distributed with this repository; see data/README.md.
ROOT = os.environ.get("PSA_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.environ.get("KIS_2024_PATH", os.path.join(ROOT, "data", "KIS_2024_배포용(제조업).xlsx"))
OUT = os.path.join(ROOT, "results", "first_stage_validation")
os.makedirs(OUT, exist_ok=True)

np.random.seed(42)
df = pd.read_excel(DATA, sheet_name=0)
df.columns = df.columns.str.strip()

# Build variables exactly as in revision_analyses.py
explore_cols = ['Q1K1_2', 'Q1K1_5', 'Q1K1_8']
exploit_cols = ['Q1K1_1', 'Q1K1_3', 'Q1K1_4', 'Q1K1_7']
df['explore_score'] = df[explore_cols].mean(axis=1)
df['exploit_score'] = df[exploit_cols].mean(axis=1)

explore_support = ['Q20_2', 'Q20_5', 'Q20_3']
exploit_support = ['Q20_1', 'Q20_4', 'Q20_6', 'Q20_7']
df['has_explore_sup'] = (df[explore_support] > 0).any(axis=1).astype(int)
df['has_exploit_sup'] = (df[exploit_support] > 0).any(axis=1).astype(int)
df['has_any_sup'] = ((df[explore_support + exploit_support] > 0).any(axis=1)).astype(int)

df['ind_support_rate'] = df.groupby('업종')['has_any_sup'].transform('mean')
df['firm_age'] = 2024 - df['설립연도']
df['log_employees'] = np.log(df['종사자규모'] + 1)
df['sme'] = (df['종사자규모'] <= 2).astype(int)
df['rd_active'] = df['Q11_4']
df['metro'] = df['지역'].isin([1, 2, 9]).astype(int)
df['rnd_personnel'] = df['Q11_2']   # Q11_2: innovation activity still ongoing at end-2023 [codebook 문11_2; questionnaire 문11-②]
df['legal_corp'] = (df['법정유형']==1).astype(int)   # 법정유형 == 1: large enterprise (SBR 1 대기업/2 중기업/3 소기업) [codebook 리스트 정보]

# First-stage covariates (matching revision_analyses.py)
first_x = ['explore_score','exploit_score','sme','firm_age','log_employees',
           'ind_support_rate','metro','rnd_personnel','legal_corp']

X1 = sm.add_constant(df[first_x].dropna())

# Spec A: any support
mA = Probit(df.loc[X1.index, 'has_any_sup'], X1).fit(disp=0, maxiter=200)

# Spec B-explore  
mB_exp = Probit(df.loc[X1.index, 'has_explore_sup'], X1).fit(disp=0, maxiter=200)

# Spec B-exploit
mB_exl = Probit(df.loc[X1.index, 'has_exploit_sup'], X1).fit(disp=0, maxiter=200)

print("="*70)
print("First-stage coefficient comparison (Probit)")
print("="*70)
print(f"\n{'Variable':<25} {'Spec A':>12} {'Spec B-exp':>12} {'Spec B-exl':>12}")
print("-"*70)
for var in ['explore_score','exploit_score','sme','firm_age','log_employees',
            'ind_support_rate','metro','rnd_personnel','legal_corp']:
    a = mA.params[var]
    a_p = mA.pvalues[var]
    e = mB_exp.params[var]
    e_p = mB_exp.pvalues[var]
    x = mB_exl.params[var]
    x_p = mB_exl.pvalues[var]
    def stars(p):
        if p < 0.01: return "***"
        if p < 0.05: return "**"
        if p < 0.10: return "*"
        return ""
    print(f"{var:<25} {a:>+8.3f}{stars(a_p):<3}  {e:>+8.3f}{stars(e_p):<3}  {x:>+8.3f}{stars(x_p):<3}")

print(f"\nPseudo-R²: {'':>13} {mA.prsquared:>10.3f}   {mB_exp.prsquared:>10.3f}   {mB_exl.prsquared:>10.3f}")
print(f"N:         {'':>13} {len(X1):>10}   {len(X1):>10}   {len(X1):>10}")

# Save results
results = {
    'spec_A_first_stage': {var: {'coef': float(mA.params[var]), 
                                  'se': float(mA.bse[var]),
                                  'p': float(mA.pvalues[var])} 
                            for var in first_x},
    'spec_B_explore_first_stage': {var: {'coef': float(mB_exp.params[var]),
                                          'se': float(mB_exp.bse[var]),
                                          'p': float(mB_exp.pvalues[var])} 
                                    for var in first_x},
    'spec_B_exploit_first_stage': {var: {'coef': float(mB_exl.params[var]),
                                          'se': float(mB_exl.bse[var]),
                                          'p': float(mB_exl.pvalues[var])} 
                                    for var in first_x},
    'pseudo_r2': {
        'spec_A': float(mA.prsquared),
        'spec_B_explore': float(mB_exp.prsquared),
        'spec_B_exploit': float(mB_exl.prsquared),
    },
    'n_obs': int(len(X1)),
}

with open(os.path.join(OUT, 'first_stage_coefs.json'), 'w') as f:
    json.dump(results, f, indent=2)
print(f"\n✓ Saved: {OUT}/first_stage_coefs.json")
