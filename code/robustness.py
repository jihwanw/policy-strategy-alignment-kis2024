#!/usr/bin/env python3
"""Robustness checks for KIS 2024 analysis - produces Table 7 numbers"""
import pandas as pd, numpy as np, json, os, warnings
warnings.filterwarnings('ignore')
import statsmodels.api as sm
from statsmodels.discrete.discrete_model import Probit
from sklearn.preprocessing import StandardScaler
from scipy.stats import norm

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "KIS_2024_배포용(제조업).xlsx")
OUT = os.path.join(os.path.dirname(__file__), "..", "results")

def p(msg): print(msg, flush=True)

def build_dataset():
    df = pd.read_excel(DATA, sheet_name=0)
    df.columns = df.columns.str.strip()
    df['prod_innov'] = ((df['Q5_1']==1)|(df['Q5_2']==1)).astype(int)
    df['bp_innov'] = df[['Q9_1','Q9_2','Q9_3','Q9_4','Q9_5','Q9_6','Q9_7']].max(axis=1)
    
    ec = ['Q1K1_2','Q1K1_5','Q1K1_8']; xc = ['Q1K1_1','Q1K1_3','Q1K1_4','Q1K1_7']
    df['explore_score'] = df[ec].mean(axis=1)
    df['exploit_score'] = df[xc].mean(axis=1)
    em, xm = df['explore_score'].median(), df['exploit_score'].median()
    df['strategy'] = 'passive'
    df.loc[(df['explore_score']>=em)&(df['exploit_score']<xm),'strategy'] = 'exploration'
    df.loc[(df['explore_score']<em)&(df['exploit_score']>=xm),'strategy'] = 'exploitation'
    df.loc[(df['explore_score']>=em)&(df['exploit_score']>=xm),'strategy'] = 'ambidextrous'
    
    es = ['Q20_2','Q20_5','Q20_3']; xs = ['Q20_1','Q20_4','Q20_6','Q20_7']
    df['has_e'] = (df[es]>0).any(axis=1).astype(int)
    df['has_x'] = (df[xs]>0).any(axis=1).astype(int)
    df['has_any'] = ((df[es+xs]>0).any(axis=1)).astype(int)
    df['stype'] = 'none'
    df.loc[(df['has_e']==1)&(df['has_x']==0),'stype'] = 'exploration'
    df.loc[(df['has_e']==0)&(df['has_x']==1),'stype'] = 'exploitation'
    df.loc[(df['has_e']==1)&(df['has_x']==1),'stype'] = 'both'
    
    def align(r):
        if r['has_any']==0: return -1
        s,pt = r['strategy'],r['stype']
        if s=='exploration' and pt in ['exploration','both']: return 1
        elif s=='exploitation' and pt in ['exploitation','both']: return 1
        elif s=='ambidextrous' and pt=='both': return 1
        elif s=='passive': return float('nan')
        else: return 0
    df['alignment'] = df.apply(align, axis=1)
    
    # Continuous alignment score
    df['explore_support_score'] = df[es].mean(axis=1)
    df['exploit_support_score'] = df[xs].mean(axis=1)
    df['align_continuous'] = (df['explore_score'] * df['explore_support_score'] + 
                              df['exploit_score'] * df['exploit_support_score'])
    # Normalize
    ac = df.loc[df['has_any']==1, 'align_continuous']
    df['align_continuous_norm'] = (df['align_continuous'] - ac.mean()) / ac.std()
    
    uc = ['Q1K2_1','Q1K2_2','Q1K2_3','Q1K2_4','Q1K2_5','Q1K2_6','Q1K2_7','Q1K2_8']
    df['uncertainty'] = df[uc].mean(axis=1)
    df['high_uncertainty'] = (df['uncertainty'] >= df['uncertainty'].median()).astype(int)
    df['unc_tercile'] = pd.qcut(df['uncertainty'], 3, labels=[0,1,2]).astype(int)
    df['sme'] = (df['종사자규모']<=2).astype(int)
    df['rd_active'] = df['Q11_4']
    df['firm_age'] = 2024 - df['설립연도']
    df['metro'] = df['지역'].isin([1,2,9]).astype(int)
    top3 = df['업종'].value_counts().head(3).index.tolist()
    for i,ind in enumerate(top3): df[f'ind_{i+1}'] = (df['업종']==ind).astype(int)
    df['ind_support_rate'] = df.groupby('업종')['has_any'].transform('mean')
    
    # First stage + IMR
    fv = ['explore_score','exploit_score','sme','firm_age','ind_support_rate','metro']
    X1 = sm.add_constant(df[fv])
    probit = Probit(df['has_any'], X1).fit(disp=0)
    df['xb'] = probit.predict(X1, linear=True)
    df['imr'] = np.where(df['has_any']==1, norm.pdf(df['xb'])/norm.cdf(df['xb']),
                         -norm.pdf(df['xb'])/(1-norm.cdf(df['xb'])))
    
    analysis = df[df['alignment'].isin([0,1])].copy()
    return df, analysis

def run_lpm(data, align_var, outcome, controls):
    valid = data[[align_var]+controls+[outcome]].dropna()
    X = sm.add_constant(valid[controls+[align_var]])
    y = valid[outcome]
    ols = sm.OLS(y, X).fit(cov_type='HC3')
    return round(ols.params[align_var],3), round(ols.pvalues[align_var],3), len(valid)

def main():
    p("="*70)
    p("ROBUSTNESS CHECKS")
    p("="*70)
    
    df, analysis = build_dataset()
    controls = ['rd_active','firm_age','sme','imr','ind_1','ind_2','ind_3']
    results = {}
    
    # ── Baseline ──
    p("\n[1/5] Baseline...")
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(analysis, 'alignment', out, controls)
        p(f"   {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'baseline_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # ── Panel A: Alternative alignment definitions ──
    p("\n[2/5] Panel A: Alternative alignment...")
    
    # A1: Continuous alignment score
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(analysis, 'align_continuous_norm', out, controls)
        p(f"   Continuous / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'continuous_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # A2: Strict alignment (exclude ambidextrous)
    strict = analysis[analysis['strategy'].isin(['exploration','exploitation'])].copy()
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(strict, 'alignment', out, controls)
        p(f"   Strict / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'strict_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # ── Panel B: Alternative uncertainty thresholds ──
    p("\n[3/5] Panel B: Alternative uncertainty...")
    
    # B1: Tercile split (top vs bottom)
    top_terc = analysis[analysis['unc_tercile']==2]
    bot_terc = analysis[analysis['unc_tercile']==0]
    for label, sub in [('TopTerc', top_terc), ('BotTerc', bot_terc)]:
        for out in ['prod_innov','bp_innov']:
            c,pv,n = run_lpm(sub, 'alignment', out, controls)
            p(f"   {label} / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
            results[f'{label}_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # B2: Continuous uncertainty interaction
    analysis['align_x_unc'] = analysis['alignment'] * analysis['uncertainty']
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(analysis, 'align_x_unc', out, controls+['alignment','uncertainty'])
        p(f"   Continuous interaction / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'cont_interact_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # ── Panel C: Alternative estimation methods ──
    p("\n[4/5] Panel C: Alternative estimation...")
    
    # C1: Naive OLS (no IMR)
    controls_no_imr = [c for c in controls if c != 'imr']
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(analysis, 'alignment', out, controls_no_imr)
        p(f"   Naive OLS / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'naive_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # C2: Probit second stage
    for out in ['prod_innov','bp_innov']:
        valid = analysis[controls+['alignment',out]].dropna()
        X = sm.add_constant(valid[controls+['alignment']])
        y = valid[out]
        prob = Probit(y, X).fit(disp=0)
        me = prob.get_margeff()
        idx = list(X.columns).index('alignment') - 1  # margeff excludes const
        c = round(me.margeff[idx],3)
        pv = round(me.pvalues[idx],3)
        p(f"   Probit ME / {out}: coef={c:+.3f}, p={pv:.3f}, n={len(valid)}")
        results[f'probit_{out}'] = {'coef':c,'p':pv,'n':len(valid)}
    
    # ── Panel D: Sample restrictions ──
    p("\n[5/5] Panel D: Sample restrictions...")
    
    # D1: Firms > 50 employees (종사자규모 >= 2)
    large_only = analysis[analysis['sme']==0]
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(large_only, 'alignment', out, controls)
        p(f"   Large only / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'large_only_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # D2: Excluding firms with only one support type
    multi = analysis[(analysis['has_e']==1)&(analysis['has_x']==1)]
    for out in ['prod_innov','bp_innov']:
        c,pv,n = run_lpm(multi, 'alignment', out, controls)
        p(f"   Multi-support / {out}: coef={c:+.3f}, p={pv:.3f}, n={n}")
        results[f'multi_{out}'] = {'coef':c,'p':pv,'n':n}
    
    # Save
    with open(f"{OUT}/robustness_results.json",'w') as f:
        json.dump(results, f, indent=2)
    
    p(f"\n{'='*70}")
    p(f"✅ Robustness checks complete!")
    p(f"💾 Saved: {OUT}/robustness_results.json")

if __name__ == '__main__':
    main()
