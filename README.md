# Beyond additionality: How policy–strategy alignment shapes innovation outcomes: Evidence from Korean manufacturing firms

Replication code and archived results for the article published in *Technology in Society* (article 103561,
https://doi.org/10.1016/j.techsoc.2026.103561; accepted 19 September 2026). Single author: Jihwan Woo (Amazon Web Services, Seoul; ORCID 0000-0002-0424-0242).

The repository contains every script that produced the numbers, tables and figures in the article, the
machine-readable results those scripts wrote, the four published figure files, and a codebook-verified map of
every survey item the code uses. The licensed Korean Innovation Survey microdata are **not** redistributed.

## Data (licensed; not redistributed)

The analysis uses the 2024 Korean Innovation Survey (KIS), manufacturing sector, public-use microdata file
`KIS_2024_배포용(제조업).xlsx` (sheet 1: microdata, 4,595 firms; sheet 2: codebook), provided by the Science and
Technology Policy Institute (STEPI; national approved statistic no. 395001) on request and approval
(https://www.stepi.re.kr). Place the file at `data/KIS_2024_배포용(제조업).xlsx` or set the environment variable
`KIS_2024_PATH`. No microdata, processed firm-level data, or questionnaire PDF are included here; the item map in
`data/item_map_2024.json` transcribes the codebook rows and questionnaire wording of every variable used.

The macro series used only for descriptive calibration (Section 3.5 / Appendix C) come from the Bank of Korea
ECOS open API (CPI total index 901Y010 item 00; KRW/USD reference rate 731Y004 item 0000001). `revision_analyses.py`
fetches them when `ECOS_API_KEY` is set and otherwise uses the archived 2021–2023 statistics stored in
`results/revision_analyses/revision_analyses_results.json`, so the published numbers reproduce offline.

## Pipeline (run from the repository root; Python ≥ 3.10 with pandas, numpy, scipy, statsmodels, scikit-learn, matplotlib, openpyxl)

| Step | Script | Writes | Article content |
|---|---|---|---|
| 1 | `code/revision02_required_analyses.py` | `results/revision02_required_analyses.json`, `results/REQUIRED_ANALYSIS_RESULTS.md` | sample flow (Tables 3–4), baseline vs preferred Heckman estimates (Tables 6–7), price-item sensitivity (Table 9 / B.2), PSM with comparison-firm reuse (Section 5.10, Table B.3, data for Fig. 4), macro rescaling check (Appendix C) |
| 2 | `code/revision02_inference_upgrades.py` | `results/revision02_inference_upgrades.json` | bootstrap SE of the two-stage estimator and leave-one-out industry support rate (Section 5.1 inference checks); unified-model covariance for Fig. 2 |
| 3 | `code/revision_analyses.py` | `results/revision_analyses/revision_analyses_results.json` | alternative selection equations (Table 8, Table E.1), tax-incentive reclassification (Table B.1), unified interaction model (Table 11), quadratic ambidextrous model (Table 12), portfolio analyses (Table 13, Section 5.11), IV first stage (Table B.4), Oster δ* (Table B.5) |
| 4 | `code/pca_validation.py` | `results/pca_validation/pca_validation.json` | PCA (varimax), KMO/Bartlett, Cronbach's α and the semopy CFA of the strategy items (Table 2, Section 3.3, Appendix D); see the note on the archived file below |
| 4b | `code/efa_validation.py` | `results/pca_validation/efa_varimax_ml.json` | maximum-likelihood EFA cross-check (needs the `factor_analyzer` package); its output was not archived and no statistic in the article is taken from it |
| 5 | `code/first_stage_validation.py` | `results/first_stage_validation/first_stage_coefs.json` | first-stage Wald statistics quoted in Section 4.1 |
| 6 | `code/generate_revision02_figure3.py`, `code/generate_revision02_figures4_6.py` | `figures/*.pdf` | Fig. 1 (`figure3_interactions`), Fig. 2 (`figure4_marginal_effects`), Fig. 3 (`figure5_ambidextrous_ushape`), Fig. 4 (`figure6_psm_balance`) — published numbering in parentheses differs from the historical file names |
| 7 | `code/make_fig4_relabelled.py` | `figures/Fig4_psm_balance_relabelled.pdf/.png` | Fig. 4 with the six corrected axis labels supplied at proof stage (plot area pixel-identical to the accepted figure; see `figures/Fig4_relabelled_record.json`) |
| 8 | `code/sensitivity_drop4_controls.py` | `results/sensitivity_drop4_controls.json` | internal sensitivity check: the robustness battery with the four relabelled controls removed (not in the article; see below) |
| – | `code/analysis.py`, `code/robustness.py` | `results/kis_analysis_results.json`, `results/robustness_results.json` | original-submission scripts for the baseline four-control specification and the alternative alignment operationalisations (Table 10) |

`results/tax_uptake_correlations_sec33_20261016.json` holds the descriptive correlations quoted in Section 3.3
(tax-incentive uptake = Q20_1 > 0 against Q11_4 and Q5_1 on the full sample, N = 4,595).

A reproduction check is simply: run steps 1–5 in place and inspect `git status` / `git diff` — every result file
is committed, so any numerical change is visible. All stochastic steps use `numpy.random.seed(42)`.
`code/compare_json.py archived.json fresh.json` compares two result files numerically.

**Verification on 2026-10-16** (macOS; Python 3.13.7, pandas 2.2.3, numpy 2.4.1, scipy 1.17.0, statsmodels 0.14.6, scikit-learn 1.8.0, matplotlib 3.10.8, semopy 2.3.11) against the
archived files: steps 1, 2 and 8 reproduce byte-for-byte; step 3 reproduces all 134 numeric values exactly (the only change
is a corrected text label for the ECOS series codes); step 5 reproduces to ~1e-14; the four published figures regenerate
pixel-identically. Step 4 reproduces every statistic exactly (KMO, Bartlett, eigenvalues, unrotated loadings, α, CFA
χ²/df/CFI/TLI/RMSEA/AGFI) except the varimax-rotated loadings: the archived rotation (May 2026) had not fully converged,
and the fully converged statsmodels rotation differs by < 0.001 per loading, which moves two cells of Table 2 at the second
decimal (Q1K1_1 on PC1: 0.01 → 0.00; Q1K1_4 on PC1: 0.12 → 0.11) and nothing else. The archived file is kept as the record
of the published table; the fresh output is stored as `results/pca_validation/pca_validation_rerun_20261016.json`.
The rotation step and the CFA χ²/df/AGFI outputs had been lost from `pca_validation.py` after the archived file was written
and were restored on 2026-10-16; a placeholder fallback for the CFA indices (used only when semopy is missing) was removed.
Details: `docs/REPRODUCTION_LOG.md`. The survey-item audit (`survey_item_audit.py --strict`) passes on this repository.

## Variables

Code identifiers are the historical names used when the estimates were produced and are kept unchanged so that
the archived results reproduce byte-for-byte; **the meaning of each identifier is defined by the KIS item(s) it is
built from**, listed below and in `data/item_map_2024.json` (codebook row + questionnaire wording for every item).

| Code name | Label in the article | KIS items | Construction |
|---|---|---|---|
| `prod_innov` | Product innovation | Q5_1, Q5_2 | 1 if either item == 1 |
| `bp_innov` | Business-process (BP) innovation | Q9_1, Q9_2, Q9_3, Q9_4, Q9_5, Q9_6, Q9_7 | 1 if any item == 1 (row max) |
| `explore_score` | Exploration score | Q1K1_2, Q1K1_5, Q1K1_8 | row mean (0-5) |
| `exploit_score` | Exploitation score | Q1K1_1, Q1K1_3, Q1K1_4, Q1K1_7 | row mean (0-5) |
| `has_explore_support` | Exploration-oriented support (grants/R&D subsidies, technology support, financial guarantees) | Q20_2, Q20_5, Q20_3 | 1 if any item > 0 |
| `has_exploit_support` | Exploitation-oriented support (tax incentives, workforce training, certification, procurement) | Q20_1, Q20_4, Q20_6, Q20_7 | 1 if any item > 0 |
| `uncertainty` | Micro-uncertainty index (Cronbach alpha 0.797) | Q1K2_1, Q1K2_2, Q1K2_3, Q1K2_4, Q1K2_5, Q1K2_6, Q1K2_7, Q1K2_8 | row mean (0-5) |
| `rd_active` | R&D-active status | Q11_4 | as provided (1/0) |
| `rnd_personnel` | Ongoing-innovation-activity indicator (label corrected in proof; earlier drafts said 'R&D-personnel indicator') | Q11_2 | as provided (1/0) |
| `continuous_rd` | Abandoned-innovation-activity indicator (label corrected in proof; earlier drafts said 'continuous-R&D dummy') | Q11_3 | as provided (1/0) |
| `external_rd` | Collaborative R&D / external-R&D collaboration | Q11_5 | as provided (1/0) |
| `workforce_breadth` | Regulation-impact index (label corrected in proof; earlier drafts said 'workforce-breadth index') | Q21_1, Q21_2, Q21_3, Q21_4, Q21_5, Q21_6, Q21_7, Q21_8, Q21_9, Q21_10, Q21_11 | row mean (0-5) |
| `training_intensity` | Climate-exposure index (label corrected in proof; earlier drafts said 'training-intensity index') | Q22_1, Q22_2, Q22_3, Q22_4 | row mean (0-5) |
| `firm_age` | Firm age (years since founding) | 설립연도 | 2024 - 설립연도 |
| `log_employees` | Log(employee size class + 1) | 종사자규모 | log(종사자규모 size class + 1); classes 1-5 |
| `sme` | SME (<100 employees) | 종사자규모 | 1 if size class <= 2 (fewer than 100 employees) |
| `legal_corp` | Large-enterprise indicator (label corrected in proof; earlier drafts said 'legal-form / corporation indicator') | 법정유형 | 1 if 법정유형 == 1 (대기업) |
| `metro` | Metropolitan region (Seoul, Busan, or Gyeonggi) | 지역 | 1 if 지역 in {1 서울, 2 부산, 9 경기} |
| `ind_support_rate` | Industry support rate (exclusion restriction) | 업종, Q20_1, Q20_2, Q20_3, Q20_4, Q20_5, Q20_6, Q20_7 | share of firms in the same 업종 (KSIC 2-digit) with any Q20 item > 0 |

### Survey items (transcribed from the official 2024 questionnaire; codebook response values)

| Variable | Questionnaire item | Item text (official 2024 questionnaire) | Response values (codebook) |
|---|---|---|---|
| Q1K1_1 | 문1-1 ① | 귀사의 기존 상품(제품 또는 서비스)의 개선에 초점을 둔 전략 | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_2 | 문1-1 ② | 완전히 새로운 상품의 출시에 초점을 둔 전략 | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_3 | 문1-1 ③ | 상품의 가격을 낮추기 위한 전략(가격경쟁력) | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_4 | 문1-1 ④ | 상품의 품질을 높이기 위한 전략(품질경쟁력) | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_5 | 문1-1 ⑤ | 상품의 종류를 다양화하는 전략 | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_7 | 문1-1 ⑦ | 기존 고객층을 만족시키기 위한 전략 **(codebook copy error; questionnaire wording used)** | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K1_8 | 문1-1 ⑧ | 새로운 고객층을 확보하기 위한 전략 | 0. 활용안함 (해당없음); 1. 매우낮음; 2. 낮음 … |
| Q1K2_1 | 문1-2 ① | 상품(제품 또는 서비스)이 빠르게 구식이 되어버림 **(codebook copy error; questionnaire wording used)** | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_2 | 문1-2 ② | 미래 기술 발전을 예측하기 어려움 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_3 | 문1-2 ③ | 경쟁사 상품들이 귀사의 상품들을 쉽게 대체함 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_4 | 문1-2 ④ | 새로운 경쟁사의 진입이 귀사의 시장 지위를 위협함 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_5 | 문1-2 ⑤ | 경쟁사의 행동을 예측하기 어려움 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_6 | 문1-2 ⑥ | 수요의 변화를 예측하기 어려움 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_7 | 문1-2 ⑦ | 해외 경쟁사들과의 경쟁이 치열함 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q1K2_8 | 문1-2 ⑧ | 가격 인상이 고객의 손실을 초래함 | 0. 해당없음; 1. 매우낮음; 2. 낮음 … |
| Q5_1 | 문5 ① | (제품혁신) 귀사의 기존 제품 대비 새롭거나 획기적으로 개선된 제품 | 1. 예; 0. 아니오 |
| Q5_2 | 문5 ② | (서비스혁신) 귀사의 기존 서비스 대비 새롭거나 획기적으로 개선된 서비스 | 1. 예; 0. 아니오 |
| Q9_1 | 문9 ① | 상품 생산 및 개발 또는 서비스 제공 방법 | 1. 예; 0. 아니오 |
| Q9_2 | 문9 ② | 물류 및 배송 또는 유통 방법 | 1. 예; 0. 아니오 |
| Q9_3 | 문9 ③ | 정보처리 또는 통신 방법 | 1. 예; 0. 아니오 |
| Q9_4 | 문9 ④ | 회계 또는 기타 행정 업무 방법 | 1. 예; 0. 아니오 |
| Q9_5 | 문9 ⑤ | 절차 또는 대외 관계 구축을 위한 비즈니스 관행 | 1. 예; 0. 아니오 |
| Q9_6 | 문9 ⑥ | 업무 분장 및 의사 결정 또는 인적 자원 관리의 구성 방법 | 1. 예; 0. 아니오 |
| Q9_7 | 문9 ⑦ | 판촉(프로모션), 포장(패키징), 가격, 상품 배치 또는 애프터서비스(A/S)를 위한 마케팅 방법 | 1. 예; 0. 아니오 |
| Q11_2 | 문11 ② | 2023년 말 기준, 계속 진행 중이었던 혁신활동 | 1. 예; 0. 아니오 |
| Q11_3 | 문11 ③ | 중도포기 또는 중단된 혁신활동 | 1. 예; 0. 아니오 |
| Q11_4 | 문11 ④ | 귀사 내부에서 전체를 독자적으로 자체수행한 연구개발(R&D) 활동 | 1. 예; 0. 아니오 |
| Q11_5 | 문11 ⑤ | 귀사와 타 기업 또는 타 기관이 계약을 통해 공동으로 협력하여 수행한 연구개발(R&D) 활동 | 1. 예; 0. 아니오 |
| Q20_1 | 문20 ① | 조세지원: 연구･인력개발 및 산업기술 관련 세액공제 또는 감면 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_2 | 문20 ② | 자금지원: 보조금 지원, 국가연구개발사업 참여 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_3 | 문20 ③ | 금융지원: 투･융자, 보증, 기술금융 지원, 보증 연계 기술평가, 연구개발 보증 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_4 | 문20 ④ | 인력지원: 인력지원, 채용지원, 고용추천, 파견, 인력양성, 초빙, 기술인력 지원센터 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_5 | 문20 ⑤ | 기술지원: 기술개발, 기술사업화/이전, 특허 전략, 인프라 구축/활용 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_6 | 문20 ⑥ | 인증지원: 기업인증, 기술/성능인증, 시상 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q20_7 | 문20 ⑦ | 구매지원: 공공구매, 우선구매 추천, 우수상품 지정 등 | 0. 활용안함; 1. 매우낮음; 2. 낮음 … |
| Q21_1 | 문21 ① | 독점 규제에 의한 경쟁 제한 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_2 | 문21 ② | 가격 제한 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_3 | 문21 ③ | 공공재화/서비스 민간 진입 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_4 | 문21 ④ | 중소기업 적합업종 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_5 | 문21 ⑤ | 금융 시장 규제와 은산분리 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_6 | 문21 ⑥ | 환경상의 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_7 | 문21 ⑦ | 산업안전 및 보건 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_8 | 문21 ⑧ | 소비자안전 및 위생 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_9 | 문21 ⑨ | 근로(고용/노동) 기준과 규제 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_10 | 문21 ⑩ | 창업 조건 관련 규정 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q21_11 | 문21 ⑪ | 특허, 상표권 등 지적재산(IP) 보호 | 0. 해당없음; 1. 매우저해; 2. 다소저해 … |
| Q22_1 | 문22 ① | 기후변화와 관련된 정부 정책 또는 대책 | 0. 영향받지않음; 1. 매우낮음; 2. 낮음 … |
| Q22_2 | 문22 ② | 기후변화 완화 또는 적응에 도움이 되는 상품(예: 저탄소 상품)에 대한 고객 수요 증가 | 0. 영향받지않음; 1. 매우낮음; 2. 낮음 … |
| Q22_3 | 문22 ③ | 기후변화에 따른 비용 또는 투입 요소 가격 증가 (예: 보험료 인상, 물 가격 인상, 공정 또는 시설/시설의 개선/개조) | 0. 영향받지않음; 1. 매우낮음; 2. 낮음 … |
| Q22_4 | 문22 ④ | 기상이변의 영향 (예: 기상재해/교란) | 0. 영향받지않음; 1. 매우낮음; 2. 낮음 … |

### Register variables

| Register variable | Codebook description | Values |
|---|---|---|
| 업종 | BR기업체_산업분류코드(중) | 10. 식료품 제조업; 11. 음료 제조업; 13. 섬유제품 제조업; 의복제외; 14. 의복, 의복액세서리 및 모피제품 제조업; 15. 가죽, 가방 및 신발 제조업; 16. 목재 및 나무제품 제조업;가구제외 … |
| 종사자규모 | 종사자규모코드(2023년 응답) | 1. 10~49인; 2. 50~99인; 3. 100~299인; 4. 300~499인; 5. 500인 이상 |
| 설립연도 | 설립연도 | — |
| 법정유형 | 기업구분코드(SBR 기준) | 1. 대기업; 2. 중기업; 3. 소기업 |
| 지역 | 지역(SBR 기준) | 1.서울; 2.부산; 3.대구; 4.인천; 5.광주; 6.대전 … |

## Label corrections made at proof stage

Four control variables, three register-based variables and four Table 2 item labels were described with the wrong
words in the submitted and accepted manuscript; the variables, estimation and every reported number were exactly as
computed, and the labels were corrected in the proofs (October 2026). The record, with the sensitivity of the
robustness battery to dropping the four relabelled controls, is in [`docs/LABEL_CORRECTIONS.md`](docs/LABEL_CORRECTIONS.md).

## Releases and archive

This repository is private until the article is published online; a tagged release and a Zenodo DOI will be
created at that point.

## Licence

Code: MIT (see `LICENSE`). Results files are released under the same terms. The KIS microdata and questionnaire
remain the property of STEPI / Gallup Korea and are not part of this repository.
