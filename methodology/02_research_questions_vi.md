# Các Câu hỏi Nghiên cứu — Đánh giá Phát hiện Bất thường Log

> **Mục đích:** Định nghĩa các câu hỏi nghiên cứu (RQ) và đề xuất cải tiến (ND4) để định hướng thiết kế thực nghiệm.  
> **Ngày:** 2026-12-17  
> **Trạng thái:** Bản nháp v1

---

## 1. Tổng quan

Luận văn này đánh giá ba phương pháp phát hiện bất thường log đại diện cho sự phát triển từ học máy cổ điển đến LLM:

1. **LightAD** (2023) — Baseline học máy cổ điển (phân cụm K-means)
2. **LogFormer** (2024) — Baseline Transformer (self-attention)
3. **LogRAG** (2024) — Baseline LLM+RAG (Mistral-7B + GPT-4o-mini)

Chúng tôi giải quyết **4 câu hỏi nghiên cứu (RQ1-RQ4)** về độ chính xác, hiệu suất, chi phí và tính ổn định, cùng **1 đề xuất cải tiến (ND4)** để nâng cao chất lượng truy vấn RAG.

---

## 2. Các Câu hỏi Nghiên cứu

### RQ1: Đánh đổi về Độ chính xác

**Câu hỏi:**  
*Ba phương pháp so sánh như thế nào về độ chính xác phát hiện (Precision, Recall, F1) trên các tập dữ liệu và loại bất thường khác nhau?*

**Động lực:**
- Học máy cổ điển (LightAD) nhanh nhưng bỏ qua thứ tự chuỗi
- Transformer (LogFormer) nắm bắt phụ thuộc tầm xa nhưng yêu cầu GPU
- LLM (LogRAG) tận dụng hiểu biết ngữ nghĩa nhưng đắt đỏ

**Giả thuyết:**
- **H1a:** LogFormer đạt F1 cao nhất trên HDFS (cấp block, mẫu tuần tự)
- **H1b:** LogRAG-GPT đạt Precision cao nhất trên BGL (bất thường phức tạp)
- **H1c:** LightAD đạt F1 cạnh tranh trên bất thường đơn giản (khoảng cách < 5% so với LogFormer)

**Thiết kế Thực nghiệm:**
- **Tập dữ liệu:** HDFS (575K blocks, 2.93% bất thường), BGL (86K windows, 6.34% bất thường)
- **Chỉ số:** Precision, Recall, F1, PR-AUC (khi có điểm số)
- **Phân chia:** 80/10/10 theo thời gian (train/val/test)
- **Seed:** 5 lần chạy mỗi cấu hình (seeds: 42, 123, 456, 789, 2024)
- **Kiểm định Thống kê:** Mann-Whitney U + hiệu chỉnh Holm + độ lớn hiệu ứng Vargha-Delaney A12

**Mapping to Experiments:**
| Config | Dataset | Method | LLM Backbone | Seeds | Total Runs |
|--------|---------|--------|--------------|-------|------------|
| C1 | HDFS | LightAD | - | 5 | 5 |
| C2 | HDFS | LogFormer | - | 5 | 5 |
| C3 | BGL | LightAD | - | 5 | 5 |
| C4 | BGL | LogFormer | - | 5 | 5 |
| C5 | BGL | LogRAG | Mistral-7B-4bit | 5 | 5 |
| C6 | BGL | LogRAG | GPT-4o-mini | 5 | 5 |
| **Total** | | | | | **30 runs** |

**Acceptance Criteria:**
- ✅ All 30 runs complete without errors
- ✅ F1 on HDFS test set matches reported values ±3% (LightAD: 0.956, LogFormer: 0.979)
- ✅ Statistical significance (p < 0.05) for pairwise comparisons
- ✅ Effect size A12 reported (small: 0.56-0.64, medium: 0.64-0.71, large: >0.71)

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
- **H3a:** LogRAG-GPT costs $0.001-0.003/sample (BGL test set ~86K samples → $86-258 total)
- **H3b:** Mistral-7B-4bit costs $0 API but ~$0.0001/sample in GPU rental (Kaggle free tier)
- **H3c:** LightAD/LogFormer cost negligible (< $1 for full experiment)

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
- **H4a:** LightAD degrades significantly on unseen templates (> 10% F1 drop)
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
| **RQ1** | Accuracy | LightAD, LogFormer, LogRAG | HDFS, BGL | P/R/F1, PR-AUC | 30 |
| **RQ2** | Efficiency | LightAD, LogFormer, LogRAG | HDFS, BGL | Latency, VRAM, Throughput | 30 |
| **RQ3** | Cost | LogRAG (Mistral, GPT) | BGL | API cost, GPU hours | 10 |
| **RQ4** | Robustness | LightAD, LogFormer, LogRAG | HDFS, BGL | F1 on unseen templates | 30 (optional) |
| **ND4** | Improvement | LogRAG-TG vs LogRAG | BGL | F1, Retrieval P@K, Cost | 10 |

**Total Runs:**
- **Core (RQ1-RQ3):** 30 runs (3 methods × 2 datasets × 5 seeds)
- **ND4:** 10 runs (LogRAG-TG × 2 LLMs × 5 seeds)
- **RQ4 (optional):** 30 runs (ablation)
- **Grand Total:** 40 runs (minimum), 70 runs (with RQ4)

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

## 6. Expected Outcomes

### RQ1: Accuracy
- **LogFormer** achieves highest F1 on HDFS (0.975-0.985)
- **LogRAG-GPT** achieves highest Precision on BGL (0.90-0.95)
- **LightAD** is competitive on simple anomalies (F1 > 0.93)

### RQ2: Efficiency
- **LightAD** is fastest (< 1s inference for 86K samples)
- **LogFormer** is 10-50× slower (requires GPU)
- **LogRAG-Mistral** is 100-500× slower (4-bit still slow)
- **LogRAG-GPT** has 5-10s latency/sample (API bottleneck)

### RQ3: Cost
- **LogRAG-GPT** costs $100-200 for BGL test set (86K samples)
- **Mistral-7B-4bit** is free on Kaggle (but GPU rental ~$50 equivalent)
- **LightAD/LogFormer** cost < $5 total

### RQ4: Robustness
- **LightAD** degrades 10-15% on unseen templates
- **LogFormer** degrades 3-7%
- **LogRAG-GPT** degrades < 3% (semantic understanding helps)

### ND4: LogRAG-TG
- **Retrieval precision** improves by 10-20%
- **Search space** reduced by 50-80%
- **F1** improves by 2-5% (statistically significant)
- **API cost** reduced by 10-15%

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
