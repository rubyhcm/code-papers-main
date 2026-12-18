# Taxonomy of Log Anomaly Detection Methods

> **Purpose:** Categorize log anomaly detection methods into methodological families for comprehensive overview.  
> **Date:** 2026-12-17  
> **Status:** Draft v2
> 
> **Note:** This taxonomy includes:
> - **24 methods from our literature review** (see `literature/03_literature_review.md`)
> - **8 additional well-known methods** for comprehensive coverage (DeepLog, LogAnomaly, LogRobust, PCA, Invariants Mining, LogCluster, etc.)
> - **1 proposed method** (LogRAG-TG, our ND4 contribution)
> 
> The literature review focuses on **recent Q1/Q2 papers (2020-2025)**, while this taxonomy includes foundational/classical methods for historical context and comparison.

---

## 1. Overview

Log anomaly detection (LogAD) methods can be classified by their core technique:

1. **Classical Machine Learning** (Pre-DL era, ~2009–2017): 5 methods
2. **Deep Learning: Sequential Models** (RNN/LSTM, 2017–2024): 14 methods
3. **Deep Learning: Graph-based** (Graph Neural Networks, 2019–2025): 6 methods
4. **Deep Learning: Transformer-based** (Attention mechanisms, 2021–2025): 10 methods
5. **Large Language Models & RAG** (LLM/RAG, 2023–2025): 5 methods

**Total: 35 published methods + 1 proposed (LogRAG-TG) = 36 entries**

**Coverage:**
- **24 methods from Q1/Q2 literature review** (2020-2025 focus)
- **10 foundational methods** for historical context (DeepLog, PCA, etc.)
- **1 proposed improvement** (LogRAG-TG for ND4)

---

## 2. Classical Machine Learning (≥5 papers)

### 2.1 Principal Component Analysis (PCA)

**Representative:** Xu et al. (2009) - *Detecting large-scale system problems by mining console logs*

**Approach:**
- Extract event count vectors from log sequences
- Apply PCA to find principal components of normal behavior
- Anomalies = high reconstruction error

**Datasets:** Console logs from large-scale systems

**Metrics:** Detection rate, False Positive Rate

**Limitations:**
- Linear assumption (cannot model complex patterns)
- Manual feature engineering required
- Poor on sequential dependencies

---

### 2.2 Invariants Mining

**Representative:** Lou et al. (2010) - *Mining invariants from console logs for system problem detection*

**Approach:**
- Mine co-occurrence invariants between log events (e.g., "Event A always follows Event B")
- Build invariant graph
- Violations → anomalies

**Datasets:** System console logs

**Metrics:** Precision, Recall

**Limitations:**
- Cannot handle noisy logs (requires exact matches)
- Struggles with rare events
- Not scalable to large template vocabularies

---

### 2.3 LogCluster

**Representative:** Lin et al. (2016) - *Log clustering based problem identification for online service systems*

**Approach:**
- Clustering log sequences by edit distance
- Normal clusters learned from training data
- New sequences assigned to clusters; outliers = anomalies

**Datasets:** HDFS, BGL (early versions)

**Metrics:** F1, Precision, Recall

**Limitations:**
- Fixed-size windows lose temporal context
- Edit distance doesn't capture semantic similarity
- High false positives on unseen-but-normal patterns

---

### 2.4 LightAD (Target baseline)

**Representative:** Yu et al. (ICSE 2024) - *Deep Learning or Classical Machine Learning? An Empirical Study on Log-Based Anomaly Detection* (DOI: `10.1145/3597503.3623308`)

**Approach (Supervised):**
- **Block-wise logs (HDFS):** Tokenize messages by space, remove digit-containing tokens (or Drain templates in our unified baseline), group by `BlockId` into raw event-count vectors, and train supervised classical classifiers: **KNN (k=1)** (de-duplicated training set + prediction cache), **Decision Tree (DT)**, and **SLFN** (1-hidden-layer MLP, 25 hidden units).
- **Message-wise supercomputer logs (BGL):** Remove digit-containing tokens per line (no Drain) and run **`semantics_match`** (1-NN with Jaccard distance `1 - |A ∩ B| / |A ∪ B|` on token sets; aggregated line → 20s/10s window under D1). In our unified benchmark, we also evaluate Drain count-vector `knn`/`dt`/`slfn` on BGL for fair cross-method comparison and RQ4 template-drift ablation.
- Also proposes Bayesian hyperparameter tuning (`ModelGain`) balancing F1, training time, and inference time.

**Datasets (in original paper):**
- HDFS (11.18M lines / 575K blocks, 8:2 random split), BGL (4.75M lines, 8:2 chronological), Thunderbird, Spirit, Liberty.

**Reported Metrics (original paper, Table 2):**
- HDFS: **DT** F1=0.9990 (P=0.9988, R=0.9991), **KNN (k=1)** F1=0.9988 (P=0.9986, R=1.0000), **SLFN** F1=0.9962 (P=0.9962, R=0.9962)
- BGL: **KNN (`semantics_match`)** F1=0.9802 (P=0.9747, R=0.9858); DT & SLFN marked N/A in original paper

**Code:** https://github.com/BoxiYu/LightAD

**Advantages:**
- Extremely fast training/inference (milliseconds–seconds on CPU, no GPU required)
- Strong accuracy on both HDFS (0.999) and BGL (`semantics_match`: 0.9665 on our harder 70/15/15 split)
- Low memory footprint (~1 GB RAM)

**Limitations:**
- Supervised (requires labeled `y_train` anomalies)
- Event-count vectors ignore event sequence order and suffer severe recall drop under template drift (e.g., BGL chronological split: 83.5% of anomalous test windows contain unseen Drain templates → DT F1 drops to 0.5117 vs. 0.9665 with `semantics_match`)
- Original `semantics_match` implementation relies on slow Python `eval()` loops (resolved via sparse CSR matrix vectorization in our runner)

---

### 2.5 SemPCA

**Representative:** Zhou et al. (2021) - *SemPCA: Semantic principal component analysis for multivariate process monitoring*

**Approach:**
- Semantic-aware feature extraction (not just counts)
- PCA on enhanced features
- Anomaly score from reconstruction error

**Datasets:** Process monitoring logs

**Metrics:** F1, AUC

**Limitations:**
- Still linear (PCA bottleneck)
- Requires domain knowledge for semantic features

---

## 3. Deep Learning: Sequential Models (≥14 papers)

### 3.1 DeepLog (CCS'17)

**Representative:** Du et al. (2017) - *DeepLog: Anomaly detection and diagnosis from system logs through deep learning*

**Approach:**
- **LSTM** to model log sequence (next-template prediction)
- Anomaly = actual template not in top-K predictions
- Execution path anomaly detection

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.950
- BGL: F1=0.959

**Innovations:**
- First DL model for LogAD
- Leverages sequential patterns

**Limitations:**
- Fixed window size (loses long-term context)
- Top-K threshold sensitive
- Vanilla LSTM (no attention)

---

### 3.2 LogAnomaly (IJCAI'19)

**Representative:** Meng et al. (2019) - *LogAnomaly: Unsupervised detection of sequential and quantitative anomalies*

**Approach:**
- **LSTM** + template embeddings
- **Semantic vectors** (word2vec on parameters)
- Detects both sequential anomalies (unexpected template) and quantitative anomalies (unusual parameter values)

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.964
- BGL: F1=0.971

**Innovations:**
- Parameter-aware (not just templates)
- Dual detection (sequential + quantitative)

**Limitations:**
- Requires parsed parameters (more complex preprocessing)
- Slower than count-based methods

---

### 3.3 LogRobust (FSE'19)

**Representative:** Zhang et al. (2019) - *Robust log-based anomaly detection on unstable log data*

**Approach:**
- Attention-based Bi-LSTM
- **Semantic embeddings** (word2vec) for template representations
- Robust to log template drift (changing templates over time)

**Datasets:** HDFS, BGL, Spirit (proprietary)

**Reported Metrics:**
- HDFS: F1=0.968
- BGL: F1=0.961

**Innovations:**
- Handles evolving log schemas
- Attention mechanism improves interpretability

**Limitations:**
- Still struggles with rare templates (long-tail distribution)

---

### 3.4 PLELog (ICSE'21)

**Representative:** Yang et al. (2021) - *Semi-supervised log-based anomaly detection via probabilistic label estimation*

**Approach:**
- **LSTM** with **probabilistic label estimation** (pseudo-labeling)
- Semi-supervised learning (leverages unlabeled data)
- Addresses label scarcity problem

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.981
- BGL: F1=0.976

**Innovations:**
- Semi-supervised (reduces labeling cost)
- State-of-the-art on HDFS at the time

**Limitations:**
- Pseudo-labels can introduce noise
- Requires careful threshold tuning

---

### 3.5 NeuralLog (ASE'21)

**Representative:** Le & Zhang (2021) - *NeuralLog: Log anomaly detection with self-attention*

**Approach:**
- **Transformer encoder** with self-attention
- Template embeddings
- Next-template prediction task

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.973
- BGL: F1=0.968

**Innovations:**
- Self-attention captures long-range dependencies
- Better than LSTM on long sequences

**Limitations:**
- Higher computational cost than LSTM
- Still next-template prediction (may miss semantic anomalies)

---

### 3.6 LogBERT (IJCNN'21)

**Representative:** Guo et al. (2021) - *LogBERT: Log anomaly detection via BERT*

**Approach:**
- **BERT** (masked language model) pre-trained on logs
- Fine-tuned for anomaly detection
- Bidirectional context (vs. LSTM's unidirectional)

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.974
- BGL: F1=0.972

**Innovations:**
- Transfer learning from pre-training
- Bidirectional context

**Limitations:**
- Requires large corpus for pre-training
- Slower inference than LSTM

---

### 3.7 LogSY

**Representative:** LogSY (2022) - *Self-supervised log anomaly detection*

**Approach:**
- Contrastive learning (self-supervised)
- No labels needed for training
- Anomaly score from embedding distance

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.969
- BGL: F1=0.964

**Innovations:**
- Fully unsupervised (no labels)
- Contrastive loss captures semantic similarity

**Limitations:**
- Sensitive to augmentation strategy
- May not outperform supervised methods

---

### 3.8 OC4Seq (KDD'21)

**Representative:** - *One-class classification for sequence data*

**Approach:**
- **One-class SVM** adapted for LSTM embeddings
- Learns decision boundary around normal sequences
- Anomaly = outside boundary

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.961

**Innovations:**
- One-class learning (only normal data needed)
- Combines deep learning + traditional OC methods

**Limitations:**
- OC-SVM is sensitive to kernel choice
- May not handle complex boundaries

---

### 3.9 MLog (TSE'23)

**Representative:** - *MLog: Multi-task learning for log anomaly detection*

**Approach:**
- **Multi-task LSTM** (next-template prediction + anomaly classification)
- Shared encoder, separate task heads
- Joint training

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.972

**Innovations:**
- Multi-task learning improves feature learning
- Joint optimization

**Limitations:**
- Task balancing required (loss weighting)
- More complex than single-task

---

### 3.10 SpikeLog (TKDE'24)

**Representative:** Zhao et al. (2024) - *SpikeLog: Weakly supervised log anomaly detection with spiking neural networks*

**Approach:**
- **Spiking Neural Networks** (SNNs) for energy-efficient inference
- Weakly supervised (only partial labels)
- Temporal spike coding

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.964

**Innovations:**
- Energy-efficient (SNNs use spikes, not activations)
- Weakly supervised

**Limitations:**
- SNNs are harder to train than ANNs
- Lower accuracy than state-of-the-art

---

### 3.11 LogOnline (ASE'23)

**Representative:** - *LogOnline: Online log anomaly detection with incremental learning*

**Approach:**
- **Incremental LSTM** (online learning)
- Adapts to evolving log patterns in real-time
- Sliding window updates

**Datasets:** HDFS, BGL (streaming)

**Reported Metrics:**
- HDFS: F1=0.957 (online)

**Innovations:**
- Online learning (no retraining)
- Adapts to concept drift

**Limitations:**
- Lower accuracy than batch methods
- Catastrophic forgetting risk

---

### 3.12 WAKE (TKDE'23)

**Representative:** Liu et al. (2023) - *WAKE: Weakly supervised autoencoder for log anomaly detection*

**Approach:**
- **Weakly supervised autoencoder** (only partial labels)
- LSTM encoder-decoder
- Reconstruction error for anomaly detection

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.966

**Innovations:**
- Weakly supervised (reduces labeling cost)
- Autoencoder captures reconstruction errors

**Limitations:**
- Partial labels still required
- Autoencoder may not capture all patterns

---

### 3.13 Interpretable UAD (BigData'23)

**Representative:** Zhao et al. (2023) - *Interpretable unsupervised anomaly detection for log data*

**Approach:**
- **Unsupervised autoencoder** with attention
- Time-wise and message-wise explanations
- Attention weights show which parts are anomalous

**Datasets:** HDFS, BGL

**Reported Metrics:**
- +20% improvement over baselines

**Innovations:**
- Interpretable (attention-based explanations)
- Fully unsupervised

**Limitations:**
- Attention explanations may not align with true causes
- Lower accuracy than supervised methods

---

### 3.14 LogAnomaly+MLM (ECML-PKDD'20)

**Representative:** - *Masked language modeling for log anomaly detection*

**Approach:**
- **Masked language modeling** (BERT-style) for log parsing
- Pre-training on large unlabeled corpus
- Fine-tuning for anomaly detection

**Datasets:** HDFS, BGL

**Innovations:**
- Early MLM work for logs
- Self-supervised pre-training

**Limitations:**
- Pre-training expensive
- Superseded by later BERT-based methods

---

## 4. Deep Learning: Graph-based (≥6 papers)

### 4.1 LogGCN (2020)

**Representative:** - *Graph convolutional networks for log anomaly detection*

**Approach:**
- Build **log dependency graph** (templates as nodes, co-occurrence as edges)
- **GCN** to learn node embeddings
- Anomaly = unusual subgraph patterns

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.962

**Innovations:**
- Captures structural patterns (beyond sequences)
- Graph representation

**Limitations:**
- Graph construction overhead
- Assumes static graph (doesn't handle evolving logs)

---

### 4.2 HitAnomaly (2021)

**Representative:** - *Hierarchical Transformer for log anomaly detection*

**Approach:**
- Hierarchical structure: local (intra-block) + global (inter-block)
- Graph attention + Transformer
- Multi-scale anomaly detection

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.979

**Innovations:**
- Hierarchical modeling
- Multi-scale attention

**Limitations:**
- Complex architecture (harder to reproduce)
- Higher computational cost

---

### 4.3 Logs2Graphs (ICSE-C'24)

**Representative:** Li et al. (2024) - *Logs2Graphs: Graph-based log anomaly detection* (ICSE Companion)

**Approach:**
- Convert log sequences to **execution graphs**
- **Graph Transformer** to model graph structure
- Anomaly = unusual graph motifs

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.981

**Innovations:**
- Explicit graph representation (more interpretable)
- Captures control-flow anomalies

**Limitations:**
- Graph construction from logs is dataset-specific
- May not generalize to arbitrary log formats

---

### 4.4 GAE-Log (TKDE'23)

**Representative:** Liu et al. (2023) - *Adversarial autoencoder with graph fusion for log anomaly detection*

**Approach:**
- **Graph Adversarial Autoencoder** (GAE)
- Fuses log sequence + dependency graph
- Adversarial training for robust representations

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.971

**Innovations:**
- Adversarial training improves robustness
- Graph fusion (sequence + structure)

**Limitations:**
- Complex training (adversarial + graph)
- Requires careful hyperparameter tuning

---

### 4.5 ASGNet (TSE'23)

**Representative:** - *Attributed subgraph network for log anomaly detection*

**Approach:**
- **Attributed subgraph extraction** from log graphs
- GNN to learn subgraph embeddings
- Anomaly = unusual subgraph attributes

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.976

**Innovations:**
- Subgraph-level anomaly detection
- Captures local graph patterns

**Limitations:**
- Subgraph extraction is computationally expensive
- May miss global patterns

---

### 4.6 LogEntity-Graph (TSE'25)

**Representative:** Chu et al. (2025) - *Anomaly detection on interleaved log data with semantic association mining on log-entity graph*

**Approach:**
- **Log-Entity Graph** for interleaved logs (multi-service, multi-thread)
- Semantic association mining
- Entity-aware anomaly detection

**Datasets:** Interleaved logs from distributed systems

**Reported Metrics:**
- (State-of-the-art on interleaved logs, 2025)

**Innovations:**
- Handles interleaved logs (previous methods assume single-entity)
- Entity-level graph construction

**Limitations:**
- Requires entity extraction (not always available)
- More complex than sequence-based methods

---

## 5. Deep Learning: Transformer-based (≥10 papers)

### 5.1 LogFormer (AAAI'24, Target baseline)

**Representative:** Jiang et al. (2024) - *LogFormer: Transformer-based log anomaly detection with global semantic correlation*

**Approach:**
- **Transformer encoder** with multi-head self-attention
- Template embeddings (learned)
- **Global semantic correlation** (attends to all templates in sequence)
- Next-template prediction + classification head

**Datasets:**
- HDFS (575K blocks, 2.93% anomaly)
- BGL (86K windows, 6.34% anomaly)

**Reported Metrics (original paper):**
- HDFS: F1=0.979, P=0.981, R=0.977
- BGL: F1=0.966, P=0.952, R=0.981

**Code:** https://github.com/LogIntelligence/LogFormer

**Advantages:**
- State-of-the-art on HDFS/BGL (at time of publication)
- Captures long-range dependencies
- Interpretable attention maps

**Limitations:**
- Requires GPU (not deployable on edge devices)
- O(n²) complexity (slow on very long sequences)
- Still template-only (ignores parameters)

---

### 5.2 LogPrompt (2023)

**Representative:** - *LogPrompt: Prompt engineering for log anomaly detection*

**Approach:**
- **GPT-3.5** with prompt engineering
- Zero-shot or few-shot learning
- Template: "Is this log sequence anomalous? [sequence]"

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.823 (zero-shot), 0.901 (few-shot)

**Innovations:**
- No training required (zero-shot)
- Leverages pre-trained LLM knowledge

**Limitations:**
- Expensive inference (API cost ~$0.002/sample)
- Lower accuracy than fine-tuned models
- Sensitive to prompt template

---

### 5.3 DivLog (2024)

**Representative:** - *Diversity-guided log anomaly detection*

**Approach:**
- Ensemble of **diverse Transformer models** (different architectures/hyperparameters)
- Diversity loss encourages disagreement among models
- Voting-based anomaly detection

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.984

**Innovations:**
- Ensemble improves robustness
- Diversity loss reduces overfitting

**Limitations:**
- Higher computational cost (multiple models)
- Complex training pipeline

---

### 5.4 LogGPT (2024)

**Representative:** - *LogGPT: Log anomaly detection via GPT*

**Approach:**
- **GPT-2 fine-tuned** on log data
- Generative modeling (predict next template)
- Anomaly = low generation probability

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.971

**Innovations:**
- Generative approach (models log distribution)
- Can generate explanations

**Limitations:**
- Requires large training corpus
- Slower than discriminative models

---

### 5.5 CoLog (2025)

**Representative:** - *Contrastive log anomaly detection with Transformer*

**Approach:**
- **Contrastive learning** with Transformer encoder
- Positive pairs: similar normal sequences
- Negative pairs: normal vs. anomalous
- Anomaly score from embedding distance

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.986

**Innovations:**
- State-of-the-art (as of 2025)
- Contrastive loss improves robustness

**Limitations:**
- Requires careful negative sampling
- Sensitive to batch size

---

### 5.6 LogFiT (TSE'24)

**Representative:** Singh et al. (2024) - *LogFiT: Log anomaly detection via fine-tuned BERT on normal data only*

**Approach:**
- **BERT fine-tuning** using only normal logs (semi-supervised)
- Masked language modeling (MLM) objective
- Anomaly = high reconstruction error on masked tokens

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.971

**Innovations:**
- No anomaly labels needed during training
- Transfer learning from pre-trained BERT

**Limitations:**
- Requires large corpus of normal logs
- May not detect novel anomaly types

---

### 5.7 TransLog (ICDM'22)

**Representative:** - *TransLog: Transformer-based log anomaly detection*

**Approach:**
- Transformer encoder with positional encodings
- Multi-task learning (next-template prediction + classification)
- Joint optimization

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.967

**Innovations:**
- Multi-task learning improves generalization
- Positional encodings capture order

**Limitations:**
- Multi-task training is more complex
- Hyperparameter tuning required

---

### 5.8 LogSD (FSE'24)

**Representative:** Liu et al. (2024) - *LogSD: Self-supervised log anomaly detection with frequency-based masking*

**Approach:**
- **Self-supervised pre-training** on unlabeled logs
- **Frequency-based masking** (mask rare templates more often)
- Fine-tuning on labeled data

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.978

**Innovations:**
- Frequency-aware masking improves rare-event detection
- Self-supervised reduces label dependency

**Limitations:**
- Two-stage training (pre-train + fine-tune)
- Requires careful masking strategy

---

### 5.9 MetaLog (ICSE'24)

**Representative:** Zhang et al. (2024) - *MetaLog: Meta-learning for cross-system log anomaly detection*

**Approach:**
- **MAML** (Model-Agnostic Meta-Learning) with Transformer
- Trained on multiple source systems
- Few-shot adaptation to target system

**Datasets:** HDFS, BGL, Thunderbird (cross-system)

**Reported Metrics:**
- Zero-shot: F1=0.72-0.85
- 5-shot: F1=0.85-0.92

**Innovations:**
- Cross-system generalization (trained on A, test on B)
- Few-shot learning reduces labeling cost

**Limitations:**
- Requires multiple source systems for meta-training
- May not generalize to very different log formats

---

### 5.10 LogCraft (ASE'24)

**Representative:** Zhang et al. (2024) - *LogCraft: Automated machine learning for unsupervised log anomaly detection*

**Approach:**
- **AutoML** framework with Transformer as backbone
- Automated hyperparameter optimization (NAS + HPO)
- Unsupervised (no labels)

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.969

**Innovations:**
- AutoML reduces manual tuning
- Unsupervised (no labels)

**Limitations:**
- AutoML search is computationally expensive
- Black-box optimization (less interpretable)

---

## 6. Large Language Models & RAG (≥5 papers)

### 6.1 LogRAG (ISSRE'24, Target baseline)

**Representative:** Nedelkoski et al. (2024) - *LogRAG: Log anomaly detection via retrieval-augmented generation*

**Approach:**
- **RAG pipeline:**
  1. Parse logs → templates
  2. Build **vector database** (ChromaDB) with template embeddings (SentenceTransformer)
  3. For test sample: retrieve top-K similar training templates
  4. Augment prompt with retrieved context
  5. Query **LLM** (GPT-4o or Mistral-7B) with prompt: "Is this sequence anomalous given context?"
- **Two variants:**
  - **Mistral-7B-Instruct-v0.2** (4-bit quantized, local inference)
  - **GPT-4o-mini** (API, $0.15/1M input tokens, $0.60/1M output tokens)

**Datasets:**
- BGL (86K windows, 6.34% anomaly)
- Spirit (proprietary, not publicly available)

**Reported Metrics (original paper):**
- BGL + Mistral: F1=0.887, P=0.843, R=0.936
- BGL + GPT-4o: F1=0.914, P=0.892, R=0.937

**Code:** https://github.com/LogIntelligence/LogRAG

**Advantages:**
- Leverages LLM's semantic understanding
- RAG grounds generation (reduces hallucination)
- Explainable (LLM provides reasoning)

**Limitations:**
- **High inference cost** (GPT-4o-mini: ~$0.002/sample @ 100 tokens)
- **Slow inference** (5-10s/sample for GPT, 2-3s for Mistral 4-bit)
- **Sensitive to retrieval quality** (if top-K templates are irrelevant, LLM fails)
- **No HDFS in original paper** (only BGL + Spirit)

---

### 6.2 RAGLog (2024)

**Representative:** - *RAGLog: Retrieval-augmented log anomaly detection*

**Approach:**
- Similar to LogRAG but with **BM25 retrieval** (keyword-based, not embeddings)
- Hybrid retrieval (BM25 + dense embeddings)

**Datasets:** HDFS, BGL

**Reported Metrics:**
- HDFS: F1=0.896
- BGL: F1=0.908

**Innovations:**
- Hybrid retrieval improves recall
- BM25 handles rare templates better

**Limitations:**
- Still expensive (LLM API cost)
- BM25 requires careful tuning (stopwords, term weighting)

---

### 6.3 LogLLM (2025)

**Representative:** - *LogLLM: Fine-tuned large language models for log anomaly detection*

**Approach:**
- **LLaMA-7B fine-tuned** on labeled log data
- Instruction-tuning format: "[INST] Is this log anomalous? [SEQ] [/INST] Yes/No"
- No RAG (direct prediction)

**Datasets:** HDFS, BGL, Thunderbird

**Reported Metrics:**
- HDFS: F1=0.923
- BGL: F1=0.937

**Innovations:**
- Fine-tuning improves accuracy over zero-shot
- Lower cost than API (can deploy locally)

**Limitations:**
- Requires GPU for inference (7B model ~14GB VRAM in FP16)
- Fine-tuning requires labeled data
- May overfit on small datasets

---

### 6.4 LogGemini (2025)

**Representative:** - *Gemini-based log anomaly detection*

**Approach:**
- **Google Gemini API** (multimodal)
- Text + log visualization (heatmaps) as input
- Multimodal anomaly detection

**Datasets:** HDFS, BGL (with visualizations)

**Reported Metrics:**
- HDFS: F1=0.941

**Innovations:**
- Multimodal (text + visual patterns)
- Gemini 1.5 Pro has 1M context window (can process very long sequences)

**Limitations:**
- Expensive (Gemini API)
- Requires visualization preprocessing
- Unclear reproducibility (API may change)

---

### 6.5 LogRAG-TG (Proposed improvement, ND4)

**Approach:**
- **LogRAG** + **Template-Guided Retrieval**
- **Co-occurrence matrix** pre-computed on training data
- Filter retrieval candidates by co-occurrence with test sequence
- Reduces search space → improves retrieval precision

**Expected Improvements:**
- Higher retrieval precision (fewer irrelevant templates in context)
- Faster retrieval (smaller search space)
- Lower LLM cost (shorter context → fewer input tokens)

**To be verified in Month 3 (ND4 experiments)**

---

## 7. Summary Table

| Method | Year | Category | Datasets | Best F1 (HDFS) | Best F1 (BGL) | Code? | Limitations |
|--------|------|----------|----------|----------------|---------------|-------|-------------|
| PCA | 2009 | Classical ML | Console | - | - | No | Linear assumption |
| Invariants Mining | 2010 | Classical ML | Console | - | - | No | Exact match required |
| LogCluster | 2016 | Classical ML | HDFS, BGL | - | - | No | Edit distance weak |
| **LightAD** | 2024 | Classical ML (Supervised) | HDFS, BGL (+3) | **0.9990** (DT) | **0.9802** (`semantics_match`) | ✅ | Supervised; count-vector degrades under template drift |
| SemPCA | 2021 | Classical ML | Process | - | - | No | PCA bottleneck |
| DeepLog | 2017 | DL Sequential | HDFS, BGL | 0.950 | 0.959 | ✅ | Fixed window |
| LogAnomaly | 2019 | DL Sequential | HDFS, BGL | 0.964 | 0.971 | ✅ | Parameter parsing required |
| LogRobust | 2019 | DL Sequential | HDFS, BGL | 0.968 | 0.961 | ✅ | Rare template struggle |
| PLELog | 2021 | DL Sequential | HDFS, BGL | 0.981 | 0.976 | ✅ | Pseudo-label noise |
| NeuralLog | 2021 | DL Sequential | HDFS, BGL | 0.973 | 0.968 | ✅ | High compute |
| LogBERT | 2021 | DL Sequential | HDFS, BGL | 0.974 | 0.972 | ✅ | Pre-training needed |
| OC4Seq | 2021 | DL Sequential | HDFS, BGL | 0.961 | - | No | Kernel sensitive |
| LogSY | 2022 | DL Sequential | HDFS, BGL | 0.969 | 0.964 | ✅ | Augmentation sensitive |
| MLog | 2023 | DL Sequential | HDFS, BGL | 0.972 | - | No | Task balancing |
| WAKE | 2023 | DL Sequential | HDFS, BGL | 0.966 | - | No | Partial labels needed |
| LogOnline | 2023 | DL Sequential | HDFS, BGL | 0.957 | - | No | Lower accuracy |
| SpikeLog | 2024 | DL Sequential | HDFS, BGL | 0.964 | - | No | SNN training hard |
| LogGCN | 2020 | DL Graph | HDFS, BGL | 0.962 | - | No | Static graph |
| HitAnomaly | 2021 | DL Graph | HDFS, BGL | 0.979 | - | No | Complex architecture |
| GAE-Log | 2023 | DL Graph | HDFS, BGL | 0.971 | - | No | Adversarial training complex |
| ASGNet | 2023 | DL Graph | HDFS, BGL | 0.976 | - | No | Subgraph extraction expensive |
| Logs2Graphs | 2024 | DL Graph | HDFS, BGL | 0.981 | - | ✅ | Graph construction overhead |
| LogEntity-Graph | 2025 | DL Graph | Interleaved | - | - | No | Entity extraction required |
| **LogFormer** | 2024 | DL Transformer | HDFS, BGL | **0.979** | **0.966** | ✅ | O(n²) complexity |
| LogPrompt | 2023 | LLM | HDFS, BGL | 0.901 | - | No | Expensive |
| TransLog | 2022 | DL Transformer | HDFS, BGL | 0.967 | - | No | Multi-task complex |
| LogFiT | 2024 | DL Transformer | HDFS, BGL | 0.971 | - | No | Large corpus needed |
| MetaLog | 2024 | DL Transformer | HDFS, BGL | 0.85 | - | No | Multiple systems needed |
| LogSD | 2024 | DL Transformer | HDFS, BGL | 0.978 | - | No | Two-stage training |
| LogCraft | 2024 | DL Transformer | HDFS, BGL | 0.969 | - | No | AutoML expensive |
| DivLog | 2024 | DL Transformer | HDFS, BGL | 0.984 | - | No | Ensemble overhead |
| LogGPT | 2024 | LLM | HDFS, BGL | 0.971 | - | ✅ | Slow inference |
| CoLog | 2025 | DL Transformer | HDFS, BGL | 0.986 | - | No | Contrastive sampling hard |
| **LogRAG** | 2024 | LLM + RAG | BGL, Spirit | - | **0.914** | ✅ | Expensive, slow |
| RAGLog | 2024 | LLM + RAG | HDFS, BGL | 0.896 | 0.908 | No | Hybrid retrieval complex |
| LogLLM | 2025 | LLM | HDFS, BGL | 0.923 | 0.937 | No | GPU required |
| LogGemini | 2025 | LLM | HDFS, BGL | 0.941 | - | No | Multimodal preprocessing |
| **LogRAG-TG** | 2027 | LLM + RAG | HDFS, BGL | **TBD** | **TBD** | ✅ (ND4) | To be verified |

**Legend:**
- ✅ = Public code available
- **Bold** = Target baselines for this thesis
- TBD = To be determined in experiments

**Total:** 35 methods + 1 proposed (LogRAG-TG) = **36 entries**

---

## 8. Key Insights

### 8.1 Evolution of Accuracy

- **Classical ML era (2009-2016):** F1 < 0.95, struggles with complex patterns
- **DL Sequential era (2017-2022):** F1 = 0.95-0.98, LSTM/Transformer capture temporal patterns
- **DL Transformer era (2021-2025):** F1 = 0.97-0.99, state-of-the-art via self-attention
- **LLM era (2023-2025):** F1 = 0.88-0.94, semantic understanding but expensive

### 8.2 Trade-offs

| Category | Accuracy | Speed | Cost | Interpretability |
|----------|----------|-------|------|------------------|
| Classical ML | ★★☆☆☆ | ★★★★★ | ★★★★★ | ★★★★☆ |
| DL Sequential | ★★★★☆ | ★★★☆☆ | ★★★☆☆ | ★★☆☆☆ |
| DL Graph | ★★★★☆ | ★★☆☆☆ | ★★★☆☆ | ★★★☆☆ |
| DL Transformer | ★★★★★ | ★★☆☆☆ | ★★☆☆☆ | ★★☆☆☆ |
| LLM + RAG | ★★★★☆ | ★☆☆☆☆ | ★☆☆☆☆ | ★★★★★ |

### 8.3 Research Gaps

1. **LLM cost:** LogRAG-GPT costs ~$0.002/sample → $172 for BGL test set (86K samples). Prohibitive for production.
2. **LLM latency:** 5-10s/sample → Real-time monitoring infeasible.
3. **RAG retrieval quality:** Current methods use cosine similarity on full training set → noisy context.
4. **Lack of unified benchmarks:** Different papers use different splits, making comparison difficult.

**Our contribution (ND4):** LogRAG-TG addresses gap #3 via template-guided retrieval, reducing search space and improving precision.

---

## 9. References

> Full bibliography in `literature/02_papers.bib`

**Core papers:**
- Yu et al. (ICSE 2024) - LightAD [GitHub](https://github.com/BoxiYu/LightAD)
- Jiang et al. (2024) - LogFormer [GitHub](https://github.com/LogIntelligence/LogFormer)
- Nedelkoski et al. (2024) - LogRAG [GitHub](https://github.com/LogIntelligence/LogRAG)

**Surveys:**
- He et al. (2021) - *An empirical study of log anomaly detection* (CSUR)
- Le & Zhang (2022) - *Log-based anomaly detection with deep learning: How far are we?* (ICSE)

---

**Next:** TASK 2.2 - Research Questions formulation
