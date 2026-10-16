#!/usr/bin/env python3
"""
Improved factor analysis with rotation. The unrotated PCA does not separate
the two scales well; standard practice is to use varimax rotation.
"""
import os, sys, json, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy import stats as sp_stats
from scipy import linalg
from sklearn.decomposition import PCA, FactorAnalysis

# Repository-relative paths (override with environment variables PSA_ROOT / KIS_2024_PATH).
# The KIS 2024 microdata file is NOT distributed with this repository; see data/README.md.
ROOT = os.environ.get("PSA_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.environ.get("KIS_2024_PATH", os.path.join(ROOT, "data", "KIS_2024_배포용(제조업).xlsx"))

df = pd.read_excel(DATA, sheet_name=0)
df.columns = df.columns.str.strip()

explore_items = ['Q1K1_2', 'Q1K1_5', 'Q1K1_8']
exploit_items = ['Q1K1_1', 'Q1K1_3', 'Q1K1_4', 'Q1K1_7']
all_items = explore_items + exploit_items
# Display labels transcribed from the KIS 2024 questionnaire 문1-1 (codebook 문1_01_x).
# (The dictionary used for the submitted Table 2 had Q1K1_5<->Q1K1_8 and Q1K1_4<->Q1K1_7 swapped;
#  the item sets and all loadings were unaffected. Corrected in the proof of TIS 103561.)
labels = {
    'Q1K1_2': 'new products',      # ② 완전히 새로운 상품의 출시에 초점을 둔 전략
    'Q1K1_5': 'diversification',   # ⑤ 상품의 종류를 다양화하는 전략
    'Q1K1_8': 'new customers',     # ⑧ 새로운 고객층을 확보하기 위한 전략
    'Q1K1_1': 'existing prod.',    # ① 기존 상품(제품 또는 서비스)의 개선에 초점을 둔 전략
    'Q1K1_3': 'price comp.',       # ③ 상품의 가격을 낮추기 위한 전략(가격경쟁력)
    'Q1K1_4': 'quality',           # ④ 상품의 품질을 높이기 위한 전략(품질경쟁력)
    'Q1K1_7': 'existing cust.',    # ⑦ 기존 고객층을 만족시키기 위한 전략
}

X = df[all_items].dropna().values
n, p = X.shape
X_std = (X - X.mean(0)) / X.std(0, ddof=0)
R = np.corrcoef(X_std.T)

print(f"Data: {n} firms × {p} items")
print(f"Correlation matrix:")
print(pd.DataFrame(R, index=all_items, columns=all_items).round(3))

# ─── Try EFA with Varimax rotation (factor_analyzer if available) ───
print("\n" + "=" * 60)
print("Method 1: PCA + Varimax rotation (manual)")
print("=" * 60)

def varimax(loadings, max_iter=1000, eps=1e-6):
    """Manual varimax rotation."""
    p, k = loadings.shape
    R = np.eye(k)
    L = loadings.copy()
    d_old = 0
    for it in range(max_iter):
        Lambda = L @ R
        u, s, vh = linalg.svd(L.T @ (Lambda**3 - (1.0/p) * Lambda @ np.diag(np.diag(Lambda.T @ Lambda))))
        R = u @ vh
        d = np.sum(s)
        if abs(d - d_old) < eps:
            break
        d_old = d
    return L @ R

pca = PCA(n_components=2)
pca.fit(X_std)
loadings_unrot = pca.components_.T * np.sqrt(pca.explained_variance_)
loadings_rot = varimax(loadings_unrot)

print("\nVarimax-rotated loadings:")
print(f"{'Item':<10} {'PC1':>10} {'PC2':>10} {'comm':>8}")
for i, item in enumerate(all_items):
    pc1 = loadings_rot[i, 0]
    pc2 = loadings_rot[i, 1]
    comm = pc1**2 + pc2**2
    flag = "EXPL" if item in explore_items else "EXPLOIT"
    print(f"{item:<10} {pc1:>+10.3f} {pc2:>+10.3f} {comm:>8.3f}  {flag}")

# ─── Method 2: Explicit two-factor MLE EFA (factor_analyzer package) ───
try:
    from factor_analyzer import FactorAnalyzer, calculate_kmo, calculate_bartlett_sphericity
    print("\n" + "=" * 60)
    print("Method 2: factor_analyzer EFA with Varimax + ML estimation")
    print("=" * 60)
    
    # KMO from factor_analyzer
    kmo_per_item, kmo_total = calculate_kmo(X_std)
    print(f"\nKMO total = {kmo_total:.3f}")
    print("KMO per item:")
    for item, k in zip(all_items, kmo_per_item):
        print(f"  {item}: {k:.3f}")
    
    # Bartlett
    chi2, p_val = calculate_bartlett_sphericity(X_std)
    print(f"\nBartlett χ² = {chi2:.1f}, p = {p_val:.6f}")
    
    # EFA with varimax rotation, ML
    fa = FactorAnalyzer(n_factors=2, rotation='varimax', method='ml')
    fa.fit(X_std)
    
    print(f"\nEigenvalues: {fa.get_eigenvalues()[0]}")
    print(f"\nLoadings (varimax + ML):")
    print(f"{'Item':<10} {'F1':>10} {'F2':>10} {'comm':>8}")
    for i, item in enumerate(all_items):
        f1 = fa.loadings_[i, 0]
        f2 = fa.loadings_[i, 1]
        comm = f1**2 + f2**2
        flag = "EXPL" if item in explore_items else "EXPLOIT"
        print(f"{item:<10} {f1:>+10.3f} {f2:>+10.3f} {comm:>8.3f}  {flag}")
    
    var_explained = fa.get_factor_variance()
    print(f"\nVariance explained:")
    print(f"  F1: {var_explained[1][0]*100:.1f}%")
    print(f"  F2: {var_explained[1][1]*100:.1f}%")
    print(f"  Total: {var_explained[2][1]*100:.1f}%")
    
    final_results = {
        'method': 'EFA varimax ML',
        'kmo': float(kmo_total),
        'bartlett_chi2': float(chi2),
        'bartlett_p': float(p_val),
        'eigenvalues': [float(e) for e in fa.get_eigenvalues()[0][:p]],
        'loadings_varimax': fa.loadings_.tolist(),
        'communalities': [float(np.sum(fa.loadings_[i]**2)) for i in range(p)],
        'var_explained_F1': float(var_explained[1][0]),
        'var_explained_F2': float(var_explained[1][1]),
        'var_explained_cumulative': float(var_explained[2][1]),
    }
    
    OUT = os.path.join(ROOT, "results", "pca_validation")
    with open(os.path.join(OUT, "efa_varimax_ml.json"), 'w') as f:
        json.dump(final_results, f, indent=2)
    print(f"\nSaved: {OUT}/efa_varimax_ml.json")
    
except ImportError as e:
    print(f"\nfactor_analyzer not installed: {e}")
    print("Install with: pip install factor_analyzer")
