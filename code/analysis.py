#!/usr/bin/env python3
"""
KIS 2024 Analysis: Policy-Strategy Alignment and Innovation
Produces all tables and figures for the paper from actual data.
"""
import pandas as pd, numpy as np, json, os, warnings
warnings.filterwarnings('ignore')
from scipy import stats as sp_stats
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Probit

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "KIS_2024_배포용(제조업).xlsx")
OUT = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(OUT, exist_ok=True)

def p(msg): print(msg, flush=True)

def main():
    p("=" * 70)
    p("KIS 2024 ANALYSIS: Policy-Strategy Alignment")
    p("=" * 70)

    # ── Load Data ──
    p("\n[1/8] Loading data...")
    df = pd.read_excel(DATA, sheet_name=0)
    df.columns = df.columns.str.strip()
    p(f"   N = {len(df)}, columns = {len(df.columns)}")

    # ── Dependent Variables ──
    p("\n[2/8] Constructing variables...")
    df['prod_innov'] = ((df['Q5_1'] == 1) | (df['Q5_2'] == 1)).astype(int)
    df['bp_innov'] = df[['Q9_1','Q9_2','Q9_3','Q9_4','Q9_5','Q9_6','Q9_7']].max(axis=1)

    # ── Strategy Classification ──
    explore_cols = ['Q1K1_2', 'Q1K1_5', 'Q1K1_8']
    exploit_cols = ['Q1K1_1', 'Q1K1_3', 'Q1K1_4', 'Q1K1_7']
    df['explore_score'] = df[explore_cols].mean(axis=1)
    df['exploit_score'] = df[exploit_cols].mean(axis=1)
    explore_med = df['explore_score'].median()
    exploit_med = df['exploit_score'].median()

    df['strategy'] = 'passive'
    df.loc[(df['explore_score'] >= explore_med) & (df['exploit_score'] < exploit_med), 'strategy'] = 'exploration'
    df.loc[(df['explore_score'] < explore_med) & (df['exploit_score'] >= exploit_med), 'strategy'] = 'exploitation'
    df.loc[(df['explore_score'] >= explore_med) & (df['exploit_score'] >= exploit_med), 'strategy'] = 'ambidextrous'

    p(f"   Strategy distribution:")
    p(f"   {df['strategy'].value_counts().to_dict()}")

    # ── Support Classification ──
    explore_support = ['Q20_2', 'Q20_5', 'Q20_3']
    exploit_support = ['Q20_1', 'Q20_4', 'Q20_6', 'Q20_7']
    df['has_explore_support'] = (df[explore_support] > 0).any(axis=1).astype(int)
    df['has_exploit_support'] = (df[exploit_support] > 0).any(axis=1).astype(int)
    df['has_any_support'] = ((df[explore_support + exploit_support] > 0).any(axis=1)).astype(int)

    df['support_type'] = 'none'
    df.loc[(df['has_explore_support'] == 1) & (df['has_exploit_support'] == 0), 'support_type'] = 'exploration'
    df.loc[(df['has_explore_support'] == 0) & (df['has_exploit_support'] == 1), 'support_type'] = 'exploitation'
    df.loc[(df['has_explore_support'] == 1) & (df['has_exploit_support'] == 1), 'support_type'] = 'both'

    p(f"   Support type distribution:")
    p(f"   {df['support_type'].value_counts().to_dict()}")

    # ── Alignment Variable ──
    def calc_alignment(row):
        if row['has_any_support'] == 0:
            return -1  # no support
        s, pt = row['strategy'], row['support_type']
        if s == 'exploration' and pt in ['exploration', 'both']:
            return 1
        elif s == 'exploitation' and pt in ['exploitation', 'both']:
            return 1
        elif s == 'ambidextrous' and pt == 'both':
            return 1
        elif s == 'passive':
            return np.nan  # exclude passive
        else:
            return 0  # misaligned

    df['alignment'] = df.apply(calc_alignment, axis=1)

    # ── Moderators & Controls ──
    uncertainty_cols = ['Q1K2_1','Q1K2_2','Q1K2_3','Q1K2_4','Q1K2_5','Q1K2_6','Q1K2_7','Q1K2_8']
    df['uncertainty'] = df[uncertainty_cols].mean(axis=1)
    df['high_uncertainty'] = (df['uncertainty'] >= df['uncertainty'].median()).astype(int)

    df['sme'] = (df['종사자규모'] <= 2).astype(int)  # 1,2 = SME
    df['rd_active'] = df['Q11_4']
    df['firm_age'] = 2024 - df['설립연도']
    df['metro'] = (df['지역'].isin([1, 2, 9])).astype(int)  # Seoul, Busan, Gyeonggi approx

    # Industry dummies (top 3)
    ind_counts = df['업종'].value_counts()
    top3_ind = ind_counts.head(3).index.tolist()
    for i, ind in enumerate(top3_ind):
        df[f'ind_{i+1}'] = (df['업종'] == ind).astype(int)

    # Industry support rate
    df['ind_support_rate'] = df.groupby('업종')['has_any_support'].transform('mean')

    # ── Cronbach's alpha for uncertainty ──
    from numpy import corrcoef
    unc_data = df[uncertainty_cols].dropna()
    k = len(uncertainty_cols)
    item_vars = unc_data.var(axis=0)
    total_var = unc_data.sum(axis=1).var()
    cronbach = (k / (k - 1)) * (1 - item_vars.sum() / total_var)
    p(f"   Cronbach's alpha (uncertainty): {cronbach:.3f}")

    # ── PCA for strategy ──
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler
    strat_cols = explore_cols + exploit_cols
    strat_data = df[strat_cols].dropna()
    pca = PCA(n_components=2)
    pca.fit(StandardScaler().fit_transform(strat_data))
    p(f"   PCA: PC1={pca.explained_variance_ratio_[0]:.3f}, PC2={pca.explained_variance_ratio_[1]:.3f}, cumulative={sum(pca.explained_variance_ratio_[:2]):.3f}")

    # ── Subsamples ──
    support_df = df[df['has_any_support'] == 1].copy()
    analysis_df = support_df[support_df['alignment'].isin([0, 1])].copy()
    p(f"\n   Full sample: {len(df)}")
    p(f"   Support subsample: {len(support_df)}")
    p(f"   Analysis sample (excl passive): {len(analysis_df)}")
    p(f"   Aligned: {(analysis_df['alignment']==1).sum()}, Misaligned: {(analysis_df['alignment']==0).sum()}")

    # ══════════════════════════════════════════════════════════════
    # TABLE: Strategy Distribution
    # ══════════════════════════════════════════════════════════════
    p("\n[3/8] Strategy distribution table...")
    strat_full = df['strategy'].value_counts()
    strat_support = support_df['strategy'].value_counts()
    strat_table = pd.DataFrame({
        'full_n': strat_full, 'full_pct': strat_full / len(df) * 100,
        'support_n': strat_support, 'support_pct': strat_support / len(support_df) * 100
    }).round(1)
    p(strat_table.to_string())

    # ══════════════════════════════════════════════════════════════
    # TABLE: Descriptive Statistics
    # ══════════════════════════════════════════════════════════════
    p("\n[4/8] Descriptive statistics...")
    aligned = analysis_df[analysis_df['alignment'] == 1]
    misaligned = analysis_df[analysis_df['alignment'] == 0]

    desc_vars = ['prod_innov', 'bp_innov', 'uncertainty', 'high_uncertainty',
                 'sme', 'rd_active', 'firm_age', 'metro']
    desc_results = []
    for v in desc_vars:
        desc_results.append({
            'var': v,
            'full_mean': df[v].mean(), 'full_sd': df[v].std(),
            'support_mean': support_df[v].mean(), 'support_sd': support_df[v].std(),
            'aligned_mean': aligned[v].mean() if v in ['prod_innov','bp_innov'] else np.nan,
            'misaligned_mean': misaligned[v].mean() if v in ['prod_innov','bp_innov'] else np.nan,
        })
    desc_df = pd.DataFrame(desc_results).round(3)
    p(desc_df.to_string())

    # ══════════════════════════════════════════════════════════════
    # TABLE: Correlation Matrix
    # ══════════════════════════════════════════════════════════════
    p("\n[5/8] Correlation matrix...")
    corr_vars = ['prod_innov','bp_innov','alignment','uncertainty','sme','rd_active','firm_age','metro']
    corr_df = analysis_df[corr_vars].corr().round(2)
    p(corr_df.to_string())

    # VIF
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    X_vif = analysis_df[['alignment','uncertainty','sme','rd_active','firm_age','metro']].dropna()
    X_vif = sm.add_constant(X_vif)
    vifs = [variance_inflation_factor(X_vif.values, i) for i in range(1, X_vif.shape[1])]
    p(f"   VIFs: {dict(zip(X_vif.columns[1:], [round(v,2) for v in vifs]))}")

    # ══════════════════════════════════════════════════════════════
    # FIRST STAGE: Probit Selection
    # ══════════════════════════════════════════════════════════════
    p("\n[6/8] First-stage Probit...")
    first_vars = ['explore_score', 'exploit_score', 'sme', 'firm_age', 'ind_support_rate', 'metro']
    X1 = sm.add_constant(df[first_vars].dropna())
    y1 = df.loc[X1.index, 'has_any_support']

    probit = Probit(y1, X1).fit(disp=0)
    p(probit.summary2().tables[1].to_string())
    p(f"   Pseudo R2: {probit.prsquared:.3f}")
    p(f"   N: {len(y1)}")

    # Compute IMR
    df['probit_xb'] = np.nan
    df.loc[X1.index, 'probit_xb'] = probit.predict(X1, linear=True)
    from scipy.stats import norm
    df['imr'] = np.where(
        df['has_any_support'] == 1,
        norm.pdf(df['probit_xb']) / norm.cdf(df['probit_xb']),
        -norm.pdf(df['probit_xb']) / (1 - norm.cdf(df['probit_xb']))
    )

    # Update analysis_df with IMR
    analysis_df = analysis_df.merge(df[['2024제조ID', 'imr']], on='2024제조ID', how='left', suffixes=('','_new'))
    if 'imr_new' in analysis_df.columns:
        analysis_df['imr'] = analysis_df['imr_new']
        analysis_df.drop(columns=['imr_new'], inplace=True)

    # Wald test for instrument
    wald_chi2 = (probit.params['metro'] / probit.bse['metro']) ** 2
    p(f"   Wald chi2 (metro): {wald_chi2:.1f}")

    # ══════════════════════════════════════════════════════════════
    # SECOND STAGE: Heckman LPM (H1)
    # ══════════════════════════════════════════════════════════════
    p("\n[7/8] Second-stage LPM (H1)...")
    second_vars = ['alignment', 'rd_active', 'firm_age', 'sme', 'imr', 'ind_1', 'ind_2', 'ind_3']
    
    for outcome in ['prod_innov', 'bp_innov']:
        valid = analysis_df[second_vars + [outcome]].dropna()
        X2 = sm.add_constant(valid[second_vars])
        y2 = valid[outcome]
        ols = sm.OLS(y2, X2).fit(cov_type='HC3')
        p(f"\n   --- {outcome} ---")
        p(ols.summary2().tables[1].to_string())
        p(f"   R2: {ols.rsquared:.3f}, N: {len(y2)}")

    # ══════════════════════════════════════════════════════════════
    # SUBGROUP ANALYSES (H2, H3)
    # ══════════════════════════════════════════════════════════════
    p("\n[8/8] Subgroup analyses (H2, H3)...")

    for mod_name, mod_var, groups in [
        ('H2: Uncertainty', 'high_uncertainty', [(0, 'Low'), (1, 'High')]),
        ('H3: Firm Size', 'sme', [(0, 'Large/Medium'), (1, 'SME')]),
    ]:
        p(f"\n   --- {mod_name} ---")
        for val, label in groups:
            sub = analysis_df[analysis_df[mod_var] == val]
            for outcome in ['prod_innov', 'bp_innov']:
                valid = sub[second_vars + [outcome]].dropna()
                if len(valid) < 30:
                    p(f"   {label} / {outcome}: too few obs ({len(valid)})")
                    continue
                X2 = sm.add_constant(valid[second_vars])
                y2 = valid[outcome]
                ols = sm.OLS(y2, X2).fit(cov_type='HC3')
                coef = ols.params['alignment']
                pval = ols.pvalues['alignment']
                ci = ols.conf_int().loc['alignment']
                sig = '***' if pval < 0.001 else '**' if pval < 0.01 else '*' if pval < 0.05 else 'n.s.'
                p(f"   {label:15s} {outcome:12s}: coef={coef:+.3f} ({sig}), p={pval:.3f}, CI=[{ci[0]:+.3f}, {ci[1]:+.3f}], n={len(valid)}")

    # ══════════════════════════════════════════════════════════════
    # SAVE ALL RESULTS
    # ══════════════════════════════════════════════════════════════
    results = {
        'n_full': len(df), 'n_support': len(support_df), 'n_analysis': len(analysis_df),
        'cronbach_alpha': round(cronbach, 3),
        'pca_pc1': round(pca.explained_variance_ratio_[0], 3),
        'pca_pc2': round(pca.explained_variance_ratio_[1], 3),
        'strategy_dist': df['strategy'].value_counts().to_dict(),
        'support_dist': df['support_type'].value_counts().to_dict(),
        'aligned_n': int((analysis_df['alignment']==1).sum()),
        'misaligned_n': int((analysis_df['alignment']==0).sum()),
        'wald_chi2_metro': round(wald_chi2, 1),
        'pseudo_r2': round(probit.prsquared, 3),
    }
    with open(f"{OUT}/kis_analysis_results.json", 'w') as f:
        json.dump(results, f, indent=2, default=str)

    p(f"\n{'='*70}")
    p(f"✅ Analysis complete! Results saved to {OUT}/kis_analysis_results.json")
    p(f"{'='*70}")

if __name__ == '__main__':
    main()
