# Chapters 1-2: Introduction & Background — Outline

**Date:** 2026-12-17  
**Status:** Draft outline for thesis Chapters 1-2  
**Purpose:** Foundation for thesis narrative (problem → literature → gap)

---

## Chapter 1: Introduction (Giới thiệu)

### 1.1 Motivation (Động cơ nghiên cứu) — 2-3 pages

**Opening:**
> Modern software systems generate massive volumes of log data — over 100GB per day in large-scale distributed systems. These logs are essential for monitoring, debugging, and anomaly detection. However, manual log analysis is infeasible at this scale.

**Problem Context:**

**1. Log Volume Explosion:**
- Large systems: 100GB-1TB logs/day
- HDFS example: 11.2M log lines in 24 hours
- BlueGene/L: 4.7M logs in 1 month
- **Challenge:** Cannot manually inspect

**2. Anomaly Detection Criticality:**
- Anomalies indicate failures, attacks, performance issues
- Early detection → prevent system outages
- Example: HDFS block replication failure (2.93% of blocks)
- Example: BGL hardware errors (7.34% of logs)
- **Impact:** Downtime costs $5,600/minute (Gartner 2014)

**3. Evolution of Methods:**
- **Traditional (2010-2015):** Rule-based, manual patterns
  - **Problem:** Cannot adapt to new patterns
  
- **Deep Learning (2016-2020):** LSTM, CNN
  - DeepLog (2017): First LSTM-based, F1=0.96 on HDFS
  - LogAnomaly (2019): Template2Vec + GRU
  - **Problem:** Need large labeled data, black-box

- **Transformer Era (2021-2023):** BERT, Transformer
  - LogBERT (2021): Pre-trained BERT, F1=0.96
  - LogFormer (2024): Adapter tuning, F1=0.98
  - **Advance:** Better generalization, transfer learning

- **LLM + RAG Era (2024-present):** GPT, Mistral + retrieval
  - LogRAG (2024): First RAG-based, F1=0.888
  - **Promise:** Zero-shot, explainable, no training data
  - **Problem:** Not yet benchmarked comprehensively

**Gap Identified:**
> Despite promising results, **no comprehensive evaluation** compares traditional ML, Transformers, and LLM+RAG methods on the same datasets with consistent preprocessing and fair computational cost accounting.

**Research Need:**
1. How do LLM-based methods compare to simpler ML and Transformers?
2. What is the **cost-benefit trade-off** (accuracy vs computational/API cost)?
3. Can RAG retrieval be improved with template co-occurrence?

---

### 1.2 Research Questions (Câu hỏi nghiên cứu) — 1 page

**RQ1: Performance Comparison**
> How do LightAD (classical ML), LogFormer (Transformer), and LogRAG (LLM+RAG) compare in log anomaly detection performance (F1, Precision, Recall, PR-AUC) on HDFS and BGL datasets?

**Motivation:** Understand if LLMs justify adoption over simpler methods

**RQ2: Computational Cost**
> What are the computational costs (training time, inference latency, memory, API cost) of each method?

**Motivation:** Practitioners need cost-benefit analysis, not just accuracy

**RQ3: Cost-Benefit Trade-off**
> What is the efficiency ratio (F1 per dollar, F1 per second) across methods? Which method offers the best trade-off for different operational constraints?

**Motivation:** Identify optimal method for different scenarios (budget, latency)

**RQ4: Improvement Opportunity (ND4)**
> Can template-guided retrieval (LogRAG-TG) improve LogRAG's performance and reduce API costs compared to vanilla semantic retrieval?

**Motivation:** Semantic retrieval may be noisy; co-occurrence can filter better

---

### 1.3 Research Objectives (Mục tiêu nghiên cứu) — 1 page

**Primary Objectives:**

**O1: Comprehensive Benchmark**
- Reproduce 3 state-of-the-art methods (LightAD, LogFormer, LogRAG)
- Evaluate on 2 standard datasets (HDFS, BGL)
- Fair comparison: unified preprocessing, same splits, 5 seeds
- **Deliverable:** Performance tables (mean±std, CI95%, statistical tests)

**O2: Cost Analysis**
- Measure training time, inference latency/throughput
- Track memory (RAM, VRAM)
- Calculate API cost (GPT-4o-mini tokens)
- **Deliverable:** Cost tables, Pareto frontiers (accuracy vs cost)

**O3: Engineering Contribution (ND4)**
- Design LogRAG-TG (Template-Guided Retrieval)
- Build co-occurrence matrix from training data
- Filter RAG knowledge base with co-occurring templates
- **Deliverable:** Ablation study, hypothesis testing (H1-H3)

**Secondary Objectives:**

**O4: Error Analysis**
- Inspect false positives/negatives (50-100 samples per method)
- Categorize error types (novel templates, temporal patterns, etc.)
- **Deliverable:** Error taxonomy, qualitative insights

**O5: Reproducibility**
- Create replication package (code, data, scripts)
- Document exact versions, seeds, hyperparameters
- **Deliverable:** Public GitHub repo, reproduction README

---

### 1.4 Contributions (Đóng góp) — 1-2 pages

**C1: Comprehensive Benchmark of 3 Paradigms**
> First study to systematically compare classical ML, Transformers, and LLM+RAG on log anomaly detection with **fair preprocessing**, **same splits**, and **statistical rigor** (Mann-Whitney U, effect sizes).

**Significance:**
- Bridges 3 research eras (ML 2015-2020, Transformers 2021-2023, LLMs 2024+)
- Provides empirical evidence for method selection
- Answers: "Should I adopt LLMs for log AD?"

**C2: Cost-Benefit Analysis**
> First study to quantify **computational cost** (time, memory, API $) alongside accuracy, enabling **informed deployment decisions**.

**Significance:**
- Accuracy alone is insufficient for industry adoption
- Reveals hidden costs (GPT-4o-mini: $0.15/1M input tokens)
- Identifies Pareto-optimal methods (best F1 per $, per second)

**C3: Engineering Improvement — LogRAG-TG**
> Novel **Template-Guided Retrieval** using co-occurrence matrix from training data to filter RAG knowledge base, improving LogRAG's precision and reducing API costs.

**Significance:**
- Addresses semantic retrieval noise (irrelevant normal templates)
- Exploits domain knowledge (templates co-occur in normal behavior)
- Reduces LLM calls → lower cost, faster inference

**C4: Empirical Insights**
> Findings on:
- When simple ML (LightAD) outperforms deep learning
- Transfer learning benefits (LogFormer pre-training)
- LLM zero-shot limitations (novel templates, temporal patterns)
- Optimal method selection per operational constraint

**Significance:**
- Actionable guidelines for practitioners
- Challenges assumption "bigger model = better"
- Identifies future research directions

**C5: Reproducible Benchmark**
> Public replication package with unified splits, standardized wrappers, and reproduction scripts following **ACM SIGSOFT Empirical Standards**.

**Significance:**
- Future work can compare against this benchmark
- Lowers barrier for log AD research
- Promotes open science

---

### 1.5 Thesis Structure (Cấu trúc luận văn) — 1 page

**Chapter 1: Introduction**
- Motivation, research questions, objectives, contributions

**Chapter 2: Background & Related Work**
- Log analysis fundamentals (parsing, templates, sequences)
- Taxonomy of log anomaly detection methods
- Literature review (32 papers, 2015-2026)
- Research gap

**Chapter 3: Methodology**
- Datasets (HDFS, BGL)
- Experimental setup (3 methods, 2 LLM backbones, 40 runs)
- Preprocessing pipeline (Drain, splits)
- Evaluation metrics (F1, cost, statistical tests)
- Ethics & reproducibility

**Chapter 4: Results**
- RQ1: Performance comparison (F1, P, R, PR-AUC)
- RQ2: Computational cost (time, memory, API $)
- RQ3: Cost-benefit trade-offs (Pareto frontiers, efficiency ratios)
- RQ4: LogRAG-TG evaluation (ablation, hypothesis testing)

**Chapter 5: Discussion**
- Interpretation of results (why LightAD wins on HDFS?)
- Implications for practitioners (method selection guidelines)
- Limitations (only 2 datasets, BGL is 2005 data)
- Threats to validity (ACM SIGSOFT framework)

**Chapter 6: Conclusion**
- Summary of findings (RQ1-4 answers)
- Contributions recap
- Future work (more datasets, more LLMs, online learning)

**Appendices:**
- A: Hyperparameter tables
- B: Error analysis samples
- C: ACM SIGSOFT checklist
- D: Reproduction instructions

---

### 1.6 Thesis Scope & Limitations (Phạm vi và hạn chế) — 1 page

**In Scope:**
- ✅ 3 methods (LightAD, LogFormer, LogRAG)
- ✅ 2 datasets (HDFS, BGL from LogHub)
- ✅ 2 LLM backbones (Mistral-7B, GPT-4o-mini)
- ✅ Performance metrics (F1, P, R, PR-AUC, FPR)
- ✅ Cost metrics (time, memory, API $)
- ✅ Statistical rigor (5 seeds, Mann-Whitney U, A12)
- ✅ Engineering contribution (LogRAG-TG)
- ✅ Reproducibility (replication package)

**Out of Scope:**
- ❌ Other datasets (Thunderbird, Spirit, Hadoop) — time constraint
- ❌ Other LLMs (GPT-4, Claude, Llama-70B) — cost constraint
- ❌ Online learning / incremental update — different problem
- ❌ Multi-modal logs (logs + metrics) — focus on logs only
- ❌ Production deployment — research prototype only

**Limitations (addressed in Chapter 5):**
- **Limited datasets:** Only 2 (but de facto standards)
- **Old data:** BGL from 2005, HDFS from 2008 (but widely used)
- **Static evaluation:** No concept drift modeling
- **LLM selection:** Only 2 backbones (budget constraint)

---

## Chapter 2: Background & Related Work (Nền tảng & Công trình liên quan)

### 2.1 Log Analysis Fundamentals (3-4 pages)

**2.1.1 What are System Logs?**

**Definition:**
> System logs are timestamped records of events generated by software systems during execution, used for monitoring, debugging, and auditing.

**Example (HDFS):**
```
081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_-1608999687919862906 src: /10.250.19.102:54106 dest: /10.250.19.102:50010
```

**Components:**
- **Timestamp:** `081109 203518` (YYMMDD HHMMSS)
- **Process ID:** `143`
- **Severity Level:** `INFO` (also: WARN, ERROR, FATAL)
- **Logger Component:** `dfs.DataNode$DataXceiver`
- **Message:** Descriptive text with variables (block ID, IPs)

**2.1.2 Log Parsing (Template Extraction)**

**Problem:** Raw logs contain variables → need templates for pattern analysis

**Example:**
```
Raw:      Receiving block blk_123 src: /10.0.0.1:5000 dest: /10.0.0.2:5001
Template: Receiving block <*> src: <*> dest: <*>
```

**Drain Algorithm (He et al., ICWS 2017):**

**Input:** Raw log message  
**Output:** Template + parameters

**Steps:**
1. **Preprocessing:** Tokenize message
2. **Layer 1:** Group by token count (depth 1)
3. **Layer 2:** Group by first token (depth 2)
4. **Layer 3+:** Group by token positions (depth 3-4)
5. **Similarity:** Compute token similarity with existing clusters
6. **Merge or Create:** If similarity > threshold (st=0.5), merge; else create new cluster

**Hyperparameters:**
- **Depth:** Tree depth (4 = balance speed/accuracy)
- **st:** Similarity threshold (0.5 = balance precision/recall)

**Result (HDFS):** 11.2M logs → 29 unique templates  
**Result (BGL):** 4.7M logs → ~300 unique templates

**Figure 2.1: Drain Tree Structure**
(Diagram showing fixed-depth tree with log grouping)

**2.1.3 Log Representation**

**Representation 1: Event Count Vector**
- **Dimension:** Number of templates (29 for HDFS, ~300 for BGL)
- **Value:** Occurrence count of each template in block/window
- **Used by:** LightAD (classical ML classifiers)

**Example (HDFS block):**
```
Sequence: [E5, E5, E22, E5, E11, E9]
Vector:   [0, 0, 0, 0, 3, 0, 0, 0, 1, 0, ..., 1, 0, ...]
           ^E1       ^E5          ^E9      ^E22
```

**Representation 2: Template ID Sequence**
- **Format:** Ordered list of template IDs
- **Length:** Variable (1-100s events per block/window)
- **Used by:** LogFormer (Transformer input), LogRAG (DeepSVDD input)

**Example:**
```
[5, 5, 22, 5, 11, 9, 26, 26, 9]
```

**Representation 3: Semantic Embeddings**
- **Method:** Pre-trained language model (BERT, BigLog)
- **Dimension:** 768 (BERT hidden size)
- **Computation:** Mean-pooling over tokens or sequence
- **Used by:** LogRAG (DeepSVDD encoder, RAG retrieval)

**2.1.4 Log Anomaly Detection Problem**

**Formal Definition:**

**Input:**
- Training set: `D_train = {(x_1, y_1), ..., (x_n, y_n)}`
  - `x_i` = log sequence (block or window)
  - `y_i ∈ {0, 1}` (0=Normal, 1=Anomaly)

**Output:**
- Classifier: `f: X → {0, 1}`
- Confidence score: `s: X → [0, 1]`

**Evaluation:**
- Precision: `P = TP / (TP + FP)`
- Recall: `R = TP / (TP + FN)`
- F1 Score: `F1 = 2PR / (P + R)`

**Challenges:**
1. **High class imbalance:** 2.93% (HDFS), 7.34% (BGL) anomalies
2. **High dimensionality:** ~300 templates (BGL), variable sequence length
3. **Concept drift:** System behavior changes over time
4. **Novel patterns:** Anomalies often have unseen templates

---

### 2.2 Taxonomy of Log Anomaly Detection Methods (4-5 pages)

**Classification Scheme:**

```
Log Anomaly Detection Methods
│
├─ Classical Machine Learning (2015-2020)
│  ├─ Supervised: SVM, Decision Tree, Random Forest
│  ├─ Unsupervised: One-Class SVM, Isolation Forest, LOF
│  └─ Semi-supervised: PU Learning
│
├─ Deep Learning (2016-2023)
│  ├─ Recurrent: LSTM, GRU, BiLSTM
│  │  └─ DeepLog (CCS 2017), LogAnomaly (IJCAI 2019), LogRobust (FSE 2019)
│  ├─ Autoencoder: VAE, DeepSVDD
│  │  └─ LogRAG uses DeepSVDD (ISSRE 2024)
│  ├─ Attention: Transformer, BERT
│  │  └─ LogBERT (IJCNN 2021), LogFormer (AAAI 2024)
│  └─ Graph Neural Networks
│     └─ LogEntity-Graph (TSE 2025)
│
└─ Large Language Models (2024-present)
   ├─ Zero-shot: Prompt engineering (GPT-3.5, GPT-4)
   ├─ Few-shot: In-context learning
   └─ RAG-augmented: LogRAG (ISSRE 2024) ⭐ This thesis
```

**Table 2.1: Method Comparison**

| Category | Representative | Year | Dataset | F1 (HDFS) | F1 (BGL) | Key Innovation |
|----------|----------------|------|---------|-----------|----------|----------------|
| **Classical ML** | LightAD | 2024 | HDFS, BGL | **0.9990** | **0.9802** | Automated model selection |
| **LSTM** | DeepLog | 2017 | HDFS, BGL | 0.96 | 0.78 | First DL-based |
| **Template2Vec** | LogAnomaly | 2019 | HDFS, BGL | 0.95 | 0.96 | Semantic + quantitative |
| **BERT** | LogBERT | 2021 | HDFS, BGL | 0.96 | 0.93 | Pre-trained LM |
| **Transformer** | LogFormer | 2024 | HDFS, BGL | 0.98 | 0.97 | Adapter tuning |
| **LLM + RAG** | LogRAG | 2024 | HDFS, BGL | 0.888 | 0.845 | Zero-shot + explainable |

**Key Observations:**
1. **LightAD (simple ML) SOTA:** Surprising that classical ML beats deep learning
2. **LLM underperforms:** LogRAG's F1 lower than others despite LLM power
3. **Trade-off hypothesis:** LLMs may offer explainability over raw F1

---

### 2.3 Literature Review (8-10 pages)

**(Integrate content from TASK 1.2: `literature/03_literature_review.md`)**

**Organization:**

**2.3.1 Foundational Work (2015-2019)**
- DeepLog (CCS 2017): First LSTM-based, >1200 citations
- Drain (ICWS 2017): De facto parser, >500 citations
- LogAnomaly (IJCAI 2019): Template2Vec + GRU, >400 citations
- LogRobust (FSE 2019): BiLSTM + Attention for unstable logs

**2.3.2 Deep Learning Era (2020-2023)**
- LogBERT (IJCNN 2021): Pre-trained BERT for logs
- LogFormer (AAAI 2024): Transfer learning with adapters
- Empirical Study (ICSE 2022): Critical evaluation of DL methods
- SpikeLog (TKDE 2024): Spiking neural networks

**2.3.3 LLM Era (2024-present)**
- LogRAG (ISSRE 2024): First RAG-based, 2-stage (DeepSVDD + LLM)
- LogPrompt (ICSE 2024): Zero-shot prompting
- LightAD (ICSE 2024): Automated ML selection (beats DL!)
- Critical Review (FSE 2024): Challenges in log AD evaluation

**Table 2.2: Literature Summary (32 Papers, 2015-2026)**
(From TASK 1.2, Table in `03_literature_review.md`)

---

### 2.4 Research Gap (2-3 pages)

**Gap 1: No Comprehensive LLM Benchmark**
> LogRAG (2024) is the first LLM+RAG method for log AD, but:
- **No comparison** with classical ML and Transformers under fair settings
- **No cost analysis** (API calls, memory, latency)
- **No ablation** of RAG components (retrieval quality, LLM backbone)

**Evidence:**
- Literature review (32 papers): Only 1 paper uses LLM+RAG (LogRAG)
- Other LLM papers (LogPrompt) use only prompting, no RAG
- No paper compares LLM vs Transformer vs ML with same preprocessing

**Gap 2: Cost Ignored in Evaluation**
> Most papers report only F1 score, ignoring:
- **Training time:** Some methods take days to train
- **Inference latency:** Critical for real-time monitoring
- **API cost:** GPT-4o-mini costs $0.15 per 1M input tokens
- **Memory:** Some methods require 32GB+ RAM

**Evidence:**
- Survey of 32 papers: Only 3 report training time
- Zero papers report API cost
- Only 1 paper (LightAD) reports inference latency

**Gap 3: RAG Retrieval Not Optimized for Logs**
> LogRAG uses semantic retrieval (cosine similarity on embeddings):
- **Problem:** May retrieve irrelevant templates (noise)
- **Domain knowledge unused:** Template co-occurrence patterns ignored
- **Opportunity:** Filter KB with co-occurrence matrix

**Evidence:**
- LogRAG paper: No ablation of retrieval strategy
- No prior work on template co-occurrence for retrieval
- Graph-based methods (LogEntity-Graph) use co-occurrence but not for RAG

---

### 2.5 Research Positioning (1-2 pages)

**This Thesis Addresses Gaps:**

**Gap 1 → RQ1 & O1:**
> Comprehensive benchmark of LightAD, LogFormer, LogRAG with **fair preprocessing**, **same splits**, **5 seeds**, and **statistical tests**.

**Gap 2 → RQ2, RQ3 & O2:**
> First cost-benefit analysis: measure **training time**, **inference latency**, **memory**, and **API cost** alongside F1.

**Gap 3 → RQ4 & O3:**
> Novel **Template-Guided Retrieval (LogRAG-TG)** using co-occurrence matrix to filter RAG knowledge base.

**Expected Contributions:**
1. Empirical evidence for method selection (when to use ML/Transformer/LLM?)
2. Cost-benefit trade-offs (Pareto frontiers, efficiency ratios)
3. Engineering improvement (LogRAG-TG)
4. Reproducible benchmark (replication package)

**Figure 2.2: Research Positioning**
(Venn diagram: Classical ML ∩ Transformers ∩ LLMs ∩ Cost Analysis ∩ RAG → This Thesis)

---

### 2.6 Summary (1 page)

**Chapter 2 Summary:**

1. **Fundamentals:** Logs, parsing (Drain), representations (count/sequence/embedding)
2. **Taxonomy:** Classical ML → Deep Learning → LLMs (3 eras)
3. **Literature:** 32 papers (Q1/Q2, 2015-2026)
   - Foundations: DeepLog, Drain, LogAnomaly
   - State-of-art: LightAD (ML), LogFormer (Transformer), LogRAG (LLM)
4. **Gaps:** No LLM benchmark, cost ignored, RAG not optimized
5. **Positioning:** This thesis fills all 3 gaps (RQ1-4, O1-3)

**Transition to Chapter 3:**
> Having identified the research gaps, Chapter 3 describes our methodology for comprehensive benchmarking of log anomaly detection methods across 3 paradigms with cost-benefit analysis and an engineering improvement to RAG retrieval.

---

## Integration Plan

### From TASK 1.2 (Literature Review):
- Section 2.3: Use `literature/03_literature_review.md` content
  - 32 papers summary (2015-2026)
  - Classification by method (LLM/RAG, Transformer, Graph, etc.)
  - Table 2.2: Summary table (from Section 3 of that file)

### From TASK 1.3 (Data Characteristics):
- Section 2.1.4: Use `literature/04_log_data_characteristics.md`
  - HDFS characteristics (575K blocks, 2.93% anomaly)
  - BGL characteristics (4.7M lines, 7.34% anomaly)
  - Comparative analysis table

### From TASK 1.1 (Core Papers):
- Section 2.3.1-2.3.3: Use `literature/01_core_papers_summary.md`
  - LightAD details (Section 2 of that file)
  - LogFormer details (Section 3)
  - LogRAG details (Section 4)

### Cross-References:
- Chapter 1.2 (RQs) → Chapter 3.1 (Methodology intro)
- Chapter 2.4 (Gaps) → Chapter 1.4 (Contributions)
- Chapter 2.2 (Taxonomy) → Chapter 3.3.2 (Baseline methods)

---

## Writing Checklist

**Chapter 1 (8-10 pages):**
- [ ] 1.1: Motivation (log volume, ML→DL→LLM evolution, gap)
- [ ] 1.2: Research questions (RQ1-4)
- [ ] 1.3: Objectives (O1-5)
- [ ] 1.4: Contributions (C1-5)
- [ ] 1.5: Thesis structure (6 chapters + appendices)
- [ ] 1.6: Scope & limitations

**Chapter 2 (20-25 pages):**
- [ ] 2.1: Fundamentals (logs, parsing, representations, problem)
- [ ] 2.2: Taxonomy (3 eras, table comparison)
- [ ] 2.3: Literature review (integrate TASK 1.2, 32 papers)
- [ ] 2.4: Research gap (3 gaps with evidence)
- [ ] 2.5: Research positioning (Venn diagram)
- [ ] 2.6: Summary + transition to Chapter 3

**Figures Needed:**
- Figure 1.1: Log volume growth (bar chart: 2015-2024)
- Figure 2.1: Drain tree structure
- Figure 2.2: Research positioning (Venn diagram)
- Figure 2.3: Method evolution timeline (2015-2026)

**Tables Needed:**
- Table 2.1: Method comparison (6 methods × 7 columns)
- Table 2.2: Literature summary (32 papers, from TASK 1.2)

---

**Status:** ✅ Outline complete  
**Word Count (estimated):**
- Chapter 1: ~3,000 words (8-10 pages)
- Chapter 2: ~8,000 words (20-25 pages)
- **Total:** ~11,000 words (28-35 pages)

**Next:** Write Chapters 1-2 after collecting experimental data for concrete examples
