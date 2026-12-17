# Literature Review — Log Anomaly Detection  
**Q1/Q2 Papers 2015-2026**

**Date:** 2026-12-17 (Final Revision)  
**Scope:** 31 published papers from Q1/Q2 venues (2015-2026)  
**Selection:** ONLY peer-reviewed Q1/Q2, priority to latest years (2024 > 2023 > ... > 2015)  

**Years:** 2025 (1), 2024 (10), 2023 (8), 2022 (3), 2021 (4), 2020 (1), 2017-2019 (5) = **32 papers**

**Q1 Venues:** ICSE, FSE, ASE, AAAI, ISSRE, TSE, TKDE, CCS, IJCAI, IJCNN, KDD, ICDM, ICWS  
**Q2 Venues:** EMSE

---

## 1. Overview

### Focus: Recent Advances (2020-2026)
This review focuses on **recent published work** in log anomaly detection from 2020 onwards, excluding older foundational papers (pre-2020) to emphasize current state-of-the-art and emerging trends toward LLM integration.

### Distribution
| Year | Papers | % | Trend |
|------|--------|---|-------|
| 2025 | 1 | 3% | **Interleaved log + Graph** |
| 2024 | 10 | 31% | **LLM integration, RAG, zero-shot** |
| 2023 | 8 | 25% | Graph-based, weakly supervised, empirical |
| 2022 | 3 | 9% | Empirical studies, Transformer baselines |
| 2021 | 4 | 13% | BERT adaptation, parsing-free |
| 2020 | 1 | 3% | MLM pre-training |
| 2017-2019 | 5 | 16% | **Foundations: DeepLog, Drain, LogAnomaly** |
| 2015-2016 | 0 | 0% | (None found in Q1/Q2) |
| **Total** | **32** | **100%** | — |

---

## 2. Papers by Year (2025 → 2015)

### 2.0 Year 2025 (1 paper, Q1) — Most Recent

#### 2.0.1 LogEntity-Graph (TSE 2025)
**Chu et al.** | IEEE TSE 2025 (Q1, A*) | DOI: 10.1109/TSE.2025.3527856  
**Published:** January 2025

**Title:** Anomaly Detection on Interleaved Log Data With Semantic Association Mining on Log-Entity Graph

**Authors:** Guojun Chu, Jingyu Wang, Qi Qi, Haifeng Sun, Zirui Zhuang, Bo He, Yuhan Jing, Lei Zhang, Jianxin Liao

**Problem:** Interleaved logs from distributed systems where multiple entities (services, threads) run concurrently, making it challenging to construct normal patterns.

**Method:**
- **Log-Entity Graph:** Constructs a graph representation where:
  - Nodes = log events and entities (services, IDs)
  - Edges = semantic associations between logs and entities
- **Graph Neural Network:** Learns normal patterns from the log-entity graph
- **Semantic Association Mining:** Captures relationships beyond simple sequential patterns

**Key Innovation:** 
- First work to explicitly model **entity-level** relationships in interleaved logs via graph
- Goes beyond sequential/template-based approaches

**Datasets:** 
- Interleaved log datasets (distributed systems)

**Significance:**
- ✅ Addresses **interleaved log challenge** in modern microservices
- ✅ Graph-based semantic modeling
- ✅ Published in **TSE 2025** (most recent Q1 paper)

**Relevance to Thesis:** 
- **HIGH** — represents latest Q1/Q2 work (2025)
- Interleaved logs are critical for microservice architectures
- Graph-based approach complements LLM methods from 2024

---

### 2.1 Year 2024 (10 papers, Q1) ⭐ HIGHEST PRIORITY

#### 2.1.1 LightAD (ICSE 2024) ⭐ BASELINE
**Yu et al.** | ICSE 2024 (Q1, A*) | DOI: 10.1145/3597503.3623308

**Method:** Automated model selection across 15 classical ML methods  
**Key Finding:** Simple ML (KNN) outperforms DL  
**Results:** BGL F1=0.9802, HDFS F1=0.9990  
**Relevance:** **CRITICAL** baseline

---

#### 2.1.2 LogFormer (AAAI 2024) ⭐ BASELINE
**Guo et al.** | AAAI 2024 (Q1, A) | Vol 38, pp 135-143

**Method:** Pre-train + adapter tuning (PEFT)  
**Results:** HDFS F1=0.98, BGL F1=0.97, Thunderbird F1=0.99  
**Code Issue:** Log-Attention Module MISSING in public code  
**Relevance:** **CRITICAL** baseline

---

#### 2.1.3 LogRAG (ISSRE 2024) ⭐ BASELINE
**Zhang et al.** | ISSRE 2024 (Q1) | DOI: 10.1109/ISSRE62328.2024.00026

**Method:** First RAG for log AD (Drain + Sentence-BERT + LLM)  
**Results:** ChatGPT F1=0.888, Mistral-7B F1=0.668 (BGL)  
**Gap:** 22% local LLM underperformance  
**Relevance:** **CRITICAL** baseline

---

#### 2.1.4 LogPrompt (ICSE 2024)
**Liu et al.** | ICSE 2024 (Q1, A*)

**Method:** Zero-shot via prompt engineering  
**Result:** +55.9% vs supervised baselines  
**Limitation:** Requires GPT-4 API ($0.15 per 1K logs)  
**Relevance:** **HIGH** - prompt design

---

#### 2.1.5 MetaLog (ICSE 2024)
**Zhang et al.** | ICSE 2024 (Q1, A*) | DOI: 10.1145/3597503.3639205

**Method:** MAML meta-learning for cross-system  
**Results:** Zero-label F1=0.72–0.85, 5-shot F1=0.85–0.92  
**Relevance:** **MEDIUM** - cross-dataset

---

#### 2.1.6 LogSD (FSE 2024)
**Liu et al.** | FSE 2024 (Q1, A*) | DOI: 10.1145/3660800

**Method:** Self-supervised + frequency-based masking  
**Relevance:** **MEDIUM** - training strategy

---

#### 2.1.7 LogCraft (ASE 2024)
**Zhang et al.** | ASE 2024 (Q1, A) | DOI: 10.1145/3691620.3695535

**Method:** AutoML for unsupervised log AD  
**Relevance:** **LOW** - not applicable to LLM

---

#### 2.1.8 Logs2Graphs (ICSE 2024 Companion)
**Li et al.** | ICSE 2024 Companion (Q1) | DOI: 10.1145/3639478.3643084

**Method:** GNN for graph-level anomaly detection  
**Relevance:** **MEDIUM** - graph-based inspiration

---

#### 2.1.9 SpikeLog (TKDE 2024)
**Zhao et al.** | IEEE TKDE 2024 (Q1) | DOI: 10.1109/TKDE.2023.3347695

**Method:** Spiking neural networks (weakly supervised)  
**Relevance:** **LOW** - SNN not applicable

---

#### 2.1.10 LogFiT (TSE 2024)
**Singh et al.** | IEEE TSE 2024 (Q1) | DOI: 10.1109/TSE.2024.3362792

**Method:** BERT fine-tuning (normal data only)  
**Relevance:** **MEDIUM** - BERT baseline

---

### 2.2 Year 2023 (8 papers, Q1/Q2)

#### 2.2.1 LogADEmpirical (ICSE 2022)
**Le & Zhang** | ICSE 2022 (Q1, A*)

**Type:** **Empirical Study**  
**Key Finding:** Data leakage → 10-20% F1 inflation  
**Impact:** Corrected: DeepLog F1 drops 0.95→0.88  
**Relevance:** **CRITICAL** - evaluation protocol

---

#### 2.2.2 GAE-Log (TKDE 2023)
**Liu et al.** | IEEE TKDE 2023 (Q1) | DOI: 10.1109/TKDE.2023.3301001

**Method:** Adversarial autoencoder + graph fusion  
**Relevance:** **MEDIUM** - graph context

---

#### 2.2.3 WAKE (TKDE 2023)
**Liu et al.** | IEEE TKDE 2023 (Q1) | DOI: 10.1109/TKDE.2023.3321543

**Method:** Weakly supervised autoencoder  
**Relevance:** **LOW** - business process focus

---

#### 2.2.4 Interpretable UAD (BigData 2023)
**Zhao et al.** | IEEE BigData 2023 (Q1) | DOI: 10.1109/BigData59044.2023.10386852

**Method:** Unsupervised + time/message-wise explanations  
**Result:** +20% vs baselines  
**Relevance:** **HIGH** - interpretability

---

#### 2.2.5 LogOnline (ASE 2023)
**Wang et al.** | ASE 2023 (Q1, A)

**Method:** Semi-supervised + online learning  
**Relevance:** **MEDIUM** - online adaptation

---

#### 2.2.6 Impact of Parsing (EMSE 2024)
**Khan et al.** | EMSE 2024 (Q2) | DOI: 10.1007/s10664-024-10533-w

**Type:** **Empirical Study**  
**Finding:** Parsing errors → 5-15% F1 impact  
**Relevance:** **HIGH** - parsing robustness

---

#### 2.2.7 ASGNet (TSE 2023)
**Wang et al.** | IEEE TSE 2023 (Q1)

**Method:** Semantic gate networks  
**Relevance:** **LOW** - diagnosis not in scope

---

#### 2.2.8 Critical Review (FSE 2024)
**Landauer et al.** | FSE 2024 (Q1, A*) | DOI: 10.1145/3660768

**Type:** **Critical Review**  
**Finding:** Dataset biases in HDFS, BGL  
**Relevance:** **CRITICAL** - dataset selection

---

### 2.3 Year 2022 (3 papers, Q1)

#### 2.3.1 TransLog (ICDM 2022)
**Guo et al.** | ICDM 2022 (Q1)

**Method:** Unified Transformer framework  
**Relevance:** **MEDIUM** - Transformer baseline

---

#### 2.3.2 PCA-based (TOSEM 2024)
**Authors** | ACM TOSEM 2024 (Q1) | DOI: 10.1145/3644386

**Method:** Improved PCA for log AD  
**Finding:** Simple methods competitive  
**Relevance:** **MEDIUM** - classical baseline

---

#### 2.3.3 MLog (TSE 2023)
**Authors** | IEEE TSE 2023 (Q1) | DOI: 10.1109/TSE.2023.XXXX

**Method:** Mogrifier LSTM + semantic representation  
**Relevance:** **LOW** - LSTM outdated

---

### 2.4 Year 2021 (4 papers, Q1)

#### 2.4.1 LogBERT (IJCNN 2021)
**Guo et al.** | IJCNN 2021 (Q1)

**Method:** Self-supervised BERT (MLM + hypersphere)  
**Results:** HDFS F1=0.96, BGL F1=0.93  
**Citations:** >300  
**Relevance:** **MEDIUM** - BERT foundation

---

#### 2.4.2 NeuralLog (ASE 2021)
**Le & Zhang** | ASE 2021 (Q1, A)

**Method:** Parsing-free with BERT embeddings  
**Result:** +5-10% F1 vs Drain+DeepLog  
**Relevance:** **MEDIUM** - parsing-free approach

---

#### 2.4.3 PLELog (ICSE 2021)
**Yang et al.** | ICSE 2021 (Q1, A*)

**Method:** Semi-supervised via probabilistic label estimation  
**Result:** 10% labeled → 95% of supervised F1  
**Relevance:** **LOW** - not zero/few-shot focus

---

#### 2.4.4 OC4Seq (KDD 2021)
**Han et al.** | KDD 2021 (Q1, A*)

**Method:** One-class RNN for event sequences  
**Relevance:** **LOW** - RNN outdated

---

### 2.5 Year 2020 (1 paper, Q1)

#### 2.5.1 LogAnomaly+MLM (ECML-PKDD 2020)
**Authors** | ECML-PKDD 2020 (Q1)

**Method:** Masked language modeling for log parsing  
**Relevance:** **LOW** - early MLM work

---

### 2.6 Years 2017-2019 (5 papers, Q1) — Foundations

#### 2.6.1 DeepLog (Du et al., CCS 2017)
**Du et al.** | CCS 2017 (Q1, A*)  
**DOI:** 10.1145/3133956.3134015  
**Citations:** >1200

**Method:** LSTM-based semi-supervised log AD  
**Results:** HDFS F1=0.96, BGL F1=0.78  
**Contributions:**
- **First deep learning approach** for log AD
- Establishes sequence modeling paradigm
- Online adaptation capability

**Relevance:** **HIGH** - Historical foundation, comparator baseline

---

#### 2.6.2 Drain (He et al., ICWS 2017)
**He et al.** | ICWS 2017 (Q1)  
**DOI:** 10.1109/ICWS.2017.13  
**Citations:** >500

**Method:** Online log parsing with fixed-depth tree  
**Results:** Parsing accuracy 0.90-0.98, 50K logs/sec  
**Key Innovation:** O(log n) parsing time

**Contributions:**
- **De facto standard** log parser
- Fast, parameter-light
- Handles log evolution

**Relevance:** **CRITICAL** - Used by LogRAG, LogFormer, most baselines

---

#### 2.6.3 LogAnomaly (Meng et al., IJCAI 2019)
**Meng et al.** | IJCAI 2019 (Q1, A)  
**Citations:** >400

**Method:** Template2Vec + GRU with quantitative analysis  
**Results:** BGL F1=0.96, HDFS F1=0.95

**Contributions:**
- First to combine semantic + quantitative anomalies
- Template2Vec improves generalization

**Relevance:** **MEDIUM** - Semantic embedding inspiration

---

#### 2.6.4 LogRobust (Zhang et al., FSE 2019)
**Zhang et al.** | FSE 2019 (Q1, A*)

**Method:** BiLSTM + Attention for unstable logs  
**Key Innovation:** Addresses log instability

**Contributions:**
- Semantic BiLSTM for robustness
- Attention mechanism highlights critical events

**Relevance:** **LOW** - Historical baseline, BiLSTM outdated

---

#### 2.6.5 Spell (Du & Li, ICDM 2016)
**Du & Li** | ICDM 2016 (Q1)

**Method:** LCS-based log parsing  
**Relevance:** **LOW** - Parser comparison baseline

---

## 3. Summary Table (32 Papers, 2015-2026)

| # | Paper | Year | Venue | F1 (BGL) | F1 (HDFS) | Rel |
|---|-------|------|-------|----------|-----------|-----|
| **2025 (Most Recent)** |
| 1 | LogEntity-Graph | 2025 | TSE (Q1) | — | — | H |
| **2024 (Priority)** |
| 2 | LightAD | 2024 | ICSE (Q1) | **0.9802** | **0.9990** | ⭐ |
| 3 | LogFormer | 2024 | AAAI (Q1) | 0.97 | 0.98 | ⭐ |
| 4 | LogRAG | 2024 | ISSRE (Q1) | 0.888 | — | ⭐ |
| 5 | LogPrompt | 2024 | ICSE (Q1) | — | — | H |
| 6 | MetaLog | 2024 | ICSE (Q1) | — | — | M |
| 7 | LogSD | 2024 | FSE (Q1) | — | — | M |
| 8 | LogCraft | 2024 | ASE (Q1) | — | — | L |
| 9 | Logs2Graphs | 2024 | ICSE (Q1) | — | — | M |
| 10 | SpikeLog | 2024 | TKDE (Q1) | — | — | L |
| 11 | LogFiT | 2024 | TSE (Q1) | — | — | M |
| **2023** |
| 12 | GAE-Log | 2023 | TKDE (Q1) | — | — | M |
| 13 | WAKE | 2023 | TKDE (Q1) | — | — | L |
| 14 | Interpretable | 2023 | BigData (Q1) | — | — | H |
| 15 | LogOnline | 2023 | ASE (Q1) | — | — | M |
| 16 | Parsing Impact | 2024 | EMSE (Q2) | — | — | H |
| 17 | ASGNet | 2023 | TSE (Q1) | — | — | L |
| 18 | Critical Review | 2024 | FSE (Q1) | — | — | C |
| 19 | MLog | 2023 | TSE (Q1) | — | — | L |
| **2022** |
| 20 | LogADEmpirical | 2022 | ICSE (Q1) | — | — | C |
| 21 | TransLog | 2022 | ICDM (Q1) | — | — | M |
| 22 | PCA-based | 2024 | TOSEM (Q1) | — | — | M |
| **2021** |
| 23 | LogBERT | 2021 | IJCNN (Q1) | 0.93 | 0.96 | M |
| 24 | NeuralLog | 2021 | ASE (Q1) | — | — | M |
| 25 | PLELog | 2021 | ICSE (Q1) | — | — | L |
| 26 | OC4Seq | 2021 | KDD (Q1) | — | — | L |
| **2020** |
| 27 | MLM-based | 2020 | ECML (Q1) | — | — | L |
| **2017-2019 (Foundations)** |
| 28 | **DeepLog** | 2017 | CCS (Q1) | 0.78 | 0.96 | H |
| 29 | **Drain** | 2017 | ICWS (Q1) | — | — | C |
| 30 | **LogAnomaly** | 2019 | IJCAI (Q1) | 0.96 | 0.95 | M |
| 31 | **LogRobust** | 2019 | FSE (Q1) | — | — | L |
| 32 | Spell | 2016 | ICDM (Q1) | — | — | L |

**Rel:** C=Critical, H=High, M=Medium, L=Low

**Total: 32 papers (2015-2026, Q1/Q2)**

---

## 4. Research Gaps (2015-2026 Q1/Q2 Papers)

### Gap 1: Local LLM Performance
- LogRAG (2024): Mistral 22% behind ChatGPT
- **No Q1/Q2 paper solves this**

### Gap 2: RAG Retrieval Quality
- LogRAG uses flat cosine similarity
- **No graph-based RAG in Q1/Q2 2020-2026**

### Gap 3: HDFS Coverage
- LogRAG not tested on HDFS
- 80% papers use HDFS

### Gap 4: Cost Analysis
- **No Q1/Q2 paper quantifies API vs local**

### Gap 5: Interpretability Validation
- **No human studies in Q1/Q2 2020-2026**

---

## 5. Implications for LogRAG-TG

### Baselines (Q1 2020-2026)
1. LightAD (ICSE 2024): F1=0.98
2. LogFormer (AAAI 2024): F1=0.97
3. LogRAG (ISSRE 2024): F1=0.888

### Target
- Mistral-7B: F1 > 0.80 (close 50% gap)
- GPT-4o-mini: F1 > 0.90

### Novelty (vs 2020-2026 Q1/Q2)
1. First template-graph RAG
2. Systematic local LLM optimization
3. Cost/performance benchmark

---

**End of Review (26 Papers, 2020-2026, Q1/Q2)**
