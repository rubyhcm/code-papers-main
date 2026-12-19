# Research Questions — Log Anomaly Detection Benchmarking

> **Purpose:** Define research questions (RQs) and improvement proposal (ND4) that guide experimental design.  
> **Date:** 2026-12-17  
> **Status:** Draft v1

---

## 1. Overview

This thesis evaluates three representative log anomaly detection methods across the evolution from classical ML to LLMs:

1. **LightAD** (Yu et al., ICSE 2024) — Supervised classical ML baseline (KNN k=1, Decision Tree, SLFN on event-count vectors; plus token-set Jaccard `semantics_match` on BGL)
2. **LogFormer** (2024) — Transformer baseline (self-attention)
3. **LogRAG** (2024) — LLM+RAG baseline (Mistral-7B + GPT-4o-mini)

We address **4 research questions (RQ1-RQ4)** about accuracy, efficiency, cost, and robustness, plus **1 improvement proposal (ND4)** to enhance RAG retrieval quality.

---

## 2. Research Questions

### RQ1: Accuracy Trade-offs

**Question:**  
*How do the three methods compare in terms of detection accuracy (Precision, Recall, F1) across different datasets and anomaly types?*

**Motivation:**
- Classical ML (LightAD) is fast but ignores sequence order
- Transformers (LogFormer) capture long-range dependencies but require GPU
- LLMs (LogRAG) leverage semantic understanding but are expensive

**Hypothesis:**
- **H1a:** LogFormer achieves highest F1 on HDFS (block-level, sequential patterns)
- **H1b:** LogRAG-GPT achieves highest Precision on BGL (complex anomalies)
- **H1c:** LightAD achieves competitive F1 on simple anomalies (< 5% gap vs. LogFormer)

**Experimental Design:**
- **Datasets:** HDFS (575K blocks, 2.93% anomaly), BGL (86K windows, 6.34% anomaly)
- **Metrics:** Precision, Recall, F1, PR-AUC (when scores available)
- **Splits:** HDFS 80/10/10 stratified by `BlockId`; BGL 70/15/15 chronological + 20s/10s sliding windows (train/val/test)
- **Seeds:** 5 runs per config (seeds: 42, 123, 456, 789, 2024)
- **Statistical Test:** Mann-Whitney U + Holm correction + Vargha-Delaney A12 effect size

**Mapping to Experiments (Completed Official 5-Seed Baseline Runs = 85 runs / 170 val+test dirs):**
| Config | Dataset | Method | Variants / LLM Backbone | Seeds | Total Runs |
|--------|---------|--------|-------------------------|-------|------------|
| C1 | HDFS | LightAD | `knn`, `dt` (D2 main), `slfn` | 5 | 15 |
| C2 | HDFS | LogFormer | `adapter` (BGL→HDFS), `scratch` | 5 | 10 |
| C3 | HDFS | LogRAG | `deepsvdd_only`, `mistral` (4-bit), `gpt` (`gpt-4o-mini`) | 5 | 15 |
| C4 | BGL | LightAD | `knn`, `dt`, `slfn`, `semantics_match` (D2 main) | 5 | 20 |
| C5 | BGL | LogFormer | `adapter` (HDFS→BGL), `scratch` | 5 | 10 |
| C6 | BGL | LogRAG | `deepsvdd_only`, `mistral` (4-bit), `gpt` (`gpt-4o-mini`) | 5 | 15 |
| **Total** | | | | | **85 baseline runs** |

**Acceptance Criteria:**
- ✅ All 85 baseline runs completed without errors (`runs/{lightad,logformer,lograg}/`, 170 val+test folders)
- ✅ Transparent comparison vs original papers (`experiments/deviations_log.md`): LightAD HDFS `dt` **0.9996** (paper 0.9990), BGL `semantics_match` **0.9665** (paper 0.9802); LogFormer HDFS **0.8984/0.9033**, BGL **0.8270/0.8825** (public `model.py` omits Log-Attention F1); LogRAG BGL `mistral` **0.8260** / `gpt` **0.3469**
- ✅ Non-parametric Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$ reported for pairwise comparisons
- ✅ Effect size $A_{12}$ reported (small: 0.56–0.64, medium: 0.64–0.71, large: >0.71)

---

### RQ2: Efficiency Trade-offs

**Question:**  
*What are the training time, inference latency, and hardware requirements of each method?*

**Motivation:**
- Production deployment requires real-time inference (< 1s/block)
- Edge devices have limited GPU memory (< 8GB VRAM)
- Cloud costs scale with latency and throughput

**Hypothesis:**
- **H2a:** LightAD trains in < 10 seconds (HDFS train set)
- **H2b:** LogFormer inference is 10-50× slower than LightAD
- **H2c:** LogRAG-Mistral is 100-500× slower than LogFormer
- **H2d:** LogRAG-GPT has 5-10s latency per sample (API round-trip)

**Metrics:**
- **Training time:** Wall-clock seconds for model.fit() on train set
- **Inference latency:** 
  - Warmup: 5 samples (excluded)
  - Measured: 100 samples (mean, P95, P99)
- **Throughput:** Samples/second on test set
- **Hardware:**
  - Peak VRAM (MB) — polled every 0.1s via `pynvml`
  - Peak RAM (MB) — polled every 0.1s via `psutil`

**Experimental Design:**
- Same 30 runs as RQ1
- Profiling via `common/profiler.py`:
  - Warmup phase: 5 samples
  - Measurement phase: 100 samples
  - Thread polling: 0.1s interval
- Hardware: Kaggle 2× Tesla T4 (14.6 GB VRAM each), 31 GB RAM

**Acceptance Criteria:**
- ✅ Training time recorded for all methods
- ✅ Latency mean ± std reported
- ✅ Peak VRAM < 15 GB (fits on single T4)
- ✅ Throughput > 10 samples/sec for LightAD/LogFormer (real-time feasible)

---

### RQ3: Cost Trade-offs

**Question:**  
*What are the monetary costs of LLM-based methods (API calls, inference compute) compared to traditional approaches?*

**Motivation:**
- GPT-4o-mini costs $0.15/1M input tokens, $0.60/1M output tokens
- Mistral-7B-4bit is free (local) but requires GPU rental
- Production deployment needs cost projection (1M samples/month)

**Hypothesis:**
- **H3a:** Naive per-window GPT-4o-mini calls would be costly ($86–$258 on 86K windows), whereas LogRAG's **unique-template caching** dramatically reduces real API cost to < $1 for the entire benchmark
- **H3b:** Mistral-7B-4bit costs $0 API and runs within < 8 GB VRAM on Kaggle free-tier Tesla T4
- **H3c:** LightAD/LogFormer have $0 API cost and negligible compute cost on Kaggle free tier

**Metrics:**
- **API Cost (GPT-4o-mini):**
  - Prompt tokens, Completion tokens (from OpenAI response)
  - Cost = `(prompt_tokens × $0.15 + completion_tokens × $0.60) / 1,000,000`
- **GPU Rental Cost (Mistral):**
  - Inference time × GPU hourly rate
  - Kaggle: Free 30h/week (T4 $0.50/h equivalent)
- **Total Cost:** Summed across all runs

**Experimental Design:**
- Track costs via `common/pricing.py`
- Log every API call to `runs/.../cost.json`:
  ```json
  {
    "api_prompt_tokens": 1234,
    "api_completion_tokens": 56,
    "api_calls": 100,
    "api_cost_usd": 0.1234,
    "gpu_hours": 0.5,
    "gpu_cost_usd": 0.25
  }
  ```

**Acceptance Criteria:**
- ✅ All API calls logged with token counts
- ✅ Total cost < $300 (budget constraint)
- ✅ Cost breakdown by method reported in Chapter 4

---

### RQ4: Robustness to Template Drift

**Question:**  
*How robust are the methods to evolving log templates (concept drift) when new software versions introduce unseen templates?*

**Motivation:**
- Production systems evolve: new log statements added, old ones removed
- Training data may not cover all templates in deployment
- Need methods that generalize to unseen templates

**Hypothesis:**
- **H4a:** LightAD count-vector variants (`knn`/`dt`/`slfn`) degrade sharply on unseen Drain templates (> 30% F1 drop on chronological BGL), whereas token-set `semantics_match` retains high F1 via lexical overlap
- **H4b:** LogFormer generalizes better (< 5% F1 drop)
- **H4c:** LogRAG-GPT handles unseen templates best (semantic understanding)

**Experimental Design:**
- **Ablation:** Remove 10% rarest templates from training data
- **Evaluation:** Measure F1 on test samples containing removed templates
- **Comparison:** Full training vs. ablated training

**Metrics:**
- F1 on "seen templates" (templates in training)
- F1 on "unseen templates" (templates only in test)
- F1 degradation = `(F1_full - F1_ablated) / F1_full`

**Acceptance Criteria:**
- ✅ Ablation runs complete (5 seeds × 2 datasets × 3 methods = 30 runs)
- ✅ F1 degradation < 10% for LogFormer/LogRAG (acceptable)
- ✅ Identify which method is most robust

**Note:** RQ4 may be deferred to Month 4 if timeline is tight. Priority: RQ1-RQ3 first.

---

## 3. Improvement Proposal (ND4)

### ND4: LogRAG-TG (Template-Guided Retrieval)

**Problem:**  
Current LogRAG retrieves top-K similar templates via cosine similarity on **full training set** → noisy context (irrelevant templates confuse LLM).

**Example:**
- Test sequence: `[T5, T12, T18]`
- Current retrieval: Top-5 by cosine → `[T12, T99, T3, T45, T18]` (T99, T3, T45 never co-occur with T5/T12/T18 in training)
- LLM sees irrelevant context → lower precision

**Proposed Solution:**  
**Template-Guided Retrieval** filters candidates by **co-occurrence** before computing cosine similarity.

**Approach:**
1. **Pre-compute co-occurrence matrix** on training data:
   ```python
   cooccur[i, j] = count(template_i and template_j in same window)
   ```
2. **Filter retrieval candidates:**
   - For test sequence `[T5, T12, T18]`
   - Candidates = templates that co-occur with ANY of `{T5, T12, T18}` in training
   - Search space: Full set (e.g., 1820 templates) → Filtered (e.g., 200 templates)
3. **Retrieve top-K** from filtered candidates (cosine similarity)
4. **Augment LLM prompt** with retrieved context

**Expected Benefits:**
- **Higher retrieval precision** (fewer irrelevant templates)
- **Faster retrieval** (smaller search space)
- **Lower LLM cost** (shorter context → fewer input tokens)
- **Higher F1** (better context → better predictions)

**Experimental Design:**
- **Baseline:** LogRAG (cosine on full training set)
- **Proposed:** LogRAG-TG (cosine on co-occurrence-filtered candidates)
- **Configs:**
  - C7: BGL + LogRAG-TG + Mistral-7B-4bit (5 seeds)
  - C8: BGL + LogRAG-TG + GPT-4o-mini (5 seeds)
- **Total:** 10 additional runs

**Metrics:**
- **Retrieval quality:**
  - Precision@K: `|relevant ∩ retrieved| / K`
  - Search space reduction: `(original_size - filtered_size) / original_size`
- **Detection accuracy:** F1, Precision, Recall
- **Cost:** API tokens, inference time

**Acceptance Criteria:**
- ✅ LogRAG-TG retrieval precision > LogRAG baseline
- ✅ Search space reduction > 50%
- ✅ F1 improvement > 2% (statistically significant)
- ✅ API cost reduction > 10% (fewer input tokens)

**Output:**
- `lograg_tg/cooccurrence.py` — Co-occurrence matrix builder
- `lograg_tg/template_filter.py` — Retrieval filter
- `runners/run_lograg_tg.py` — Wrapper script
- `notebooks/kaggle/03_lograg_tg.ipynb` — Kaggle notebook
- `experiments/nd4_ablation.md` — Ablation study report

---

## 4. Mapping RQs to Experiments

| RQ | Focus | Methods | Datasets | Metrics | Runs |
|----|-------|---------|----------|---------|------|
| **RQ1** | Accuracy | LightAD (35), LogFormer (20), LogRAG (30) | HDFS, BGL | P/R/F1, PR-AUC, FPR | **85** (✅ done) |
| **RQ2** | Efficiency | LightAD, LogFormer, LogRAG | HDFS, BGL | Latency, VRAM/RAM, Throughput | **85** (same runs, ✅ done) |
| **RQ3** | Cost | LogRAG (Mistral 4-bit, GPT-4o-mini) | HDFS, BGL | API tokens/USD, GPU hours | **30** (subset, ✅ done) |
| **RQ4** | Drift & Error Analysis | Drain vs `semantics_match`, FP/FN + rubric ($\kappa$) | HDFS, BGL | Unseen-template F1, rubric scores | Ablation ✅ + manual rubric 🔄 |
| **ND4** | Improvement | LogRAG-TG vs LogRAG (Mistral & GPT) | BGL (+HDFS) | F1, Contextual Rel@K, Diag P@K, Cost | **10–20** (🔄 Month 4) |

**Total Runs:**
- **Baselines (RQ1–RQ3 + parsing/transfer/Stage-1 ablations):** **85 official runs** (170 val+test artifact folders — ✅ completed)
- **ND4 (LogRAG-TG):** 10–20 runs (2 LLM backbones × 5 seeds — pending Month 4)
- **Grand Total:** **95–105 official runs**

---

## 5. Threats to Validity

### 5.1 Internal Validity

**Threat:** Implementation bugs in wrappers  
**Mitigation:**
- Smoke tests on validation set before full experiments
- Compare our results with reported paper results (±3% tolerance)
- Code review + unit tests for `common/` library

**Threat:** Data leakage (test samples in RAG knowledge base)  
**Mitigation:**
- RAG KB built from training set ONLY
- Log every test access to `runs/test_access.log`
- Verify chronological split (no time overlap)

---

### 5.2 External Validity

**Threat:** Results limited to HDFS/BGL (may not generalize to other logs)  
**Mitigation:**
- HDFS and BGL are standard benchmarks (used in 20+ papers)
- Acknowledge limitation in Chapter 5
- Suggest future work on additional datasets (Thunderbird, Spirit)

**Threat:** Hyperparameters tuned for these datasets (overfitting)  
**Mitigation:**
- Use authors' reported hyperparameters (no tuning)
- Document all hyperparameters in `runs/.../meta.json`

---

### 5.3 Construct Validity

**Threat:** F1 may not reflect real-world utility (False Positives costly in production)  
**Mitigation:**
- Report Precision and Recall separately
- Discuss False Positive cost in Chapter 5
- Include PR-AUC when scores available

**Threat:** Latency measured on Kaggle (not production environment)  
**Mitigation:**
- Document hardware specs (Tesla T4, 31 GB RAM)
- Provide relative comparisons (10×, 100× slower)
- Acknowledge deployment environment may differ

---

### 5.4 Conclusion Validity

**Threat:** Small sample size (5 seeds) may not detect small differences  
**Mitigation:**
- Use non-parametric tests (Mann-Whitney U, robust to small n)
- Report effect sizes (A12) in addition to p-values
- Apply Holm correction for multiple comparisons

**Threat:** Variability in LLM API responses (GPT-4o-mini non-deterministic)  
**Mitigation:**
- Set temperature=0 (deterministic mode)
- Run 5 seeds to measure API variability
- Report variance in results

---

## 6. Observed Baseline Outcomes (5-Seed Official Runs) & ND4 Targets

### RQ1: Accuracy (Observed across 85 official 5-seed runs)
- **HDFS_v1 (57,507 test blocks):** **LightAD `dt`** achieves **F1 = 0.9996 ± 0.0001** (PR-AUC = 0.9999), outperforming **LogFormer** (`scratch` **0.9033 ± 0.0011**, `adapter` **0.8984 ± 0.0018**) and single-template **LogRAG** (`gpt` **0.3635 ± 0.0000**, `mistral` **0.3294 ± 0.0000**, both P = 1.0000, bounded by 77.8% sequence-only anomalies).
- **BGL (22,791 test windows, 70/15/15):** **LightAD `semantics_match`** achieves **F1 = 0.9665 ± 0.0000** (PR-AUC = 0.9862), followed by **LogFormer `scratch`** (**0.8825 ± 0.0109**), **LogFormer `adapter`** (**0.8270 ± 0.0247**), and semi-supervised **LogRAG-Mistral 4-bit** (**0.8260 ± 0.0000** — matching supervised LogFormer `adapter` with $p = 0.6558$, zero anomaly labels!). LightAD Drain count-vector `dt` drops to **0.5075 ± 0.0050**, while **LogRAG-GPT** reaches **0.3469 ± 0.0097** (P = 0.2114, R = 0.9668) due to 100% anomaly predictions on empty KB retrievals under 13.5% KB coverage.

### RQ2: Efficiency (Observed on Kaggle Tesla T4 / CPU)
- **LightAD:** Fastest by orders of magnitude — HDFS `dt` train 1.17s / infer 0.58s (**0.30 ms/sample**, 1.02 GB RAM); BGL `semantics_match` train 0.04s / infer 0.24s (**0.03 ms/sample**, 1.26 GB RAM, 0 VRAM).
- **LogFormer:** Inference **1.95–2.82 ms/sample** (2.3–6.6s total test), peak VRAM **1.41–1.51 GB**; `adapter` updates only **2.87%** of parameters (836K / 29.2M).
- **LogRAG:** Peak VRAM **2.43–2.65 GB** (`mistral` 4-bit NF4) and **0.57–0.89 GB** (`gpt`); per-new-template latency ~2.08s (`mistral` 4-bit) vs ~0.44s (`gpt-4o-mini`), amortized across windows via unique-template caching.

### RQ3: Cost (Observed)
- **LogRAG-GPT (`gpt-4o-mini-2024-07-18`):** Thanks to unique-template caching (`497` total API calls across `val + test` for BOTH HDFS & BGL across 5 seeds), total real OpenAI API spend was only **\$0.0550** (not \$100–\$200 as naive per-window estimation predicted!).
- **LogRAG-Mistral (4-bit), LightAD, LogFormer:** **\$0.00 API cost** on Kaggle free tier.

### RQ4: Template Drift & Error Analysis (Observed Drift + Pending Manual Rubric)
- **LightAD Drain count-vector vs `semantics_match`:** **-0.4590 F1** drop on BGL (`0.5075` vs `0.9665`) under 83.5% unseen anomalous-window drift.
- **LogFormer:** Sentence-BERT rescues +0.3750 F1 over Drain `dt` (`0.8825` vs `0.5075`), while `HDFS→BGL` `adapter` shows `-0.0555` F1 negative transfer.
- **LogRAG empty-retrieval sensitivity:** On BGL test seed=42 (`76/379` empty KB hits at `cosine < 0.8`), GPT-4o-mini flagged **76/76 (100.0%)** as anomaly vs Mistral **45/76 (59.2%)**. Manual 50–100 FP/FN rubric (Cohen's $\kappa$) pending Month 4–5.

### ND4: LogRAG-TG (Targets — Pending Month 4)
- Close the empty-retrieval gap on BGL via PPMI co-occurrence + unseen-template contextual fallback (D9), improving F1 and Contextual Relevance@K / Diagnostic Precision@K (D10) for both GPT-4o-mini and Mistral-7B without adding anomaly labels.

---

## 7. Timeline (Month 3)

| Week | Tasks |
|------|-------|
| **W1** | Smoke tests (TASK 2.8-2.11), verify metrics |
| **W2** | Run configs C1-C6 (30 runs), collect results |
| **W3** | Implement LogRAG-TG, run C7-C8 (10 runs) |
| **W4** | Statistical analysis, tables, Chapter 4 draft |

**Gate:** All 40 runs complete, 0 validation errors, reproduction report written

---

## 8. References

**ACM SIGSOFT Empirical Standards:**
- Benchmarking: https://github.com/acmsigsoft/EmpiricalStandards/blob/master/docs/standards/Benchmarking.md
- Replication: https://github.com/acmsigsoft/EmpiricalStandards/blob/master/docs/standards/Replication.md

**Statistical Tests:**
- Mann-Whitney U: Non-parametric test for comparing two groups
- Holm correction: Controls family-wise error rate (multiple comparisons)
- Vargha-Delaney A12: Effect size for non-normal distributions

---

**Next:** TASK 2.3 — ACM SIGSOFT checklist refinement
