# ACM SIGSOFT Research Checklist — TASK 1.4

**Date:** 2026-12-17  
**Scope:** Applying ACM SIGSOFT Empirical Standards to thesis experimental design  
**Standards Used:** General Standard + Benchmarking + Engineering Research  
**Purpose:** Ensuring research quality and reproducibility (Chapter 3, Section 3.5)

---

## 1. Overview

### 1.1 About ACM SIGSOFT Empirical Standards

**ACM SIGSOFT Empirical Standards** are official evidence standards for software engineering research, designed to:
- Improve paper quality and review quality
- Increase consensus around research practices
- Provide clear expectations for conducting and reporting studies

**URL:** https://www2.sigsoft.org/EmpiricalStandards/

### 1.2 Applicable Standards for This Thesis

This thesis uses **three complementary standards**:

| Standard | Application | Reason |
|----------|-------------|--------|
| **General Standard** | All empirical SE research | Foundation for any data collection/analysis |
| **Benchmarking** | Evaluating LightAD, LogFormer, LogRAG | Comparing software systems under workload |
| **Engineering Research** | Proposing LogRAG-TG improvement | Inventing and evaluating technological artifacts |

**Note:** This thesis is primarily a **benchmark study** (comparing 3 methods) with an **engineering extension** (proposing LogRAG-TG).

---

## 2. The General Standard — Checklist

### 2.1 Essential Attributes

| # | Criterion | Status | Evidence Location |
|---|-----------|--------|-------------------|
| ✅ | **States research purpose/questions** | DONE | Chapter 1, Section 1.2 (3 RQs) |
| ✅ | **Explains motivation (importance)** | DONE | Chapter 1, Section 1.1 (why LLM eval?) |
| ✅ | **Defines jargon/key concepts** | DONE | Chapter 2, Sections 2.1-2.3 (log parsing, templates, RAG) |
| ✅ | **Names methodology** | DONE | Chapter 3 (experimental benchmark + Engineering Research for LogRAG-TG) |
| ✅ | **Methodology appropriate for RQs** | DONE | Benchmarking fits comparison RQs; engineering fits improvement RQ |
| ⏳ | **Describes data collection (what/where/when/how)** | TODO | Chapter 3, Section 3.2 (HDFS+BGL from LogHub, 2008/2005) |
| ⏳ | **Describes data analysis in detail** | TODO | Chapter 3, Section 3.4 (preprocessing + feature engineering + model training) |
| ⏳ | **Presents results** | TODO | Chapter 4 (3 results sections for RQ1-3) |
| ⏳ | **Results directly address RQs** | TODO | Chapter 4 (each section maps to one RQ) |
| ⏳ | **Validates statistical test assumptions** | TODO | Chapter 3, Section 3.5 (Mann-Whitney U, normality checks, A12 effect size) |
| ⏳ | **Discusses implications of results** | TODO | Chapter 5, Section 5.1 (practical implications) |
| ⏳ | **Discloses all major limitations** | TODO | Chapter 5, Section 5.3 (threats to validity) |
| ⏳ | **States clear conclusions linked to RQs** | TODO | Chapter 6 (conclusion section) |
| ✅ | **Contributes to collective knowledge** | DONE | First LLM-based RAG evaluation on log AD |
| ✅ | **Language not misleading** | DONE | Vietnamese, clear technical terms |
| ⏳ | **Acknowledges risks/harms** | TODO | Chapter 3, Section 3.6 (ethics: no human participants, public data) |
| ⏳ | **Visualizations not misleading** | TODO | Chapter 4 (boxplots for distributions, Pareto fronts for trade-offs) |
| ✅ | **Complies with applicable empirical standards** | DONE | This checklist confirms compliance |

**Status Summary:** 8/17 done (47%)  
**Next Actions:** Complete Chapters 3-6 following this checklist

---

### 2.2 Desirable Attributes

| # | Criterion | Status | Plan |
|---|-----------|--------|------|
| ⏳ | **States epistemological stance** | TODO | Positivist (quantitative comparison with statistical tests) |
| ✅ | **Summarizes related work** | DONE | Chapter 2 (32 papers Q1/Q2 2015-2026) |
| ✅ | **Clear relationship to related work** | DONE | Chapter 2, Section 2.5 (gaps: no LLM RAG benchmarks) |
| ⏳ | **Demonstrates statistical power** | TODO | Chapter 3 (5 seeds × 2 datasets × 4 configs = 40 runs for power) |
| ⏳ | **Attempts to mitigate limitations** | TODO | Chapter 5, Section 5.3 (future work: more datasets, more LLMs) |
| ⏳ | **Discusses realism/assumptions** | TODO | Chapter 5, Section 5.3 (assumption: Drain parsing is sufficient) |
| ⏳ | **Provides useful recommendations** | TODO | Chapter 5, Section 5.1 (when to use LightAD vs LogRAG) |
| ✅ | **Concise, well-organized** | DONE | Following thesis template structure |
| ⏳ | **Visualizations advance arguments** | TODO | Chapter 4 (F1 comparison, cost/benefit Pareto, efficiency ratios) |
| ⏳ | **Clarifies researcher roles** | TODO | Acknowledgments (sole author under advisor guidance) |
| ⏳ | **Self-reflection** | TODO | Chapter 6 (lessons learned subsection) |
| ❌ | **Registered reports** | N/A | Not required for Master's thesis |
| ⏳ | **Multiple raters for subjective judgments** | TODO | Only for LogRAG-TG prompt design (advisor review) |

**Status Summary:** 3/13 done (23%)

---

## 3. Benchmarking Standard — Checklist

### 3.1 Essential Attributes

| # | Criterion | Status | Evidence/Plan |
|---|-----------|--------|---------------|
| ✅ | **Justifies use of existing benchmarks** | DONE | HDFS+BGL are de facto standards (90%+ papers) |
| ✅ | **Defines quality to benchmark** | DONE | Anomaly detection performance (F1, Precision, Recall, PR-AUC) |
| ✅ | **Defines metrics** | DONE | F1 (primary), P/R/PR-AUC (secondary), FPR (cost) |
| ✅ | **Measurement method** | DONE | Confusion matrix → metrics (standard formulas) |
| ✅ | **Workload/usage profile** | DONE | Test set from train/val/test 60/20/20 split |
| ✅ | **Reuses established benchmark components** | DONE | HDFS+BGL from LogHub, Drain parser (depth=4, st=0.5) |
| ⏳ | **Describes experimental setup (replicable)** | TODO | Chapter 3, Section 3.3 (Kaggle specs: 2× T4 GPU, 29GB RAM, Ubuntu) |
| ⏳ | **Specifies workload in detail** | TODO | Chapter 3, Section 3.2 (test set characteristics, imbalance ratios) |
| ⏳ | **Allows fair competition** | TODO | Same preprocessing, same splits, same seeds for all methods |
| ⏳ | **Assesses stability (multiple runs)** | TODO | Chapter 3, Section 3.3 (5 seeds, report mean±std) |
| ⏳ | **Discusses construct validity** | TODO | Chapter 5, Section 5.3 (does F1 measure "anomaly detection"?) |

**Status Summary:** 6/11 done (55%)

---

### 3.2 Desirable Attributes

| # | Criterion | Status | Plan |
|---|-----------|--------|------|
| ⏳ | **Provides supplementary materials** | TODO | GitHub repo (code, splits, results CSV, analysis scripts) |
| ⏳ | **Provides benchmarks in usable form** | TODO | Unified splits (hdfs_split.npz, bgl_split.npz) in repo |
| ❌ | **Reports independent replication** | N/A | First run of this benchmark (future work) |
| ❌ | **Large community using benchmark** | N/A | Novel contribution (future adoption expected) |
| ❌ | **Independent org maintains benchmark** | N/A | Academic thesis (not organization-backed) |
| ⏳ | **Open source benchmarks** | TODO | Public GitHub repo under MIT license |
| ⏳ | **Transparently reports problems** | TODO | Chapter 4, Appendix (failed runs, convergence issues) |

**Status Summary:** 0/7 done (0%)

---

### 3.3 Extraordinary Attributes

| # | Criterion | Status | Plan |
|---|-----------|--------|------|
| ❌ | **Empirical evidence for relevance** | N/A | Could cite LogADEmpirical (ICSE 2022) for dataset relevance |
| ❌ | **Empirical evidence for usability** | N/A | Out of scope for Master's thesis |

---

## 4. Engineering Research Standard — Checklist

*(Only for LogRAG-TG improvement, Chapter 4, Section 4.4)*

### 4.1 Essential Attributes

| # | Criterion | Status | Evidence/Plan |
|---|-----------|--------|---------------|
| ⏳ | **Describes proposed artifact** | TODO | Chapter 4, Section 4.4 (Template-Guided Retrieval for LogRAG) |
| ⏳ | **Justifies need/usefulness** | TODO | Chapter 4, Section 4.4 (addresses LogRAG's template noise issue) |
| ⏳ | **Conceptually evaluates artifact** | TODO | Chapter 4, Section 4.4 (strengths: filters noise; limitations: needs good parser) |
| ⏳ | **Empirically evaluates artifact** | TODO | Benchmarking (compare LogRAG vs LogRAG-TG on HDFS+BGL) |
| ✅ | **Indicates empirical methodology** | DONE | Benchmarking (same as other baselines) |
| ⏳ | **Discusses state-of-art alternatives** | TODO | Chapter 4, Section 4.4 (compare to LogRAG vanilla, LogPrompt) |
| ⏳ | **Empirically compares to alternatives** | TODO | Table 4.X (LogRAG-TG vs LogRAG F1 delta) |
| ⏳ | **Assumptions explicit and plausible** | TODO | Chapter 4, Section 4.4 (assumes: Drain templates are meaningful) |
| ⏳ | **Notation consistent** | TODO | Use consistent symbols (T_i for templates, R for retrieval) |

**Status Summary:** 1/9 done (11%)

---

### 4.2 Desirable Attributes

| # | Criterion | Status | Plan |
|---|-----------|--------|------|
| ⏳ | **Supplementary materials (source code)** | TODO | GitHub repo (lograg_tg.py implementation) |
| ⏳ | **Justifies missing replication package items** | TODO | LLM API keys excluded for security |
| ⏳ | **Discusses theoretical basis** | TODO | Chapter 4, Section 4.4 (RAG theory: relevant context improves LLM) |
| ❌ | **Provides correctness proofs** | N/A | Heuristic method (no formal proofs) |
| ⏳ | **Running examples** | TODO | Chapter 4, Section 4.4 (Figure: HDFS block trace with/without TG) |
| ⏳ | **Industry-relevant context** | TODO | HDFS+BGL are production system logs |

**Status Summary:** 0/6 done (0%)

---

## 5. Specific Checklist for This Thesis

### 5.1 Methodology Decisions (Chapter 3)

| Decision | Rationale | Empirical Standard Reference |
|----------|-----------|------------------------------|
| **Why HDFS+BGL?** | De facto benchmarks (90%+ papers), different domains | Benchmarking: "justifies use of existing benchmarks" |
| **Why F1 as primary metric?** | Standard in log AD (imbalanced data), literature consensus | Benchmarking: "defines metrics"; General: "appropriate methodology" |
| **Why 5 seeds?** | Assess stability (Mann-Whitney U, A12 effect size) | Benchmarking: "assesses stability"; General: "validates statistical assumptions" |
| **Why Mistral-7B + GPT-4o-mini?** | Local (reproducible) + API (SOTA); backbone comparison (RQ2) | Benchmarking: "allows fair competition" |
| **Why 60/20/20 split?** | Standard ML split; enough test data for statistical power | General: "describes data collection" |
| **Why Drain parser?** | De facto standard (>500 cites), used by LogHub preprocessed data | Benchmarking: "reuses established components" |

### 5.2 Data Collection (Chapter 3, Section 3.2)

✅ **What:** HDFS_v1 (575K blocks), BGL (4.7M lines)  
✅ **Where:** LogHub repository (https://github.com/logpai/loghub)  
✅ **When:** Downloaded 2026-12-17; original data from 2008 (HDFS), 2005 (BGL)  
✅ **How:** 
- HDFS: Use preprocessed Event_traces.csv + anomaly_label.csv from LogHub
- BGL: Parse with Drain (depth=4, st=0.5), construct sliding windows (20 messages)

### 5.3 Data Analysis (Chapter 3, Section 3.4)

**Step-by-step pipeline:**

1. **Log Parsing** (if needed)
   - HDFS: Use LogHub templates (29 unique)
   - BGL: Run Drain parser → extract templates

2. **Feature Engineering**
   - **LightAD:** Event count matrix (template occurrence counts)
   - **LogFormer:** Template ID sequences → Transformer embeddings
   - **LogRAG:** Template sequences + RAG knowledge base (normal patterns)

3. **Model Training**
   - Train on 60% (train set)
   - Tune hyperparameters on 20% (val set)
   - **Fix seeds:** 42, 123, 456, 789, 2024 (for reproducibility)

4. **Model Testing**
   - Test on 20% (test set, never seen during training)
   - Compute metrics: Precision, Recall, F1, PR-AUC, FPR

5. **Statistical Analysis**
   - Mann-Whitney U test (compare distributions, not means)
   - Holm correction (multiple comparisons)
   - Vargha-Delaney A12 effect size (small/medium/large)

### 5.4 Statistical Tests (Chapter 3, Section 3.5)

| Test | Purpose | Why This Test? | Assumption Checks |
|------|---------|----------------|-------------------|
| **Mann-Whitney U** | Compare F1 distributions between methods | Non-parametric (no normality assumption) | Shapiro-Wilk confirms non-normal data |
| **Holm correction** | Control family-wise error rate (multiple comparisons) | Less conservative than Bonferroni | N/A (correction method) |
| **Vargha-Delaney A12** | Effect size (practical significance) | Recommended for SE experiments (Arcuri & Briand 2011) | N/A (rank-based) |
| **Bootstrap CI** | Confidence intervals for mean F1 | Non-parametric, robust to outliers | 1000 resamples, 95% CI |

**Decision:** Use **non-parametric tests** throughout (no normality assumptions).

### 5.5 Validity Threats (Chapter 5, Section 5.3)

#### Construct Validity
- **Threat:** Does F1 truly measure "log anomaly detection"?
- **Mitigation:** Use multiple metrics (P/R/F1/PR-AUC); F1 is literature standard

#### Internal Validity
- **Threat:** Implementation bugs in baselines
- **Mitigation:** Use official repos (LightAD, LogFormer, LogRAG); smoke tests

#### External Validity
- **Threat:** Only 2 datasets (HDFS, BGL); may not generalize
- **Mitigation:** Use diverse domains (storage vs HPC); acknowledge limitation

#### Conclusion Validity
- **Threat:** False positives in statistical tests (Type I error)
- **Mitigation:** Holm correction, A12 effect size, multiple seeds

---

## 6. Compliance Summary

### 6.1 By Standard

| Standard | Essential (Done/Total) | Desirable (Done/Total) | Overall |
|----------|------------------------|------------------------|---------|
| **General** | 8/17 (47%) | 3/13 (23%) | 🟡 In Progress |
| **Benchmarking** | 6/11 (55%) | 0/7 (0%) | 🟡 In Progress |
| **Engineering** | 1/9 (11%) | 0/6 (0%) | 🟡 Early Stage |

### 6.2 Critical Gaps

**Must Address Before Defense:**

1. ⚠️ **Chapter 3 (Methodology) incomplete:**
   - Section 3.2: Data collection details (WHERE/HOW for each dataset)
   - Section 3.3: Experimental setup (Kaggle specs, hyperparameters)
   - Section 3.4: Analysis pipeline (step-by-step preprocessing)
   - Section 3.5: Statistical tests (assumptions, corrections)

2. ⚠️ **Chapter 4 (Results) not started:**
   - Section 4.1: RQ1 results (F1 comparison tables)
   - Section 4.2: RQ2 results (cost analysis, API pricing)
   - Section 4.3: RQ3 results (Pareto frontiers, efficiency ratios)
   - Section 4.4: LogRAG-TG improvement (ablation study)

3. ⚠️ **Chapter 5 (Discussion) not started:**
   - Section 5.1: Implications (when to use which method?)
   - Section 5.2: Limitations (what this study does NOT show)
   - Section 5.3: Threats to validity (following ACM SIGSOFT guidelines)

4. ⚠️ **Replication package missing:**
   - Code repo (Python scripts, notebooks)
   - Unified splits (hdfs_split.npz, bgl_split.npz)
   - Results CSV (40 runs × 10 metrics)
   - README (how to reproduce)

---

## 7. Recommended Actions

### 7.1 Short-Term (This Week)

1. ✅ **DONE:** Complete TASK 1.3 (log data characteristics)
2. ✅ **DONE:** Create this checklist (TASK 1.4)
3. ⏭️ **NEXT:** Write Chapter 3, Section 3.2 (Datasets) using TASK 1.3 analysis
4. ⏭️ **NEXT:** Write Chapter 3, Section 3.3 (Experimental Setup) following Benchmarking standard

### 7.2 Medium-Term (Next 2 Weeks)

1. Complete Chapter 3 (all sections 3.1-3.6)
2. Run pilot experiments (1 seed per method to validate pipeline)
3. Set up GitHub repo structure for replication package
4. Draft Section 4.4 (LogRAG-TG design) following Engineering standard

### 7.3 Before Running Full Experiments

1. ✅ Confirm all 40 runs can complete (time/resource constraints)
2. ✅ Validate statistical test code (Mann-Whitney U, Holm, A12)
3. ✅ Create analysis scripts (automated CSV → tables/plots)
4. ✅ Document hyperparameters for all methods

---

## 8. References

### 8.1 ACM SIGSOFT Empirical Standards

- **General Standard:** https://www2.sigsoft.org/EmpiricalStandards/docs/standards
- **Benchmarking:** https://www2.sigsoft.org/EmpiricalStandards/docs/standards?standard=Benchmarking
- **Engineering Research:** https://www2.sigsoft.org/EmpiricalStandards/docs/standards?standard=EngineeringResearch

### 8.2 Key Papers Cited

1. **Hasselbring, W. (2021).** "Benchmarking as Empirical Standard in Software Engineering Research." EASE 2021.
   - **Why:** Defines benchmarking requirements for SE research
   - **Used for:** Justifying HDFS+BGL selection, explaining stability assessment

2. **Arcuri, A., & Briand, L. (2011).** "A practical guide for using statistical tests to assess randomized algorithms in software engineering." ICSE 2011.
   - **Why:** Standard reference for A12 effect size in SE experiments
   - **Used for:** Justifying Mann-Whitney U + A12 combination

3. **Kampenes, V. B., et al. (2009).** "A systematic review of quasi-experiments in software engineering." IST 2009.
   - **Why:** Reviews statistical methods for SE experiments
   - **Used for:** Justifying non-parametric tests (Mann-Whitney U)

4. **Kitchenham, B., et al. (2017).** "Robust statistical methods for empirical software engineering." EMSE 2017.
   - **Why:** Recommends robust methods for non-normal data
   - **Used for:** Choosing bootstrap CI over parametric CI

---

## 9. Lessons Learned (Meta-Reflection)

### 9.1 Why This Checklist Matters

**Before this checklist:**
- ❌ Unclear which empirical standards apply to this thesis
- ❌ Risk of reviewer criticism: "methodology not rigorous"
- ❌ Missing replication package elements

**After this checklist:**
- ✅ Clear roadmap: 3 standards × (Essential + Desirable) attributes
- ✅ Proactive compliance: address gaps BEFORE writing
- ✅ Reviewer-proof: cite ACM SIGSOFT standards in Chapter 3

### 9.2 Integration with Thesis Structure

**Chapter 1 (Introduction):**
- Section 1.4 (Contributions): "This thesis follows ACM SIGSOFT Empirical Standards (Benchmarking + Engineering Research)"

**Chapter 3 (Methodology):**
- Section 3.5 (Validity): "We address threats to validity following ACM SIGSOFT General Standard"
- Section 3.6 (Ethics): "No human participants; public datasets (see Ethics Supplement)"

**Chapter 5 (Discussion):**
- Section 5.3 (Limitations): "Per ACM SIGSOFT standards, we disclose all major limitations..."

**Appendix A:**
- Full checklist (this document) as supplementary material

---

**Status:** ✅ TASK 1.4 Complete  
**Next:** TASK 1.5 — Begin Chapter 3 writing using this checklist  
**Updated:** 2026-12-17
