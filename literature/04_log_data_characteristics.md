# Log Data Characteristics Analysis — TASK 1.3

**Date:** 2026-12-17  
**Scope:** Descriptive statistics and characteristics of HDFS_v1 and BGL datasets  
**Purpose:** Understanding baseline datasets for experimental evaluation (Chapter 2, Section 2.2)

---

## 1. Overview

### 1.1 Datasets Selected

This thesis uses **two widely-adopted benchmark datasets** from LogHub:

1. **HDFS_v1** — Hadoop Distributed File System logs
2. **BGL** — BlueGene/L supercomputer system logs

**Selection Rationale:**
- ✅ **Most cited** in log anomaly detection literature (DeepLog, LogBERT, LogFormer, LightAD, LogRAG)
- ✅ **Ground truth labels** available (manually labeled)
- ✅ **Different domains:** distributed storage (HDFS) vs HPC system (BGL)
- ✅ **Different characteristics:** structured blocks (HDFS) vs sequential messages (BGL)
- ✅ **Public availability:** Accessible from LogHub repository

---

## 2. HDFS_v1 Dataset

### 2.1 Basic Information

| Property | Value |
|----------|-------|
| **Source** | Hadoop Distributed File System (HDFS) |
| **Environment** | Private cloud with benchmark workloads |
| **Collection Period** | 2008-11-09 (single day) |
| **Total Log Lines** | 11,175,629 lines |
| **File Size** | 1.5 GB (raw log) |
| **Labeling Method** | Handcrafted rules based on block IDs |

### 2.2 Log Structure

**Raw Log Format:**
```
081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_-1608999687919862906 src: /10.250.19.102:54106 dest: /10.250.19.102:50010
```

**Fields:**
- **Date:** `081109` (YYMMDD format)
- **Time:** `203518` (HHMMSS format)
- **Process ID:** `143`
- **Level:** `INFO`, `WARN`, `ERROR`
- **Component:** `dfs.DataNode$DataXceiver`, `dfs.FSNamesystem`, etc.
- **Message:** Variable content with block IDs, IPs, file paths

### 2.3 Preprocessed Data

LogHub provides **preprocessed traces** organized by block IDs:

| File | Purpose | Size | Records |
|------|---------|------|---------|
| **HDFS.log_templates.csv** | 29 unique templates (Drain parser output) | 1.6 KB | 29 templates |
| **Event_traces.csv** | Sequences of events per block | 120 MB | 575,061 blocks |
| **Event_occurrence_matrix.csv** | Event count matrix (block × template) | 51 MB | 575,061 blocks |
| **anomaly_label.csv** | Ground truth labels (Normal/Anomaly) | 18 MB | 575,061 blocks |
| **HDFS.npz** | NumPy compressed format | 51 MB | 575,061 blocks |

### 2.4 Template Examples

**Sample Templates (from HDFS.log_templates.csv):**

| EventId | EventTemplate | Frequency (approx.) |
|---------|---------------|---------------------|
| E1 | `[*]Adding an already existing block[*]` | Low (anomaly indicator) |
| E2 | `[*]Verification succeeded for[*]` | High (normal operation) |
| E3 | `[*]Served block[*]to[*]` | High (data transfer) |
| E4 | `[*]Got exception while serving[*]to[*]` | Low (error) |
| E5 | `[*]Receiving block[*]src:[*]dest:[*]` | Very High (block I/O) |
| E6 | `[*]Received block[*]src:[*]dest:[*]of size[*]` | Very High (block I/O) |
| E7 | `[*]writeBlock[*]received exception[*]` | Low (error) |
| E8 | `[*]PacketResponder[*]for block[*]Interrupted[*]` | Medium (normal termination) |
| E9 | `[*]Received block[*]of size[*]from[*]` | High (data transfer) |

**Total Templates:** 29 unique event types

### 2.5 Label Distribution

| Label | Count | Percentage |
|-------|-------|------------|
| **Normal** | 558,223 | 97.07% |
| **Anomaly** | 16,838 | 2.93% |
| **Total** | 575,061 | 100.00% |

**Class Imbalance:**
- **Ratio:** 33.15:1 (normal:anomaly)
- **Implication:** Highly imbalanced dataset, requires careful evaluation metrics (precision, recall, F1, PR-AUC)

### 2.6 Trace Characteristics

- **Trace Definition:** Logs grouped by block ID (e.g., `blk_-1608999687919862906`)
- **Trace Length:** Variable (1 to hundreds of events per block)
- **Anomaly Type:** Block-level operational failures (e.g., replication failure, corrupted block)

### 2.7 Use in Literature

**Most Cited Papers Using HDFS_v1:**

| Paper | Year | Venue | F1 Score (HDFS) |
|-------|------|-------|-----------------|
| DeepLog | 2017 | CCS | 0.96 |
| LogAnomaly | 2019 | IJCAI | 0.95 |
| LogBERT | 2021 | IJCNN | 0.96 |
| LogFormer | 2024 | AAAI | 0.98 |
| LightAD | 2024 | ICSE | **0.9990** |

---

## 3. BGL Dataset

### 3.1 Basic Information

| Property | Value |
|----------|-------|
| **Source** | BlueGene/L supercomputer at LLNL |
| **System Scale** | 131,072 processors, 32,768 GB RAM |
| **Collection Period** | June 2005 (1 month) |
| **Total Log Lines** | 4,747,963 lines |
| **File Size** | 720 MB (raw log) |
| **Labeling Method** | Alert category tags (first column) |

### 3.2 Log Structure

**Raw Log Format:**
```
- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO instruction cache parity error corrected
```

**Fields:**
- **Alert Indicator:** `-` (non-alert) or category tag (alert)
- **Unix Timestamp:** `1117838570`
- **Date:** `2005.06.03`
- **Location:** `R02-M1-N0-C:J12-U11` (rack-midplane-node-chip identifier)
- **Full Timestamp:** `2005-06-03-15.42.50.363779`
- **Component:** `RAS KERNEL`, `APP`, etc.
- **Severity:** `INFO`, `WARNING`, `SEVERE`, `ERROR`, `FATAL`
- **Message:** Variable content describing the event

### 3.3 Label Distribution

**Alert vs Non-Alert:**

| Label | Indicator | Count (approx.) | Percentage |
|-------|-----------|-----------------|------------|
| **Non-Alert** | `-` | ~4,399,503 | 92.66% |
| **Alert** | Tag (not `-`) | ~348,460 | 7.34% |

**Alert Categories (examples):**
- Hardware errors (instruction cache parity error)
- Communication failures
- Kernel errors
- Application errors

**Class Imbalance:**
- **Ratio:** 12.6:1 (non-alert:alert)
- **More Balanced** than HDFS_v1, but still imbalanced

### 3.4 Sequential Nature

- **No explicit trace grouping** (unlike HDFS block IDs)
- **Sequential messages** from different system components
- **Temporal dependencies** important for anomaly detection
- **Window-based processing** commonly used (e.g., sliding window of 20 messages)

### 3.5 Challenges

1. **Interleaved logs** from 131K+ processors
2. **High volume** of INFO messages (noise)
3. **Temporal dependencies** across messages
4. **Variable message length** and structure

### 3.6 Use in Literature

**Most Cited Papers Using BGL:**

| Paper | Year | Venue | F1 Score (BGL) |
|-------|------|-------|----------------|
| DeepLog | 2017 | CCS | 0.78 |
| LogAnomaly | 2019 | IJCAI | 0.96 |
| LogBERT | 2021 | IJCNN | 0.93 |
| LogFormer | 2024 | AAAI | 0.97 |
| LightAD | 2024 | ICSE | **0.9802** |

---

## 4. Comparative Analysis

### 4.1 Key Differences

| Aspect | HDFS_v1 | BGL |
|--------|---------|-----|
| **Domain** | Distributed file system | HPC supercomputer |
| **Scale** | 11.2M lines, 575K traces | 4.7M lines, sequential |
| **Grouping** | Block-level traces | No explicit grouping |
| **Templates** | 29 unique types | ~300+ unique types |
| **Anomaly Ratio** | 2.93% (highly imbalanced) | 7.34% (more balanced) |
| **Temporal** | Less critical (block-based) | Highly critical (sequential) |
| **Anomaly Type** | Block failures | Hardware/software errors |
| **Message Length** | Medium (60-120 chars) | Long (100-200 chars) |

### 4.2 Why Both Datasets?

1. **Domain Diversity:**
   - HDFS = distributed storage (cloud systems)
   - BGL = HPC (scientific computing)

2. **Different Detection Challenges:**
   - HDFS = trace-level classification (block anomalies)
   - BGL = sequence-level detection (temporal patterns)

3. **Complementary Evaluation:**
   - HDFS tests block-based reasoning
   - BGL tests sequential pattern learning

4. **Literature Coverage:**
   - Both are **de facto standards** in log anomaly detection
   - 90%+ of papers use at least one of these

---

## 5. Data Quality Considerations

### 5.1 HDFS_v1 Quality

**Strengths:**
- ✅ Well-structured blocks with clear boundaries
- ✅ High-quality ground truth (manual labeling with rules)
- ✅ Preprocessed data available (saves parsing effort)
- ✅ Consistent timestamp format
- ✅ 29 templates easily interpretable

**Limitations:**
- ⚠️ Single-day collection (limited temporal diversity)
- ⚠️ Highly imbalanced (2.93% anomalies)
- ⚠️ Private cloud environment (may not generalize to production)
- ⚠️ 2008 data (older Hadoop version)

### 5.2 BGL Quality

**Strengths:**
- ✅ One-month collection (more temporal diversity)
- ✅ Large scale (131K processors)
- ✅ Real production system logs
- ✅ Multiple alert categories (rich failure types)
- ✅ More balanced anomaly ratio (7.34%)

**Limitations:**
- ⚠️ No explicit trace grouping (needs windowing strategy)
- ⚠️ 2005 data (very old)
- ⚠️ HPC-specific (may not generalize to cloud/web systems)
- ⚠️ Interleaved logs complicate pattern learning

---

## 6. Preprocessing Requirements

### 6.1 Standard Pipeline (Both Datasets)

```
Raw Logs
   ↓
1. Log Parsing (Drain)
   ↓ (extract templates)
2. Event Extraction
   ↓ (tokenize, map to EventIDs)
3. Sequence Construction
   ↓ (group by block/window)
4. Feature Engineering
   ↓ (count matrix / embeddings)
5. Train/Val/Test Split
   ↓
Ready for Anomaly Detection
```

### 6.2 HDFS-Specific Steps

- **Grouping:** Use block IDs from log messages
- **Sequence:** Chronological order of events per block
- **Features:** Event count vector (29-dim) or sequence embeddings

### 6.3 BGL-Specific Steps

- **Windowing:** Sliding window (e.g., 20 consecutive messages)
- **Session:** Optional grouping by component/location
- **Features:** Sequence of template IDs or semantic embeddings

---

## 7. Evaluation Metrics

### 7.1 Why Not Accuracy?

Given class imbalance (97% normal in HDFS, 93% in BGL):
- **Accuracy is misleading:** A trivial "always predict normal" classifier achieves 97% accuracy on HDFS!
- **Need metrics robust to imbalance**

### 7.2 Standard Metrics for Log Anomaly Detection

| Metric | Formula | Use Case |
|--------|---------|----------|
| **Precision** | TP/(TP+FP) | How many predicted anomalies are correct? |
| **Recall** | TP/(TP+FN) | How many actual anomalies are detected? |
| **F1 Score** | 2×P×R/(P+R) | **PRIMARY METRIC** (harmonic mean) |
| **PR-AUC** | Area under P-R curve | Threshold-independent, robust to imbalance |
| **FPR** | FP/(FP+TN) | False positive rate (operational cost) |

**Consensus in Literature:**
- **F1 Score** is the most reported metric (comparable across papers)
- **PR-AUC** gaining adoption (better for imbalanced data)
- **Accuracy** almost never reported

### 7.3 Confusion Matrix Example (HDFS)

For a hypothetical classifier on HDFS test set (100K blocks):

|  | Predicted Normal | Predicted Anomaly |
|--|------------------|-------------------|
| **Actual Normal** | 96,000 (TN) | 1,000 (FP) |
| **Actual Anomaly** | 100 (FN) | 2,900 (TP) |

**Metrics:**
- Precision = 2,900/(2,900+1,000) = 0.744
- Recall = 2,900/(2,900+100) = 0.967
- F1 = 2×0.744×0.967/(0.744+0.967) = **0.842**
- Accuracy = (96,000+2,900)/100,000 = 0.989 ⚠️ Misleading!

---

## 8. Implications for Thesis

### 8.1 Chapter 2 (Background)

**Section 2.2: Log Data Characteristics**
- Use Tables 4.1 (HDFS) and 4.3 (BGL) for basic stats
- Use Table 4.4 for comparative analysis
- Explain why both datasets are needed

### 8.2 Chapter 3 (Methodology)

**Section 3.2: Datasets**
- Reference this analysis for dataset description
- Detail preprocessing pipeline (Section 6.1)
- Justify train/val/test split ratios

**Section 3.4: Evaluation Metrics**
- Use Section 7.2 to justify metric selection
- Explain why F1 and PR-AUC are primary metrics

### 8.3 Experimental Design

**Key Decisions:**
- ✅ Use **LogHub preprocessed data** for HDFS (saves parsing time)
- ✅ Parse BGL with **Drain** (depth=4, st=0.5, same as LogHub)
- ✅ Use **5-fold cross-validation** or **60/20/20 split**
- ✅ Report **mean±std** across 5 seeds for reproducibility
- ✅ Include **confusion matrices** for best models

---

## 9. References

### 9.1 Original Dataset Papers

**HDFS_v1:**
- Wei Xu, Ling Huang, Armando Fox, David Patterson, Michael Jordan. "Detecting Large-Scale System Problems by Mining Console Logs." SOSP 2009.

**BGL:**
- Adam J. Oliner, Jon Stearley. "What Supercomputers Say: A Study of Five System Logs." DSN 2007.

### 9.2 LogHub Repository

- Jieming Zhu, Shilin He, Pinjia He, Jinyang Liu, Michael R. Lyu. "Loghub: A Large Collection of System Log Datasets for AI-driven Log Analytics." ISSRE 2023.
- **URL:** https://github.com/logpai/loghub

### 9.3 Drain Parser

- Pinjia He, Jieming Zhu, Zibin Zheng, Michael R. Lyu. "Drain: An Online Log Parsing Approach with Fixed Depth Tree." ICWS 2017.

---

## 10. Summary Table

| Property | HDFS_v1 | BGL |
|----------|---------|-----|
| **Lines** | 11.2M | 4.7M |
| **Size** | 1.5 GB | 720 MB |
| **Traces/Windows** | 575K blocks | ~237K windows (20-msg) |
| **Templates** | 29 | ~300+ |
| **Anomaly %** | 2.93% | 7.34% |
| **Domain** | Distributed storage | HPC system |
| **Year** | 2008 | 2005 |
| **Labeling** | Block-level rules | Alert tags |
| **Challenge** | High imbalance | Sequential dependencies |
| **Best F1 (2024)** | 0.9990 (LightAD) | 0.9802 (LightAD) |

---

**Status:** ✅ TASK 1.3 Complete  
**Next:** TASK 1.4 — ACM SIGSOFT Research Checklist  
**Updated:** 2026-12-17
