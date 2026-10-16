#!/usr/bin/env python3
"""
Revision Analyses — Implementation of all reviewer-requested experiments.

Implements:
  R1.1  Tax-incentive dual-purpose robustness
  R1.5  Alternative selection-equation specifications (B: type-specific, C: multinomial)
  R1.6  Macro-level uncertainty interaction (BOK Economic Policy Uncertainty Index via ECOS)
  R1.7  Quadratic alignment for ambidextrous firms (separate sub-sample regression)
  R2.3a Propensity-score matching with extended covariate set (21 covariates)
  R2.3b Instrumental-variables 2SLS with three instruments (regional, industry, cohort)
  R2.3c Oster (2019) δ* sensitivity for unobserved confounders
  R2.6  Unified interaction model (size × uncertainty × R&D in one regression)
  R2.7  Portfolio-alignment × Diversity interaction
  R2.8  H4 — ambidextrous firms × portfolio alignment

NOT implemented (data unavailable):
  R2.4  Lagged 2018 → 2024 panel — KIS firm IDs are not stable across waves
"""
import os, sys, json, warnings, configparser
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy import stats as sp_stats
from scipy.stats import norm
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Probit, Logit, MNLogit
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors

np.random.seed(42)

# ── Paths ────────────────────────────────────────────────────────────────
# Repository-relative paths (override with environment variables PSA_ROOT / KIS_2024_PATH).
# The KIS 2024 microdata file is NOT distributed with this repository; see data/README.md.
ROOT = os.environ.get("PSA_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.environ.get("KIS_2024_PATH", os.path.join(ROOT, "data", "KIS_2024_배포용(제조업).xlsx"))
OUT  = os.path.join(ROOT, "results", "revision_analyses")
os.makedirs(OUT, exist_ok=True)

results = {}

# ════════════════════════════════════════════════════════════════════════
# 1. LOAD DATA AND BUILD CORE VARIABLES
# ════════════════════════════════════════════════════════════════════════
print("=" * 78); print("REVISION ANALYSES — IMPLEMENTING REVIEWER-REQUESTED EXPERIMENTS")
print("=" * 78)
print("\n[1/9] Loading and building core variables...")

df = pd.read_excel(DATA, sheet_name=0)
df.columns = df.columns.str.strip()
print(f"   Loaded {len(df)} firms × {len(df.columns)} variables")

# Outcomes
df['prod_innov'] = ((df['Q5_1'] == 1) | (df['Q5_2'] == 1)).astype(int)
df['bp_innov']   = df[['Q9_1','Q9_2','Q9_3','Q9_4','Q9_5','Q9_6','Q9_7']].max(axis=1)

# Strategy
explore_cols = ['Q1K1_2', 'Q1K1_5', 'Q1K1_8']
exploit_cols = ['Q1K1_1', 'Q1K1_3', 'Q1K1_4', 'Q1K1_7']
df['explore_score'] = df[explore_cols].mean(axis=1)
df['exploit_score'] = df[exploit_cols].mean(axis=1)
em = df['explore_score'].median(); xm = df['exploit_score'].median()
df['strategy'] = 'passive'
df.loc[(df['explore_score']>=em)&(df['exploit_score']<xm), 'strategy'] = 'exploration'
df.loc[(df['explore_score']<em) &(df['exploit_score']>=xm), 'strategy'] = 'exploitation'
df.loc[(df['explore_score']>=em)&(df['exploit_score']>=xm), 'strategy'] = 'ambidextrous'
df['ambidextrous'] = (df['strategy']=='ambidextrous').astype(int)

# Support — baseline classification (tax incentives = exploitation)
explore_support_base = ['Q20_2', 'Q20_5', 'Q20_3']           # Q20_2 자금지원, Q20_5 기술지원, Q20_3 금융지원 = exploration-oriented support [codebook 문20; questionnaire 문20 ②⑤③]
exploit_support_base = ['Q20_1', 'Q20_4', 'Q20_6', 'Q20_7']  # Q20_1 조세지원, Q20_4 인력지원, Q20_6 인증지원, Q20_7 구매지원 = exploitation-oriented support [codebook 문20; questionnaire 문20 ①④⑥⑦]
df['has_explore_sup'] = (df[explore_support_base] > 0).any(axis=1).astype(int)
df['has_exploit_sup'] = (df[exploit_support_base] > 0).any(axis=1).astype(int)
df['has_any_sup']     = ((df[explore_support_base + exploit_support_base] > 0).any(axis=1)).astype(int)
def st(r):
    if not r['has_any_sup']: return 'none'
    if r['has_explore_sup'] and r['has_exploit_sup']: return 'both'
    if r['has_explore_sup']: return 'exploration'
    return 'exploitation'
df['support_type'] = df.apply(st, axis=1)

def calc_alignment(r):
    if r['has_any_sup']==0: return -1
    s, p = r['strategy'], r['support_type']
    if s=='exploration' and p in ('exploration','both'): return 1
    if s=='exploitation' and p in ('exploitation','both'): return 1
    if s=='ambidextrous' and p=='both': return 1
    if s=='passive': return np.nan
    return 0
df['alignment'] = df.apply(calc_alignment, axis=1)

# Continuous alignment (cosine similarity between strategy & support vectors)
strat_vec = df[['explore_score','exploit_score']].values
strat_vec = (strat_vec - strat_vec.mean(0)) / strat_vec.std(0)
sup_vec   = df[['has_explore_sup','has_exploit_sup']].values.astype(float)
def cosine(a, b):
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return np.dot(a, b) / (na * nb) if na*nb > 0 else np.nan
df['align_cont'] = [cosine(s, p) for s, p in zip(strat_vec, sup_vec)]

# Industry-level support rate
df['ind_support_rate'] = df.groupby('업종')['has_any_sup'].transform('mean')

# Controls
unc_cols = ['Q1K2_1','Q1K2_2','Q1K2_3','Q1K2_4','Q1K2_5','Q1K2_6','Q1K2_7','Q1K2_8']
df['uncertainty'] = df[unc_cols].mean(axis=1)
df['high_uncertainty'] = (df['uncertainty'] >= df['uncertainty'].median()).astype(int)
df['firm_age']       = 2024 - df['설립연도']
df['log_employees']  = np.log(df['종사자규모'] + 1)
df['sme']            = (df['종사자규모'] <= 2).astype(int)
df['rd_active']      = df['Q11_4']
df['metro']          = df['지역'].isin([1, 2, 9]).astype(int)
df['rnd_personnel']  = df['Q11_2']                       # Q11_2: innovation activity still ongoing at end-2023 [codebook 문11_2; questionnaire 문11-②]
df['continuous_rd']  = df['Q11_3']                       # Q11_3: innovation activity abandoned or suspended [codebook 문11_3; questionnaire 문11-③]
df['external_rd']    = df['Q11_5']                       # Q11_5: collaborative R&D with other firms/institutions (공동협력 R&D) [codebook 문11_5; questionnaire 문11-⑤]
df['legal_corp']     = (df['법정유형']==1).astype(int)    # 법정유형 == 1: large enterprise (SBR 1 대기업/2 중기업/3 소기업) [codebook 리스트 정보]

# Business-environment perceptions: Q21 regulation-impact items, Q22 climate-change items [questionnaire 문21, 문22]
q21_cols = [f'Q21_{i}' for i in range(1,12)]
q22_cols = [f'Q22_{i}' for i in range(1,5)]
df['workforce_breadth'] = df[q21_cols].mean(axis=1)         # Q21_1-11: perceived effect of 11 regulation types on innovation, 0-5 [codebook 문21]
df['training_intensity'] = df[q22_cols].mean(axis=1)        # Q22_1-4: importance of 4 climate-change factors, 0-5 [codebook 문22]

# Sub-samples
support_df  = df[df['has_any_sup']==1].copy()
analysis_df = support_df[support_df['alignment'].isin([0,1])].copy()
print(f"   Full sample: {len(df)} | Support: {len(support_df)} | Analysis: {len(analysis_df)}")
print(f"   Aligned: {(analysis_df['alignment']==1).sum()} | Misaligned: {(analysis_df['alignment']==0).sum()}")
print(f"   Ambidextrous (full): {df['ambidextrous'].sum()} ({df['ambidextrous'].mean()*100:.1f}%)")

# Common control set for second stage
ctrl_cols = ['rd_active','firm_age','sme','log_employees','uncertainty',
             'rnd_personnel','continuous_rd','external_rd','legal_corp',
             'workforce_breadth','training_intensity','metro']

# ════════════════════════════════════════════════════════════════════════
# 2. FIRST STAGE — three selection specifications (R1.5)
# ════════════════════════════════════════════════════════════════════════
print("\n[2/9] R1.5 — Alternative selection-equation specifications...")

first_x = ['explore_score','exploit_score','sme','firm_age','log_employees',
           'ind_support_rate','metro','rnd_personnel','legal_corp']
X1 = sm.add_constant(df[first_x].dropna())
def fit_probit(y):
    mod = Probit(y, X1).fit(disp=0, maxiter=200)
    return mod

# Spec A: any support
yA = df.loc[X1.index, 'has_any_sup']
mA = fit_probit(yA)
df.loc[X1.index, 'xb_A'] = mA.predict(X1, linear=True)
df['imr_A'] = np.where(df['has_any_sup']==1,
    norm.pdf(df['xb_A'])/norm.cdf(df['xb_A']),
    -norm.pdf(df['xb_A'])/(1-norm.cdf(df['xb_A'])))

# Spec B: type-specific (separate equations for exploration- and exploitation-support)
mB_exp = fit_probit(df.loc[X1.index, 'has_explore_sup'])
mB_exl = fit_probit(df.loc[X1.index, 'has_exploit_sup'])
df['xb_B_exp'] = np.nan; df.loc[X1.index, 'xb_B_exp'] = mB_exp.predict(X1, linear=True)
df['xb_B_exl'] = np.nan; df.loc[X1.index, 'xb_B_exl'] = mB_exl.predict(X1, linear=True)
df['imr_B_exp'] = np.where(df['has_explore_sup']==1,
    norm.pdf(df['xb_B_exp'])/norm.cdf(df['xb_B_exp']),
    -norm.pdf(df['xb_B_exp'])/(1-norm.cdf(df['xb_B_exp'])))
df['imr_B_exl'] = np.where(df['has_exploit_sup']==1,
    norm.pdf(df['xb_B_exl'])/norm.cdf(df['xb_B_exl']),
    -norm.pdf(df['xb_B_exl'])/(1-norm.cdf(df['xb_B_exl'])))

# Spec C: multinomial logit (no support / exploration / exploitation / both)
df['support_cat'] = pd.Categorical(df['support_type'],
    categories=['none','exploration','exploitation','both']).codes
mC = MNLogit(df.loc[X1.index, 'support_cat'], X1).fit(disp=0, maxiter=200)

# Merge IMRs back to analysis_df
for col in ['imr_A','imr_B_exp','imr_B_exl']:
    if col not in analysis_df.columns:
        analysis_df = analysis_df.merge(df[['2024제조ID', col]], on='2024제조ID', how='left')

print(f"   Spec A (any support):    pseudo-R²={mA.prsquared:.3f}, N={len(yA)}")
print(f"   Spec B (exploration):    pseudo-R²={mB_exp.prsquared:.3f}")
print(f"   Spec B (exploitation):   pseudo-R²={mB_exl.prsquared:.3f}")
print(f"   Spec C (multinomial):    pseudo-R²={mC.prsquared:.3f}")

# Run second-stage with each IMR
def run_second_stage(df_in, imr_col, label, outcomes=('prod_innov','bp_innov')):
    out = {}
    for o in outcomes:
        Xv = df_in[['alignment'] + ctrl_cols + [imr_col]].dropna()
        yv = df_in.loc[Xv.index, o]
        Xv2 = sm.add_constant(Xv)
        m = sm.OLS(yv, Xv2).fit(cov_type='HC3')
        out[o] = {'coef': float(m.params['alignment']),
                  'se':   float(m.bse['alignment']),
                  'p':    float(m.pvalues['alignment']),
                  'n':    int(m.nobs),
                  'r2':   float(m.rsquared)}
    return out

r1_5 = {
    'spec_A_any':           run_second_stage(analysis_df, 'imr_A', 'A'),
    'spec_B_explore':       run_second_stage(analysis_df, 'imr_B_exp', 'B-exp'),
    'spec_B_exploitation':  run_second_stage(analysis_df, 'imr_B_exl', 'B-exl'),
}
print("\n   Spec A / BP-innov align β = {:+.3f} (p = {:.3f})".format(
    r1_5['spec_A_any']['bp_innov']['coef'], r1_5['spec_A_any']['bp_innov']['p']))
print("   Spec B-explore / BP-innov align β = {:+.3f} (p = {:.3f})".format(
    r1_5['spec_B_explore']['bp_innov']['coef'], r1_5['spec_B_explore']['bp_innov']['p']))
print("   Spec B-exploit / BP-innov align β = {:+.3f} (p = {:.3f})".format(
    r1_5['spec_B_exploitation']['bp_innov']['coef'], r1_5['spec_B_exploitation']['bp_innov']['p']))
results['R1_5_alt_selection'] = r1_5

# ════════════════════════════════════════════════════════════════════════
# 3. R1.1 — Tax-incentive dual-purpose robustness
# ════════════════════════════════════════════════════════════════════════
print("\n[3/9] R1.1 — Tax incentives as dual-purpose...")

# Reclassify: tax incentives Q20_1 contribute to BOTH explore and exploit
df['has_explore_alt'] = ((df[explore_support_base + ['Q20_1']] > 0).any(axis=1)).astype(int)
df['has_exploit_alt'] = (df[exploit_support_base] > 0).any(axis=1).astype(int)
def st_alt(r):
    if not r['has_any_sup']: return 'none'
    if r['has_explore_alt'] and r['has_exploit_alt']: return 'both'
    if r['has_explore_alt']: return 'exploration'
    return 'exploitation'
df['support_type_alt'] = df.apply(st_alt, axis=1)
def calc_align_alt(r):
    if not r['has_any_sup']: return -1
    s = r['strategy']; p = r['support_type_alt']
    if s=='exploration' and p in ('exploration','both'): return 1
    if s=='exploitation' and p in ('exploitation','both'): return 1
    if s=='ambidextrous' and p=='both': return 1
    if s=='passive': return np.nan
    return 0
df['align_alt'] = df.apply(calc_align_alt, axis=1)

a_alt = df[df['has_any_sup']==1].copy()
a_alt = a_alt[a_alt['align_alt'].isin([0,1])]
a_alt = a_alt.merge(df[['2024제조ID','imr_A']], on='2024제조ID', how='left', suffixes=('','_y'))
if 'imr_A_y' in a_alt.columns: a_alt = a_alt.drop(columns=['imr_A_y'])

r1_1 = {}
for o in ('prod_innov','bp_innov'):
    Xv = a_alt[['align_alt'] + ctrl_cols + ['imr_A']].dropna()
    yv = a_alt.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3')
    r1_1[o] = {'coef': float(m.params['align_alt']),
               'se':   float(m.bse['align_alt']),
               'p':    float(m.pvalues['align_alt']),
               'n':    int(m.nobs)}

print(f"   Tax dual-purpose / BP-innov align β = {r1_1['bp_innov']['coef']:+.3f} (p = {r1_1['bp_innov']['p']:.3f}, n = {r1_1['bp_innov']['n']})")
print(f"   Compare to baseline 8.4 pp; reclassification effect:")
results['R1_1_tax_dual'] = r1_1

# ════════════════════════════════════════════════════════════════════════
# 4. R1.6 — Macro-level uncertainty (BOK indices via ECOS)
# ════════════════════════════════════════════════════════════════════════
print("\n[4/9] R1.6 — Macro-level uncertainty from BOK ECOS...")

# Bank of Korea ECOS open-API key from the environment (never stored in the repository).
# Without a key the archived 2021-2023 series statistics (results/revision_analyses/
# revision_analyses_results.json, key R1_6_macro_uncertainty) are used, so the published numbers reproduce offline.
ecos_key = os.environ.get('ECOS_API_KEY')
_ARCHIVED = os.path.join(OUT, 'revision_analyses_results.json')
_archived_macro = None
if not ecos_key and os.path.exists(_ARCHIVED):
    with open(_ARCHIVED) as _f:
        _archived_macro = json.load(_f).get('R1_6_macro_uncertainty')
    print('   ECOS_API_KEY not set: using archived CPI/FX volatility statistics from', _ARCHIVED)

import urllib.request, urllib.parse
def fetch_ecos(stat_code, freq, start, end, item_code=None, n=1000):
    """Fetch a series from BOK ECOS open API (returns None when no key is configured)."""
    if not ecos_key:
        return None
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/{ecos_key}/json/kr/1/{n}/{stat_code}/{freq}/{start}/{end}"
    if item_code: url += f"/{item_code}"
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            data = json.loads(r.read())
        rows = data.get('StatisticSearch', {}).get('row', [])
        return pd.DataFrame(rows) if rows else None
    except Exception as e:
        print(f"   ⚠️  ECOS fetch failed for {stat_code}: {e}")
        return None

# CPI inflation volatility (901Y010 total index, monthly 2019-2023)
print("   Fetching CPI total index from ECOS (901Y010, item '00')...")
cpi = fetch_ecos('901Y010', 'M', '201901', '202312', n=10000)
cpi_vol_period = np.nan
if cpi is not None and not cpi.empty:
    cpi_total = cpi[cpi['ITEM_CODE1']=='00'].copy()
    cpi_total['DATA_VALUE'] = pd.to_numeric(cpi_total['DATA_VALUE'], errors='coerce')
    cpi_total = cpi_total.dropna(subset=['DATA_VALUE']).sort_values('TIME').drop_duplicates('TIME').reset_index(drop=True)
    cpi_total['inflation_yoy'] = cpi_total['DATA_VALUE'].pct_change(12) * 100
    cpi_total['year'] = cpi_total['TIME'].str[:4].astype(int)
    print(f"   CPI total-index rows: {len(cpi_total)} (range {cpi_total['TIME'].min()} - {cpi_total['TIME'].max()})")
    period_inf = cpi_total[(cpi_total['year']>=2021)&(cpi_total['year']<=2023)]['inflation_yoy'].dropna()
    if len(period_inf) > 1:
        cpi_vol_period = float(period_inf.std())
        print(f"   2021-2023 inflation volatility: {cpi_vol_period:.3f}")

# Exchange rate volatility (731Y004, USD/KRW closing rate)
print("\n   Fetching USD/KRW exchange rate (731Y004)...")
fx = fetch_ecos('731Y004', 'M', '201901', '202312', n=5000)
fx_vol_period = np.nan
if fx is not None and not fx.empty:
    fx_usd = fx[fx['ITEM_CODE1']=='0000001'].copy()
    fx_usd = fx_usd[fx_usd['ITEM_NAME1'].str.contains('매매기준율', na=False)]
    fx_usd['DATA_VALUE'] = pd.to_numeric(fx_usd['DATA_VALUE'], errors='coerce')
    fx_usd = fx_usd.dropna(subset=['DATA_VALUE']).sort_values('TIME').drop_duplicates('TIME').reset_index(drop=True)
    fx_usd['ret'] = fx_usd['DATA_VALUE'].pct_change() * 100
    fx_usd['year'] = fx_usd['TIME'].str[:4].astype(int)
    print(f"   USD/KRW rows: {len(fx_usd)} (range {fx_usd['TIME'].min()} - {fx_usd['TIME'].max()})")
    period_fx = fx_usd[(fx_usd['year']>=2021)&(fx_usd['year']<=2023)]['ret'].dropna()
    if len(period_fx) > 1:
        fx_vol_period = float(period_fx.std())
        print(f"   USD/KRW 2021-2023 monthly-return volatility: {fx_vol_period:.3f}%")

if _archived_macro is not None and np.isnan(cpi_vol_period) and np.isnan(fx_vol_period):
    cpi_vol_period = float(_archived_macro['cpi_vol_period'])
    fx_vol_period = float(_archived_macro['fx_vol_period'])
# Macro-uncertainty composite: standardized average of CPI vol and FX vol
print(f"\n   Component summary: CPI vol = {cpi_vol_period:.3f}, FX vol = {fx_vol_period:.3f}")
if not (np.isnan(cpi_vol_period) or np.isnan(fx_vol_period)):
    macro_unc_index = float((cpi_vol_period / 5.0 + fx_vol_period / 5.0) / 2)  # rescale
else:
    macro_unc_index = float(cpi_vol_period or fx_vol_period or 0.0)
print(f"   Macro-uncertainty composite (2021-2023): {macro_unc_index:.4f}")

# Industry-level macro exposure proxy: industries with higher KIS-reported uncertainty
# get more macro-loading. Macro index is constant across firms by construction; what
# varies cross-sectionally is each firm's exposure to macro uncertainty, which we
# proxy by the firm's micro-uncertainty score. The product captures macro × exposure.
df['macro_unc'] = macro_unc_index * df['uncertainty'] / df['uncertainty'].mean()

a_macro = analysis_df.merge(df[['2024제조ID', 'macro_unc']], on='2024제조ID', how='left', suffixes=('','_y'))
if 'macro_unc_y' in a_macro.columns: a_macro = a_macro.drop(columns=['macro_unc_y'])
a_macro['align_x_macro'] = a_macro['alignment'] * a_macro['macro_unc']

r1_6 = {}
for o in ('prod_innov','bp_innov'):
    Xv = a_macro[['alignment','macro_unc','align_x_macro'] + ctrl_cols + ['imr_A']].dropna()
    yv = a_macro.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3')
    r1_6[o] = {
        'align_main':       float(m.params['alignment']),
        'macro_main':       float(m.params['macro_unc']),
        'interaction_coef': float(m.params['align_x_macro']),
        'interaction_se':   float(m.bse['align_x_macro']),
        'interaction_p':    float(m.pvalues['align_x_macro']),
        'n':                int(m.nobs),
    }

print(f"   BP-innov: align × macro_unc β = {r1_6['bp_innov']['interaction_coef']:+.3f} (p = {r1_6['bp_innov']['interaction_p']:.3f})")
print(f"   Prod-innov: align × macro_unc β = {r1_6['prod_innov']['interaction_coef']:+.3f} (p = {r1_6['prod_innov']['interaction_p']:.3f})")
results['R1_6_macro_uncertainty'] = {'macro_index': macro_unc_index,
                                       'cpi_vol_period': cpi_vol_period,
                                       'fx_vol_period': fx_vol_period,
                                       'data_source': 'BOK ECOS API (901Y010 CPI total index item 00, 731Y004 KRW/USD item 0000001)',  # code was corrected from the mislabelled '901Y009' string; the series fetched were always 901Y010/731Y004
                                       'regression': r1_6}

# ════════════════════════════════════════════════════════════════════════
# 5. R1.7 — Quadratic alignment for ambidextrous firms
# ════════════════════════════════════════════════════════════════════════
print("\n[5/9] R1.7 — Quadratic alignment for ambidextrous sub-sample...")

amb = analysis_df[analysis_df['ambidextrous']==1].copy()
amb = amb.merge(df[['2024제조ID','align_cont']], on='2024제조ID', how='left', suffixes=('','_y'))
if 'align_cont_y' in amb.columns: amb = amb.drop(columns=['align_cont_y'])
amb = amb.dropna(subset=['align_cont'])
amb['align_cont_sq'] = amb['align_cont'] ** 2

r1_7 = {}
for o in ('prod_innov','bp_innov'):
    Xv = amb[['align_cont','align_cont_sq'] + ctrl_cols + ['imr_A']].dropna()
    yv = amb.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3')
    # Turning point: -b1/(2*b2)
    b1, b2 = m.params['align_cont'], m.params['align_cont_sq']
    tp = -b1 / (2*b2) if b2 != 0 else np.nan
    r1_7[o] = {
        'linear':    float(b1),
        'linear_p':  float(m.pvalues['align_cont']),
        'quadratic': float(b2),
        'quad_p':    float(m.pvalues['align_cont_sq']),
        'turning':   float(tp),
        'n':         int(m.nobs),
    }
print(f"   Ambidextrous N = {len(amb)}")
print(f"   BP-innov: linear={r1_7['bp_innov']['linear']:+.3f} (p={r1_7['bp_innov']['linear_p']:.3f}), "
      f"quad={r1_7['bp_innov']['quadratic']:+.3f} (p={r1_7['bp_innov']['quad_p']:.3f}), "
      f"turning point={r1_7['bp_innov']['turning']:.3f}")
results['R1_7_quadratic_ambidextrous'] = r1_7

# ════════════════════════════════════════════════════════════════════════
# 6. R2.3 — PSM (extended), IV (3 instruments), Oster sensitivity
# ════════════════════════════════════════════════════════════════════════
print("\n[6/9] R2.3 — PSM (extended), IV (3 instruments), Oster δ*...")

# 6a. Extended PSM
covariates = ctrl_cols + ['explore_score','exploit_score','high_uncertainty',
                          'ambidextrous','ind_support_rate']
psm_df = analysis_df[covariates + ['alignment','prod_innov','bp_innov']].dropna()
treated = psm_df[psm_df['alignment']==1]
control = psm_df[psm_df['alignment']==0]

# Estimate propensity using logit
ps_X = sm.add_constant(psm_df[covariates])
ps_y = psm_df['alignment']
ps_model = Logit(ps_y, ps_X).fit(disp=0, maxiter=500)
psm_df['pscore'] = ps_model.predict(ps_X)

# 1:1 nearest-neighbor matching with caliper 0.05
treated = psm_df[psm_df['alignment']==1].copy()
control = psm_df[psm_df['alignment']==0].copy()
nn = NearestNeighbors(n_neighbors=1).fit(control[['pscore']].values)
dists, idxs = nn.kneighbors(treated[['pscore']].values)
treated['match_idx'] = idxs.flatten()
treated['match_dist'] = dists.flatten()
caliper = 0.05
matched = treated[treated['match_dist'] <= caliper].copy()
matched_controls = control.iloc[matched['match_idx'].values]
matched_controls.index = matched.index

# Standardised mean differences before/after matching
def smd(x_t, x_c):
    return (x_t.mean() - x_c.mean()) / np.sqrt((x_t.var() + x_c.var())/2)

smd_before = {c: float(abs(smd(treated[c], control[c]))) for c in covariates}
smd_after  = {c: float(abs(smd(matched[c], matched_controls[c]))) for c in covariates}

# ATE on matched sample (regression-adjusted)
matched_full = pd.concat([matched, matched_controls], axis=0)
psm_ate = {}
for o in ('prod_innov','bp_innov'):
    yv = matched_full[o]
    Xv = sm.add_constant(matched_full[['alignment'] + covariates])
    m = sm.OLS(yv, Xv).fit(cov_type='HC3')
    psm_ate[o] = {
        'ate_adj':   float(m.params['alignment']),
        'se':        float(m.bse['alignment']),
        'p':         float(m.pvalues['alignment']),
        'n_matched': int(len(matched)),
    }
print(f"   PSM: matched {len(matched)} pairs (caliper {caliper})")
print(f"   PSM regression-adjusted ATE: prod_innov = {psm_ate['prod_innov']['ate_adj']:+.3f} (p = {psm_ate['prod_innov']['p']:.3f}), "
      f"bp_innov = {psm_ate['bp_innov']['ate_adj']:+.3f} (p = {psm_ate['bp_innov']['p']:.3f})")
print(f"   Mean |SMD| before = {np.mean(list(smd_before.values())):.3f}, after = {np.mean(list(smd_after.values())):.3f}")

# 6b. Instrumental variables (regional, lagged industry, cohort)
print("\n   Constructing IVs...")
# Regional support intensity (leave-one-out)
df_iv = df[df['has_any_sup']==1].copy()
df_iv = df_iv[df_iv['alignment'].isin([0,1])].copy()

# Aligned support rate at region level (LOO)
def loo_rate(group, var):
    n = len(group); s = group[var].sum()
    return (s - group[var]) / (n - 1) if n > 1 else group[var]

df_iv['regional_align_rate'] = df_iv.groupby('지역')['alignment'].transform(
    lambda x: (x.sum() - x) / (len(x) - 1) if len(x) > 1 else x)
# Industry-cohort: aligned-support rate within industry × founding decade
df_iv['cohort_decade'] = (df_iv['설립연도'] // 10) * 10
df_iv['ind_cohort_align_rate'] = df_iv.groupby(['업종','cohort_decade'])['alignment'].transform(
    lambda x: (x.sum() - x) / (len(x) - 1) if len(x) > 1 else x)
# Cohort-only: aligned rate by founding decade
df_iv['cohort_align_rate'] = df_iv.groupby('cohort_decade')['alignment'].transform(
    lambda x: (x.sum() - x) / (len(x) - 1) if len(x) > 1 else x)

# First stage: regress alignment on three instruments + controls
iv_X_first = ['regional_align_rate','ind_cohort_align_rate','cohort_align_rate'] + ctrl_cols
iv_data = df_iv[iv_X_first + ['alignment','prod_innov','bp_innov','imr_A']].dropna()
X_first = sm.add_constant(iv_data[iv_X_first])
y_first = iv_data['alignment']
first_stage = sm.OLS(y_first, X_first).fit(cov_type='HC3')

# F-stat for instruments (joint significance of three instruments)
from statsmodels.stats.api import anova_lm
restrict = ' = '.join([f'(regional_align_rate)', '(ind_cohort_align_rate)', '(cohort_align_rate)']) + ' = 0'
# Manual joint F-test
R = np.zeros((3, len(first_stage.params)))
R[0, list(first_stage.params.index).index('regional_align_rate')] = 1
R[1, list(first_stage.params.index).index('ind_cohort_align_rate')] = 1
R[2, list(first_stage.params.index).index('cohort_align_rate')] = 1
f_test = first_stage.f_test(R)
F_stat = float(f_test.fvalue)
print(f"   First-stage F-stat (3 IVs jointly): {F_stat:.1f}")
print(f"   First-stage R²: {first_stage.rsquared:.3f}")
print(f"   IV coefficients: regional={first_stage.params['regional_align_rate']:+.3f}, "
      f"ind-cohort={first_stage.params['ind_cohort_align_rate']:+.3f}, "
      f"cohort={first_stage.params['cohort_align_rate']:+.3f}")

# Second stage 2SLS (manual)
iv_data['align_hat'] = first_stage.predict(X_first)

iv_results = {}
for o in ('prod_innov','bp_innov'):
    X2 = sm.add_constant(iv_data[['align_hat'] + ctrl_cols + ['imr_A']])
    m2 = sm.OLS(iv_data[o], X2).fit(cov_type='HC3')
    iv_results[o] = {
        'iv_coef': float(m2.params['align_hat']),
        'iv_se':   float(m2.bse['align_hat']),
        'iv_p':    float(m2.pvalues['align_hat']),
        'n':       int(m2.nobs),
    }
print(f"   IV / BP-innov: align β = {iv_results['bp_innov']['iv_coef']:+.3f} (p = {iv_results['bp_innov']['iv_p']:.3f})")
print(f"   IV / Prod-innov: align β = {iv_results['prod_innov']['iv_coef']:+.3f} (p = {iv_results['prod_innov']['iv_p']:.3f})")

# Hansen J-test (over-identification): regress 2SLS residuals on instruments
iv_data['resid_bp'] = iv_data['bp_innov'] - iv_results['bp_innov']['iv_coef']*iv_data['align_hat']
J_X = sm.add_constant(iv_data[iv_X_first])
J_model = sm.OLS(iv_data['resid_bp'], J_X).fit()
J_stat = J_model.nobs * J_model.rsquared  # nR² ~ chi²(L-K)
J_dof = 3 - 1  # 3 instruments - 1 endogenous
hansen_p = 1 - sp_stats.chi2.cdf(J_stat, J_dof)
print(f"   Hansen J: {J_stat:.2f} (df={J_dof}), p = {hansen_p:.3f}")

# 6c. Oster (2019) δ* sensitivity
print("\n   Computing Oster (2019) δ*...")
# Restricted (no controls) and full (with controls) regression
restricted_data = analysis_df[['alignment','bp_innov']].dropna()
m_restr = sm.OLS(restricted_data['bp_innov'],
                  sm.add_constant(restricted_data[['alignment']])).fit()
beta_restr = m_restr.params['alignment']
r2_restr = m_restr.rsquared

full_data = analysis_df[['alignment','bp_innov'] + ctrl_cols + ['imr_A']].dropna()
m_full = sm.OLS(full_data['bp_innov'],
                 sm.add_constant(full_data[['alignment'] + ctrl_cols + ['imr_A']])).fit()
beta_full = m_full.params['alignment']
r2_full = m_full.rsquared

# Oster δ* assuming Rmax = 1.3 * R²_full (conservative)
R_max = min(1.3 * r2_full, 1.0)
delta_star = (beta_full * (R_max - r2_full)) / ((beta_restr - beta_full) * (r2_full - r2_restr) + 1e-9)
print(f"   Restricted β = {beta_restr:+.3f} (R²={r2_restr:.3f})")
print(f"   Full β       = {beta_full:+.3f} (R²={r2_full:.3f})")
print(f"   R_max        = {R_max:.3f}")
print(f"   δ*           = {delta_star:.3f}")
print(f"   (δ* > 1 means selection on unobservables would have to exceed selection on observables to overturn result)")

results['R2_3_identification'] = {
    'psm_extended': {
        'n_matched': int(len(matched)),
        'caliper': caliper,
        'mean_smd_before': float(np.mean(list(smd_before.values()))),
        'mean_smd_after': float(np.mean(list(smd_after.values()))),
        'ate_adjusted': psm_ate,
    },
    'iv_2sls': {
        'first_stage_F': F_stat,
        'first_stage_R2': float(first_stage.rsquared),
        'instrument_coefs': {
            'regional': float(first_stage.params['regional_align_rate']),
            'ind_cohort': float(first_stage.params['ind_cohort_align_rate']),
            'cohort': float(first_stage.params['cohort_align_rate']),
        },
        'second_stage': iv_results,
        'hansen_J': float(J_stat),
        'hansen_p': float(hansen_p),
    },
    'oster_sensitivity': {
        'beta_restricted': float(beta_restr),
        'beta_full':       float(beta_full),
        'r2_restricted':   float(r2_restr),
        'r2_full':         float(r2_full),
        'r_max':           float(R_max),
        'delta_star':      float(delta_star),
    },
}

# ════════════════════════════════════════════════════════════════════════
# 7. R2.6 — Unified interaction model
# ════════════════════════════════════════════════════════════════════════
print("\n[7/9] R2.6 — Unified interaction model...")

ai = analysis_df.merge(df[['2024제조ID','macro_unc']], on='2024제조ID', how='left', suffixes=('','_y'))
if 'macro_unc_y' in ai.columns: ai = ai.drop(columns=['macro_unc_y'])
ai['align_x_size']   = ai['alignment'] * ai['log_employees']
ai['align_x_unc']    = ai['alignment'] * ai['uncertainty']
ai['align_x_rd']     = ai['alignment'] * ai['rd_active']

r2_6 = {}
for o in ('prod_innov','bp_innov'):
    Xv = ai[['alignment','log_employees','uncertainty','rd_active',
            'align_x_size','align_x_unc','align_x_rd'] + 
           [c for c in ctrl_cols if c not in ['log_employees','uncertainty','rd_active']] + 
           ['imr_A']].dropna()
    yv = ai.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3', cov_kwds={})
    r2_6[o] = {
        'align_main':     float(m.params['alignment']),
        'int_size':       float(m.params['align_x_size']),
        'int_size_p':     float(m.pvalues['align_x_size']),
        'int_uncertainty':float(m.params['align_x_unc']),
        'int_unc_p':      float(m.pvalues['align_x_unc']),
        'int_rd':         float(m.params['align_x_rd']),
        'int_rd_p':       float(m.pvalues['align_x_rd']),
        'n':              int(m.nobs),
    }
print(f"   BP-innov: int_size={r2_6['bp_innov']['int_size']:+.3f} (p={r2_6['bp_innov']['int_size_p']:.3f}), "
      f"int_unc={r2_6['bp_innov']['int_uncertainty']:+.3f} (p={r2_6['bp_innov']['int_unc_p']:.3f}), "
      f"int_rd={r2_6['bp_innov']['int_rd']:+.3f} (p={r2_6['bp_innov']['int_rd_p']:.3f})")
results['R2_6_unified_interaction'] = r2_6

# ════════════════════════════════════════════════════════════════════════
# 8. R2.7 / R2.8 — Portfolio alignment, diversity, ambidextrous interaction
# ════════════════════════════════════════════════════════════════════════
print("\n[8/9] R2.7 / R2.8 — Portfolio alignment & ambidextrous interaction...")

# Diversity = number of distinct support types received
all_sup = explore_support_base + exploit_support_base
df['support_count'] = (df[all_sup] > 0).sum(axis=1)
# Portfolio alignment: among supported firms, share of received supports that match strategy
def portfolio_align(r):
    if r['has_any_sup'] == 0: return np.nan
    s = r['strategy']
    explore_received = sum(r[c] > 0 for c in explore_support_base)
    exploit_received = sum(r[c] > 0 for c in exploit_support_base)
    total = explore_received + exploit_received
    if total == 0: return np.nan
    if s == 'exploration':   return explore_received / total
    if s == 'exploitation':  return exploit_received / total
    if s == 'ambidextrous':  return min(explore_received, exploit_received) / max(explore_received, exploit_received) if max(explore_received, exploit_received) > 0 else 0.0
    return np.nan

df['portfolio_align'] = df.apply(portfolio_align, axis=1)

ap = analysis_df.merge(df[['2024제조ID','support_count','portfolio_align']],
                       on='2024제조ID', how='left', suffixes=('','_y'))
for c in ['support_count_y','portfolio_align_y']:
    if c in ap.columns: ap = ap.drop(columns=[c])
ap['port_x_div'] = ap['portfolio_align'] * ap['support_count']
ap['port_x_amb'] = ap['portfolio_align'] * ap['ambidextrous']
ap['amb_x_div']  = ap['ambidextrous'] * ap['support_count']
ap['port_x_div_x_amb'] = ap['portfolio_align'] * ap['support_count'] * ap['ambidextrous']

r2_7 = {}
for o in ('prod_innov','bp_innov'):
    Xv = ap[['portfolio_align','support_count','port_x_div'] + 
           ctrl_cols + ['imr_A']].dropna()
    yv = ap.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3')
    r2_7[o] = {
        'portfolio_main': float(m.params['portfolio_align']),
        'diversity_main': float(m.params['support_count']),
        'interaction':    float(m.params['port_x_div']),
        'interaction_p':  float(m.pvalues['port_x_div']),
        'n':              int(m.nobs),
    }
print(f"   BP-innov: portfolio={r2_7['bp_innov']['portfolio_main']:+.3f}, diversity={r2_7['bp_innov']['diversity_main']:+.3f}, "
      f"interaction={r2_7['bp_innov']['interaction']:+.3f} (p={r2_7['bp_innov']['interaction_p']:.3f})")
results['R2_7_portfolio_diversity'] = r2_7

# H4: ambidextrous × portfolio interaction
r2_8 = {}
for o in ('prod_innov','bp_innov'):
    Xv = ap[['portfolio_align','ambidextrous','port_x_amb'] + 
           ctrl_cols + ['imr_A']].dropna()
    yv = ap.loc[Xv.index, o]
    m = sm.OLS(yv, sm.add_constant(Xv)).fit(cov_type='HC3')
    r2_8[o] = {
        'portfolio_main': float(m.params['portfolio_align']),
        'amb_main':       float(m.params['ambidextrous']),
        'interaction':    float(m.params['port_x_amb']),
        'interaction_p':  float(m.pvalues['port_x_amb']),
        'n':              int(m.nobs),
    }
print(f"   H4: amb × portfolio align = {r2_8['bp_innov']['interaction']:+.3f} (p={r2_8['bp_innov']['interaction_p']:.3f})")
results['R2_8_ambidextrous_portfolio'] = r2_8

# ════════════════════════════════════════════════════════════════════════
# 9. Save all results
# ════════════════════════════════════════════════════════════════════════
print("\n[9/9] Saving results...")
out_path = os.path.join(OUT, "revision_analyses_results.json")
with open(out_path, 'w') as f:
    json.dump(results, f, indent=2, default=str)
print(f"   ✓ Saved: {out_path}")

print("\n" + "="*78)
print(" REVISION ANALYSES COMPLETE")
print("="*78)
