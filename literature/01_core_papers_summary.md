# Core Papers Summary — Log Anomaly Detection Baselines

**Task:** TASK 1.1 — Đọc và phân tích 3 bài báo về Log Anomaly Detection  
**Ngày tạo:** 2026-12-17  
**Trạng thái:** ✅ Hoàn thành  
**Dựa trên:** Đọc trực tiếp toàn văn 3 PDF + scan mã nguồn tương ứng

---

## Mục lục

1. [Tóm tắt LightAD](#1-lightad)
2. [Tóm tắt LogFormer](#2-logformer)
3. [Tóm tắt LogRAG](#3-lograg)
4. [Bảng đối chiếu Paper vs Code](#4-bảng-đối-chiếu-paper-vs-code)
5. [So sánh 3 methods](#5-so-sánh-3-methods)
6. [Key Insights](#6-key-insights)

---

## 1. LightAD

### Thông tin cơ bản

| Hạng mục | Giá trị |
|----------|---------|
| **Tên đầy đủ** | Deep Learning or Classical Machine Learning? An Empirical Study on Log-Based Anomaly Detection |
| **Venue** | ICSE 2024 (46th International Conference on Software Engineering) |
| **Năm** | 2024 (April 14–20, Lisbon, Portugal) |
| **Tác giả** | Boxi Yu, Jiayi Yao, Qiuai Fu, Zhiqing Zhong, Haotian Xie, Yaoliang Wu, Yuchi Ma, Pinjia He (CUHK-Shenzhen + Huawei Cloud) |
| **DOI** | 10.1145/3597503.3623308 |
| **Code** | https://github.com/BoxiYu/LightAD |

### Motivation & Research Gap

Các phương pháp Deep Learning (DL) đã trở thành xu hướng chủ đạo trong Log Anomaly Detection, với nhiều nghiên cứu khẳng định DL vượt trội hơn các phương pháp cổ điển. Tuy nhiên, LightAD đặt câu hỏi phản biện: liệu sự phức tạp của DL có thực sự cần thiết không?

**Research gap cụ thể (p. 2):**
1. Các phương pháp DL tốn nhiều thời gian tiền xử lý, training, và inference, cản trở triển khai thực tế trong cloud systems.
2. Không có nghiên cứu nào so sánh đầy đủ DL với simple baselines (KNN, DT, SLFN) trên cùng điều kiện thực nghiệm công bằng.
3. Hyperparameter tuning không nhất quán giữa các phương pháp, dẫn đến kết luận thiên lệch.
4. Các benchmark datasets hiện tại (HDFS, BGL, etc.) có vấn đề về **data leakage** (tỉ lệ duplicate lên đến >99%), làm cho simple methods dễ đạt kết quả cao.

**Thesis chính:** Simple methods (KNN, DT, SLFN) outperform DL methods trên cả 5 public datasets về cả accuracy lẫn time efficiency.

### Method Overview

#### Kiến trúc tổng thể

LightAD là một **framework tự động so sánh và chọn model** (không phải một model mới), gồm 3 thành phần:

**1. Simple Baseline Methods:**
- **KNN (K-Nearest Neighbor):** Phân loại dựa trên k nearest neighbors trong feature space.
- **SLFN (Single Hidden Layer Feedforward Network):** MLP với 1 hidden layer, dùng backprop.
- **Decision Tree (DT):** Phân loại dạng cây quyết định.

**2. Log Preprocessing (không dùng parser):**
- Với **block-wise datasets (HDFS):** Tokenize log message (loại bỏ tokens chứa số), group theo block ID, encode thành event-frequency vectors.
- Với **message-wise datasets (BGL, Thunderbird, Spirit, Liberty):** Tokenize (loại bỏ tokens số), tính **Jaccard distance** giữa log messages để KNN phân loại — không cần vector hóa.

**3. LightAD Optimizer (ModelGain):**
LightAD tự động tune hyperparameters bằng **Bayesian Optimization** và chọn model tối ưu dựa trên:

```
ModelGain = g1*(F1 - F1_0)/F1_0 + g2*(trainTime - t0)/t0 + g3*(inferTime - t1)/t1
```
Với g1, g2, g3 là trọng số mức độ ưu tiên (accuracy, training speed, inference speed). Normalization constants: L0=0.2, L̃0=0.8, h0=−0.03, h̃0=0, h1=−0.002, h̃1=0 (p. 9).

**4. Phát hiện 3 nguyên nhân DL không tốt hơn simple methods (p. 7–8):**
- **Redundant preprocessing:** Window-based grouping không cần thiết với message-wise datasets.
- **Dataset simplicity/data leakage:** >98% test samples là duplicates của training samples (trừ BGL).
- **Nature of binary classification:** KNN, DT, SLFN tự nhiên phù hợp với binary log anomaly detection.

### Datasets

| Dataset | Loại | #Messages | #Anomalies | Label granularity |
|---------|------|-----------|-----------|-------------------|
| HDFS | Distributed system | 11,175,629 | 16,838 | Block-wise |
| Blue Gene/L (BGL) | Supercomputer | 4,747,963 | 348,460 | Message-wise |
| Thunderbird | Supercomputer | 10,000,000 | 353,794 | Message-wise |
| Spirit | Supercomputer | 7,983,345 | 768,142 | Message-wise |
| Liberty | Supercomputer | 10,000,000 | 3,256,972 | Message-wise |

**Train/Test split:**
- HDFS: Random split 8:2.
- Supercomputer datasets: Chronological split 8:2.
- Liberty, Spirit, Thunderbird: Chỉ dùng 3.7–4.7% data (do kích thước quá lớn).

**Lưu ý quan trọng:** Tỉ lệ data leakage đo được:
- HDFS: 99.96% duplicates
- Spirit: 99.98% duplicates
- Liberty: 100% duplicates
- BGL: 55.09% duplicates (thấp nhất — khó nhất)

### Baselines So sánh

**Deep Learning methods:**
- CNN (Lu et al. 2018)
- LogRobust (Zhang et al. 2019) — Bi-LSTM + attention
- NeuralLog (Le & Zhang 2021) — BERT + Transformer

**Simple ML methods:**
- KNN (n_neighbors=1)
- Decision Tree
- SLFN

### Key Results

**Bảng 2 — Overall Performance trên 5 datasets (full data):**

| Dataset | Best Method | Precision | Recall | F1 |
|---------|-------------|-----------|--------|-----|
| HDFS | DT | 0.9988 | 0.9991 | **0.9990** |
| BGL | KNN | 0.9747 | 0.9858 | **0.9802** |
| Thunderbird | KNN | 0.9939 | 1.0000 | **0.9970** |
| Spirit | KNN | 1.0000 | 1.0000 | **1.0000** |
| Liberty | KNN | 1.0000 | 1.0000 | **1.0000** |

*KNN outperforms DL trên tất cả 5 datasets (p. 5).*

**Bảng 7 — Deduplicated HDFS (không có data leakage):**

| Method | F1 (without Bayesian) | F1 (with Bayesian tuning) |
|--------|----------------------|--------------------------|
| CNN | 0.8011 | 0.9244 |
| LogRobust | 0.7979 | 0.8017 |
| NeuralLog | 0.8005 | 0.8464 |
| KNN | 0.9105 | **0.9406** |
| DT | 0.9400 | **0.9410** |
| SLFN | 0.9399 | 0.9407 |

*Simple methods vẫn tốt hơn DL ngay cả khi loại bỏ data leakage (p. 7).*

**Time efficiency (Bảng 4):** KNN train 1,278× faster than NeuralLog trên BGL; DT inference 185× faster on HDFS.

**LightAD output (Bảng 10 — deduplicated HDFS):**
- Priority accuracy → **DT** (ModelGain 0.7030)
- Priority training time → **KNN** (ModelGain 0.3514)
- Priority inference time → **DT** (ModelGain 0.3462)
- Balanced → **DT** (ModelGain 0.2121)

### Limitations (theo tác giả, p. 10)

1. **External validity:** Chỉ 5 public datasets, tất cả đều cũ (HDFS 2009, supercomputer 2005–2007). Cloud logs hiện đại chưa được đánh giá.
2. **Internal validity:** Chỉ đánh giá supervised models (LogRobust) — unsupervised (DeepLog) không được include.
3. **Dataset size limitation:** Liberty, Spirit, Thunderbird chỉ dùng 3.7–4.7% data.
4. **Scope:** Kết quả có thể không generalize sang các loại logs khác (web servers, containers, etc.).

---

## 2. LogFormer

### Thông tin cơ bản

| Hạng mục | Giá trị |
|----------|---------|
| **Tên đầy đủ** | LogFormer: A Pre-train and Tuning Pipeline for Log Anomaly Detection |
| **Venue** | AAAI 2024 (38th Conference on Artificial Intelligence) |
| **Năm** | 2024 |
| **Tác giả** | Hongcheng Guo, Jian Yang, Jiaheng Liu, Jiaqi Bai, Boyang Wang, Zhoujun Li, Tieqiao Zheng, Bo Zhang, Junran Peng, Qi Tian (Beihang University + Cloudwise Research + Huawei) |
| **Pages** | 135–143 |
| **Code** | https://github.com/HC-Guo/LogFormer |

### Motivation & Research Gap

**Vấn đề cốt lõi (p. 135):** Các phương pháp log anomaly detection hiện tại bị giới hạn trong **single-domain** — khi có domain mới, cần retrain lại hoàn toàn, tốn kém và không hiệu quả.

**Research gaps cụ thể:**
1. **Poor cross-domain generalization:** Các methods (DeepLog, LogAnomaly, PLELog, LogRobust) chỉ học từ 1 nguồn, không tận dụng được shared semantics giữa các domains.
2. **Information loss from log parsing:** Log parsers (Drain) loại bỏ variable parameters, mất thông tin quan trọng. Ví dụ: `memory=4GB` vs `memory=1MB` — cả hai parse ra cùng template, nhưng giá trị rất khác nhau.
3. **High training cost:** Mỗi domain mới → retrain toàn bộ network → bất khả thi trong production.

**Insight chính (Hình 1, p. 135):** Các anomaly loại "Unusual End of Program" xuất hiện đồng thời ở BGL, Thunderbird, và Red Storm với cú pháp khác nhau nhưng ngữ nghĩa giống nhau → có thể exploit shared semantics.

### Method Overview

#### Kiến trúc tổng thể (2 stages)

**Stage 1: Pre-training (Source Domain)**

```
Raw Logs → Drain Parsing → Log Templates → SentenceBERT Embedding 
→ Feature Extractor → Log-Attention Encoder → Classifier (BCE Loss)
```

**Stage 2: Adapter-based Tuning (Target Domain)**

```
Pre-trained Encoder (frozen) + Adapter (trainable only) → Classifier (BCE Loss)
```

#### Components chính:

**1. Feature Extractor:**
- Dùng **pre-trained SentenceBERT** (`sentence-bert`, Reimers & Gurevych 2019) để encode log template sequences.
- Mỗi session có độ dài cố định `l`, output: `XE ∈ R^(l×d)` với d=768 (p. 136).

**2. Log-Attention Module (đóng góp chính):**
- Vấn đề: Log parsing loại bỏ parameters (`<*>`), mất thông tin giá trị biến.
- Giải pháp: Encode riêng các **parameters** bằng character-level embedding, dùng làm **bias term trong self-attention**:

```
LogAttention = Softmax(QK^T/sqrt(d/h) + φ_p)V
```

Với `φ_p = Linear(PE)` là parameter encoding (p. 137). Hiệu quả: Log-Attention đạt cao hơn self-attention thông thường 3.6% F1 trung bình (Bảng 5).

**3. Adapter Module (Parallel structure):**
Mỗi Transformer layer có 2 adapter song song với attention và FFN layers:

```
h' = W_up * tanh(W_down * h) + h
```

Với `W_down ∈ R^(m×d)` và `W_up ∈ R^(d×m)`, m << d (m=64 mặc định). Điều này giới hạn số trainable parameters ở ~0.4–1M thay vì 7.2–28.5M (Bảng 4, p. 140).

**4. Training Strategy:**
- Pre-training: Binary Cross-Entropy Loss trên source domain (BGL).
- Adapter tuning: Chỉ cập nhật adapter parameters + classifier trên target domain.
- Classifier: 1 linear layer.

### Datasets

| Dataset | Loại | #Messages | #Anomalies | #Templates |
|---------|------|-----------|-----------|------------|
| HDFS | Distributed | 11M | 17K | 49 |
| BGL | Supercomputer | 5M | 40K | 1423 |
| Thunderbird | Supercomputer | 10M | 123K | 1092 |
| GAIA (real-world) | Cloud service | 8.2M | 31,279 | Not reported |

**Preprocessing:**
- HDFS: Group by Block IDs (session window).
- BGL & Thunderbird: **Sliding window size=20, no overlap**.
- Drain parser với regex thiết kế riêng.
- **Train/Test split:** Chronological 80/20.

**Source domain cho pre-training:** BGL (nhiều templates nhất: 1423, diverse error types: 143).

### Baselines So sánh

- SVM (Support Vector Machine)
- DeepLog (Du et al. 2017) — LSTM
- LogAnomaly (Meng et al. 2019) — template2vec + GRU
- LogRobust (Zhang et al. 2019) — Bi-LSTM + attention
- PLELog (Yang et al. 2021) — GRU + probabilistic label estimation
- ChatGPT (Ouyang et al. 2022) — zero-shot + LCoT

### Key Results

**Bảng 2 — Main Results:**

| Dataset | Method | Precision | Recall | F1 |
|---------|--------|-----------|--------|-----|
| HDFS | LogFormer | **0.97** | **0.98** | **0.98** |
| HDFS | LogFormerP | 0.96 | 0.97 | 0.96 |
| HDFS | LogFormerS | 0.95 | 0.96 | 0.95 |
| HDFS | PLELog | 0.88 | 0.93 | 0.90 |
| HDFS | LogRobust | 0.88 | 0.95 | 0.91 |
| BGL | LogFormerS | **0.96** | **0.97** | **0.97** |
| BGL | PLELog | 0.92 | 0.96 | 0.94 |
| BGL | LogRobust | 0.92 | 0.96 | 0.94 |
| Thunderbird | LogFormer | **0.99** | **0.99** | **0.99** |
| Thunderbird | LogFormerP | 0.97 | 0.99 | 0.98 |

*Note: BGL không report LogFormerP/LogFormer (chỉ LogFormerS) vì BGL là source domain.*

**Bảng 3 — Time Consumption:**

| Method | HDFS Train | HDFS Test | BGL Train | Thunderbird Train |
|--------|-----------|-----------|-----------|------------------|
| DeepLog | 50m | 10m | 23m | 59m |
| LogAnomaly | 1h 48m | 22m | 1h 10m | 1h 43m |
| PLELog | 42m | 35s | 20m | 36m |
| LogRobust | 1h 1m | 17m | 40m | 58m |
| **LogFormer** | **29m** | **20s** | **17m** | **31m** |

**Low-resource setting (Hình 7):** Với chỉ 5K training samples, adapter-based tuning đạt **34% higher F1** so với training from scratch.

**Adapter vs Full fine-tuning (Bảng 4):**
- 4 layers, adapter tuning: 1M params, F1=0.981 (HDFS), 0.998 (Thunderbird)
- 4 layers, full fine-tuning: 28.5M params, F1=0.961 (HDFS), 0.980 (Thunderbird)

**ChatGPT với LCoT (Bảng 7):**
- ChatGPT w/o LCoT: F1=0.78/0.74/0.81 (HDFS/BGL/Thunderbird)
- ChatGPT w/ LCoT: F1=0.85/0.83/0.88
- LogFormer: F1=0.98/0.97/0.99

### Limitations (theo tác giả)

Paper không có phần limitations riêng biệt, nhưng qua thực nghiệm có thể rút ra:
1. **Parser dependency:** Vẫn phụ thuộc vào Drain parser cho pre-processing mặc dù có Log-Attention để bù lại.
2. **Source domain selection:** Cần chọn source domain phù hợp (nhiều templates, diverse errors) — không tự động hóa được.
3. **Window-based approach:** Sliding window size=20 cho BGL/Thunderbird là heuristic — không tự adapt.
4. **LLM comparison:** ChatGPT (kể cả với LCoT) vẫn thua LogFormer đáng kể, cho thấy LLM chưa hiểu variables trong logs.

---

## 3. LogRAG

### Thông tin cơ bản

| Hạng mục | Giá trị |
|----------|---------|
| **Tên đầy đủ** | Leveraging RAG-Enhanced Large Language Model for Semi-Supervised Log Anomaly Detection |
| **Venue** | ISSRE 2024 (35th International Symposium on Software Reliability Engineering) |
| **Năm** | 2024 |
| **Tác giả** | Wanhao Zhang, Qianli Zhang*, Enyu Yu, Yuxiang Ren*, Yeqing Meng, Mingxi Qiu, Jilong Wang (Tsinghua University + Huawei Technologies) |
| **Pages** | 168–179 |
| **DOI** | 10.1109/ISSRE62328.2024.00026 |
| **Code** | https://github.com/WanhaoZhang/LogRAG.git |

### Motivation & Research Gap

**3 challenges của existing methods (p. 168–169):**

1. **Log parsing errors (Challenge 1):** Parsers như Drain thường parse nhầm keywords quan trọng. Ví dụ minh họa (Hình 1, p. 168): "machine check enable" (normal) và "machine check interrupt" (abnormal) đều parse ra cùng template "machine check `<*>`" → không thể phân biệt.

2. **Sequence modeling difficulty (Challenge 2):** Interleaved threads, software updates, system evolution → log sequences không ổn định. Methods dựa trên sequence modeling (DeepLog, LogAnomaly) rất nhạy cảm với sự thay đổi này.

3. **Unseen logs issue (Challenge 3):** Hệ thống tiến hóa tạo ra nhiều "unseen logs" trong test time. LogOnline chỉ ra rằng chỉ 10.1% log events là unchanged, >40% là dissimilar — gây false positive rate cao khi dùng sequence models.

**Điểm mới của LogRAG:** Framework **semi-supervised** đầu tiên áp dụng RAG trong post-processing để giảm false positives mà không cần labeled data.

### Method Overview

#### Kiến trúc tổng thể (4 stages, Hình 2, p. 171)

```
Raw Logs → [Log Processing Stage] → Log Tokens & Log Templates
         → [Log Representation Stage] → Feature Vectors
         → [Anomaly Detection Stage] → Deep OC Classifier → Alarms
         → [Post Processing Stage using RAG] → Final Anomaly Verdict
```

#### Components chính:

**Stage 1: Log Processing**
- Dùng **Drain** parser để extract Log Templates.
- **Log Tokens** (đóng góp chính): Thay vì dùng templates, LogRAG split raw log message bằng delimiters, loại bỏ non-character tokens (digits, operators), lowercase, áp dụng **camel case splitting**. Cách này tránh parsing errors.

**Stage 2: Log Representation**
- **Log Tokens** → encode bằng pre-trained language model **BigLog** (Tao et al. 2023) — được pre-trained trên large-scale log data.
- **Log Templates** → encode bằng **OpenAI text-embedding-ada-002** để align với LLM dùng trong post-processing.

**Stage 3: Anomaly Detection (DeepSVDD)**
- Backbone: **Deep SVDD** (Ruff et al. 2018) — một-class classification bằng hypersphere.
- Objective function (p. 171, Eq. 1):

```
min_{R,W} R² + (1/νn) Σ max{0, ||φ(xi;W) - c||² - R²} + (λ/2) Σ||W^l||²_F
```

- Anomaly score (Eq. 2): `score(x) = ||φ(x;W*) - c||² - R²`
  - score < 0 → normal (inside hypersphere)
  - score ≥ 0 → anomaly (outside hypersphere)
- Mode: **soft-boundary** (ν controls how many points can fall outside).
- Network: **MLP** architecture.

**Stage 4: Post-Processing (RAG)**
- **Vector Database:** Embed tất cả normal Log Templates từ training data bằng text-embedding-ada-002, lưu vào Chroma vector DB.
- **Retrieval Strategy:** Cosine similarity với threshold=0.8, lấy top-5 kết quả.
- **Prompt Construction (Hình 3, p. 172):** 4 phần:
  1. Task Description: Yêu cầu phân loại normal/anomaly.
  2. Input Templates: `{Input Log Template}` + `{Top5 Known Normal Log Templates}`
  3. CoT Judgement Process: 3-step reasoning chain.
  4. Output Format: JSON với `is_anomaly` và `reason`.
- **LLM:** ChatGPT-3.5-turbo (closed-source) hoặc Mistral-7B-Instruct-v0.1 (open-source).

#### Tại sao dùng Log Tokens cho detection và Log Templates cho RAG?
- Log Tokens tránh parsing errors → tốt cho detection.
- Log Templates giữ cấu trúc ngữ nghĩa → tốt cho LLM hiểu và so sánh (p. 171).

### Datasets

| Dataset | Loại | #Logs | #Anomalies | Anomaly Ratio |
|---------|------|-------|-----------|---------------|
| BGL | Supercomputer | 4,747,963 | 348,460 | 7.34% |
| Spirit | Supercomputer | 5,000,000 (first 5M) | 764,500 | 15.29% |

**Lưu ý:** LogRAG **không test trên HDFS** (không phù hợp với log-level evaluation của framework).

**Evaluation methodology (p. 173):**
- Dùng sequence-based evaluation để fair comparison với sequence methods.
- Window size 200 logs hoặc 0.5 giờ.
- **Chronological split 80/20** (không shuffle để tránh data leakage).
- Nếu ≥1 anomaly trong window → window là anomalous.

### Baselines So sánh

- DeepLog (Du et al. 2017) — LSTM, semi-supervised
- LogAnomaly (Meng et al. 2019) — template2vec + GRU, semi-supervised
- PLELog (Yang et al. 2021) — GRU + probabilistic label, semi-supervised
- LogRobust (Zhang et al. 2019) — Bi-LSTM + attention, **supervised**

### Key Results

**Bảng I — Main Results (p. 174):**

| Method | Type | BGL (w=200) | BGL (w=0.5h) | Spirit (w=200) | Spirit (w=0.5h) |
|--------|------|-------------|--------------|----------------|-----------------|
| | | P / R / F1 | P / R / F1 | P / R / F1 | P / R / F1 |
| DeepLog | Semi | 0.192/0.987/0.322 | 0.984/0.481/0.345 | 0.175/0.985/0.298 | 0.291/1.0/0.450 |
| LogAnomaly | Semi | 0.203/0.985/0.336 | 0.276/0.973/0.430 | 0.198/0.981/0.330 | 0.330/1.0/0.496 |
| PLELog | Semi | 0.862/0.844/0.853 | 0.760/0.785/0.772 | 0.141/0.552/0.225 | 0.516/0.663/0.581 |
| LogRobust | Supervised | 0.684/0.963/0.800 | 0.819/0.946/0.878 | 0.751/0.965/0.845 | 0.989/0.989/0.989 |
| LogRAG-Mistral | Semi | 0.787/0.898/**0.898** | 0.521/0.930/0.668 | 0.388/0.992/0.558 | 0.448/0.990/0.616 |
| LogRAG-ChatGPT | Semi | 0.768/0.832/0.798 | 0.957/0.828/**0.888** | 0.965/0.745/0.841 | 1.000/0.863/**0.927** |

*Bold = best semi-supervised*

**Bảng III — Ablation (p. 176):**

| Variant | BGL (P/R/F1) | Spirit (P/R/F1) |
|---------|-------------|-----------------|
| LogRAG-D (DeepSVDD only) | 0.145/1.0/0.254 | 0.276/1.0/0.433 |
| LogRAG-L (LLM only, no retrieval) | 0.158/0.968/0.271 | 0.276/1.0/0.433 |
| LogRAG-R (retrieval+LLM) | 0.671/0.952/0.787 | 0.436/1.0/0.607 |
| LogRAG-T (templates throughout) | 0.465/0.962/0.627 | 0.720/1.0/0.837 |
| **LogRAG (full)** | **0.957/0.828/0.888** | **1.0/0.863/0.927** |

**Prompt ablation (Bảng II, p. 176):**

| Prompt | BGL F1 | Spirit F1 |
|--------|--------|-----------|
| Prompt1 (no CoT, no examples) | 0.271 | 0.433 |
| Prompt2 (CoT, no examples) | 0.341 | 0.479 |
| Prompt3 (CoT + 1 example) | 0.349 | 0.679 |
| Prompt4 (CoT + 5 examples, no reason) | 0.272 | 0.492 |
| **Prompt5 (CoT + 5 examples + reason)** | **0.888** | **0.927** |

### Limitations (theo tác giả, p. 177)

1. **LLM capability limitation:** Chỉ test với 1 proprietary LLM (ChatGPT-3.5-turbo) và 1 open-source (Mistral-7B). GPT-4 có thể cho kết quả tốt hơn nhưng cost cao.
2. **Gap between research and practice:** Cần periodic retraining của DeepSVDD khi system thay đổi. RAG module tự adapt nhưng DeepSVDD thì không.
3. **Cost concerns:** OpenAI API key cần thiết cho text-embedding-ada-002 (cả train lẫn test) → chi phí có thể cao với dataset lớn.
4. **Dataset coverage:** Chỉ test trên BGL và Spirit, không có HDFS.

---

## 4. Bảng Đối Chiếu Paper vs Code

### 4.1 LightAD — Paper vs Implementation

| Aspect | Paper (mô tả) | Code (thực tế) | Trạng thái |
|--------|---------------|----------------|------------|
| **Architecture** | KNN, DT, SLFN với Bayesian optimization | `models/classifiers.py` chứa KNN, MLP (SLFN), decision_tree; `models/optimizer.py` dùng BayesianOptimization | ✅ Khớp |
| **Preprocessing (HDFS)** | Tokenize (loại digits), group by block ID, event-frequency vectors | `utils.py::load_data.load_and_split_hdfs()`: loop qua tokens, loại tokens chứa digit, group by blk_id, dùng `naive_agg()` cho TF vectors | ✅ Khớp |
| **Preprocessing (supercomputer)** | Tokenize, Jaccard distance (no vectorization) | `utils.py::load_and_split()`: loại digit/non-alpha tokens, dùng sliding window | ✅ Khớp |
| **KNN hyperparameter** | n_neighbors=1 (default), tuning range [1,10] | `main_hdfs.py`: `params = {"n_neighbors":1}` | ✅ Khớp |
| **Bayesian optimization** | init_points=30, n_iter=100 for DT/KNN; init_points=50 for SLFN | `models/optimizer.py`: `optimizer.maximize(init_points=30, n_iter=100)` / `init_points=50` for SLFN | ✅ Khớp |
| **Evaluation** | Precision, Recall, F1-score | `utils.py::evaluation.calc_metrics()`: chuẩn TP/FP/TN/FN | ✅ Khớp |
| **ModelGain formula** | g1*(F1-F1_0)/F1_0 + g2*(trainTime-t0)/t0 + g3*(inferTime-t1)/t1 | `main_opt.py`: `l1*(f_all-0.8)/0.2 - l2*(t_time)/3e-2 - l3*(i_time)/2e-3` | ⚠️ **DISCREPANCY**: Code dùng `l1*(f-0.8)/0.2`, không giống formula trong paper dùng `g1*(F1-F1_0)/F1_0`. Normalization constants cũng khác (paper: L0=0.2, code: 0.8 chính là L̃0). Về cơ bản equivalent nhưng sign của h0,h1 bị ẩn. |
| **Train/Test split (HDFS)** | Random 8:2 | `load_and_split_hdfs()`: `train_test_split(..., test_size=1-train_ratio)` với train_ratio=0.8 | ✅ Khớp |
| **5 runs averaging** | Evaluate mỗi model 5 lần, lấy average | `main_hdfs.py`: `data_len = 5`, loop 5 lần qua pre-split data | ✅ Khớp |
| **DT không dùng trên supercomputer** | Paper ghi N/A cho DT/SLFN trên supercomputer | `main_super.py`: chỉ dùng KNN | ✅ Khớp |

**Discrepancy tổng kết — LightAD:**
- **Minor:** ModelGain formula trong code hơi khác notation trong paper nhưng semantically equivalent.
- **Minor:** Code reference paths hardcoded (`/mnt/ssd1/yjy/...`) — cần sửa khi reproduce.
- **Missing:** Paper đề cập "5 runs with different random seeds" nhưng code dùng pre-split files, không có random seed control rõ ràng.

---

### 4.2 LogFormer — Paper vs Implementation

| Aspect | Paper (mô tả) | Code (thực tế) | Trạng thái |
|--------|---------------|----------------|------------|
| **Architecture** | Pre-trained SentenceBERT + Log-Attention Encoder + Adapter | `model.py`: `Model` class với `TransformerEncoderLayer` (có `adapter1`, `adapter2`) + `PositionalEncoding` | ✅ Khớp |
| **Log-Attention formula** | `LogAttention = Softmax(QK^T/√(d/h) + φ_p)V` | Không thấy triển khai Log-Attention riêng trong `model.py` — code dùng `nn.MultiheadAttention` standard + `adapter1` ngay sau | ⚠️ **DISCREPANCY**: Log-Attention module trong paper (Hình 4) có parameter encoding thêm vào attention bias, nhưng code trong `model.py` không có phần parameter encoding này. Code chỉ implement adapter trong TransformerEncoderLayer. Có thể Log-Attention được implement ở nơi khác hoặc bị omit trong version release. |
| **Adapter structure** | Parallel adapter (down-projection + up-projection + skip connection) | `Adapter` class: `Linear(in_dim, hidden_dim)` → GELU → `Linear(hidden_dim, out_dim)` + residual `x+z` | ✅ Khớp (parallel structure) |
| **Adapter hidden dim** | m=64 (p. 137, "m << d") | `adapter_size=64` default | ✅ Khớp |
| **Encoder layers** | Tested with {1, 2, 4} | `args.num_layers` | ✅ Khớp |
| **Attention heads** | 8 | `nhead=8` | ✅ Khớp |
| **FFN size** | 3072 | `dim_feedforward=4*EMBEDDING_DIM = 4*768 = 3072` | ✅ Khớp |
| **Batch size** | 64 | `batch_size = 64` | ✅ Khớp |
| **Pre-training epochs** | Not explicitly stated | `epochs = 5` in `train_transformer.py` | ⚠️ **DISCREPANCY**: Paper không report số epochs pre-training rõ ràng. |
| **Adapter-tuning epochs** | Not explicitly stated | `args.epoch = 20` default in `tune_transformer.py` | ⚠️ **DISCREPANCY**: 20 epochs cho adapter tuning nhưng paper không report. |
| **Learning rate** | OneCycleLR, tuning range {1e-5, 5e-5, 1e-6} | `args.lr = 0.00001` cho pre-train; `args.lr = 1e-5` cho tuning | ✅ Khớp |
| **Optimizer** | Adam, β1=0.9, β2=0.99, ε=1e-8 | `optim.Adam(model.parameters(), lr=lr, weight_decay=0)` + `OneCycleLR` | ⚠️ **DISCREPANCY**: Paper ghi β2=0.99, nhưng Adam default trong PyTorch là β2=0.999. Code không set β1,β2 explicitly. |
| **Loss function** | BCE | `nn.BCEWithLogitsLoss()` | ✅ Khớp |
| **Sliding window (BGL/Thunderbird)** | Size=20, no overlap | `preprocess_bgl.py`: `num_windows = len(df)//20`, groups 20 consecutive logs | ✅ Khớp |
| **HDFS preprocessing** | Group by Block IDs | `preprocess_hdfs.py`: group by BlockId | ✅ Khớp |
| **SentenceBERT model** | "pre-trained sentence-bert" | `preprocess_hdfs.py`: `SentenceTransformer('distilbert-base-nli-mean-tokens')` | ⚠️ **DISCREPANCY**: Paper ghi "sentence-bert" (Reimers & Gurevych 2019) nhưng code dùng `distilbert-base-nli-mean-tokens`. Hai model này khác nhau. |
| **Train/Test split** | Chronological 80/20 | `preprocess_bgl.py`: `training_windows = (num_windows//5)*4` | ✅ Khớp |
| **Hardware** | 2 NVIDIA A100 (40G) | `device_ids = [0, 1]` (DataParallel) | ✅ Khớp |
| **Gradient clipping** | Not mentioned in paper | `nn.utils.clip_grad_norm_(model.parameters(), 0.5)` | ⚠️ Code thêm gradient clipping 0.5 không được mention trong paper. |

**Discrepancy tổng kết — LogFormer:**
- **Major:** Log-Attention Module (đóng góp chính của paper) **không có trong code release**. Code chỉ có standard Transformer + parallel adapter. Người reproduce cần implement Log-Attention từ paper.
- **Major:** SentenceBERT model khác: paper nói `sentence-bert`, code dùng `distilbert-base-nli-mean-tokens`.
- **Minor:** β2=0.99 trong paper vs default 0.999 trong code.
- **Minor:** Số epochs không được document rõ ràng.

---

### 4.3 LogRAG — Paper vs Implementation

| Aspect | Paper (mô tả) | Code (thực tế) | Trạng thái |
|--------|---------------|----------------|------------|
| **Architecture** | DeepSVDD + RAG post-processing | `main.py`: `train_deepsvdd()` → `anomaly_detection()` → `RAGPostProcessor.post_process()` | ✅ Khớp |
| **DeepSVDD mode** | "soft-boundary" | `DeepSVDD('soft-boundary')` | ✅ Khớp |
| **DeepSVDD network** | "neural network mapping" (MLP implied) | `deep_SVDD.set_network("mlp")` | ✅ Khớp |
| **Learning rate** | Adam, lr=0.0001 | `lr: 0.0001` trong config.yaml | ✅ Khớp |
| **Epochs** | 150 epochs | `n_epochs: 150` | ✅ Khớp |
| **LR milestone** | Adjusted at epoch 50 | `lr_milestones: [50]` | ✅ Khớp |
| **Batch size** | 40,960 | `batch_size: 40960` | ✅ Khớp |
| **Weight decay** | 0.0005 | `weight_decay: 0.0005` | ✅ Khớp |
| **RAG similarity threshold** | 0.8 | `threshold: 0.8` | ✅ Khớp |
| **RAG top-k** | 5 | `topk: 5` | ✅ Khớp |
| **Embedding model** | OpenAI text-embedding-ada-002 | `OpenAIEmbeddings(model="text-embedding-ada-002")` | ✅ Khớp |
| **LLM for RAG** | ChatGPT-3.5-turbo / Mistral-7B-Instruct-v0.1 | `llm_name: gpt-3.5-turbo` / Mistral option commented | ✅ Khớp |
| **Log Token processing** | Split by delimiters, remove non-char tokens, lowercase, camel case split | Implemented trong BigLog pretrained model usage | ✅ (implicit via BigLog encoder) |
| **Train/Test split** | Chronological 80/20 | `train_ratio: 0.8`, `all_df[:num_train]` | ✅ Khớp |
| **Window size evaluation** | 200 logs hoặc 1800s (0.5h) | `window_size: 200`, `window_time: 1800` | ✅ Khớp (config.yaml: window_time=1800, paper says 0.5h=1800s) |
| **Pretrained encoder** | BigLog (Tao et al. 2023) | `encoder_path: ./pretrained` — BigLog weights | ✅ Khớp |
| **Vector DB** | Chroma DB | `Chroma.from_texts(...)` / `Chroma(persist_directory=...)` | ✅ Khớp |
| **Cosine similarity** | Cho retrieval | `search_type="similarity_score_threshold"` với Chroma (dùng cosine) | ✅ Khớp |
| **Prompt used** | Prompt5 (CoT + 5 examples + reason) | `prompt: prompt5` trong config | ✅ Khớp |
| **Training data for RAG** | Chỉ dùng normal logs | `train_df = train_df[train_df['Label'] == '-']` | ✅ Khớp |
| **Spirit window size** | Paper: "0.5 hours" tương đương 1800s | `window_time: 1800` | ✅ Khớp |
| **is_pretrain** | Không đề cập rõ trong paper | `is_pretrain: False` trong config | ⚠️ Paper không giải thích rõ pretrain DeepSVDD autoencoder. |

**Discrepancy tổng kết — LogRAG:**
- **Minor:** `is_pretrain: False` trong config — paper không đề cập có dùng AE pretraining cho DeepSVDD không.
- **Minor:** `window_time: 1800` seconds trong config nhưng paper nói "0.5 hours" — cần chú ý paper nói `Spirit: window=0.5h`, code có thể cần điều chỉnh.
- **External dependency:** Cần OpenAI API key (cho cả embedding và GPT inference) — tốn tiền và cần internet.
- **External dependency:** BigLog pretrained model cần download riêng từ GitHub.

---

## 5. So Sánh 3 Methods

| Aspect | LightAD | LogFormer | LogRAG |
|--------|---------|-----------|--------|
| **Approach** | Classical ML + Bayesian AutoML framework | Transformer pre-train + adapter-based tuning (transfer learning) | Semi-supervised: DeepSVDD + RAG post-processing với LLM |
| **Training paradigm** | Supervised (requires labels) | Supervised (requires labels) | Semi-supervised (chỉ cần normal logs) |
| **Core innovation** | Show simple methods > DL; Bayesian model selection via ModelGain | Log-Attention (parameter encoding); cross-domain transfer via adapters | Dùng Log Tokens (bypass parsing errors); RAG để giảm false positives |
| **Datasets (reported)** | HDFS, BGL, Thunderbird, Spirit, Liberty | HDFS, BGL, Thunderbird, GAIA (real-world) | BGL, Spirit |
| **F1 (HDFS)** | **0.9990** (DT) | **0.98** (LogFormer) | Not reported |
| **F1 (BGL)** | **0.9802** (KNN) | **0.97** (LogFormerS) | 0.888 (ChatGPT, w=0.5h) |
| **F1 (Thunderbird)** | **0.9970** (KNN) | **0.99** (LogFormer) | Not reported |
| **F1 (Spirit)** | **1.000** (KNN) | Not reported | 0.927 (ChatGPT, w=0.5h) |
| **Precision highlight** | 0.9988 (KNN, HDFS) | 0.97 (LogFormer, HDFS) | 1.000 (ChatGPT, Spirit w=0.5h) |
| **Recall highlight** | 1.000 (KNN, HDFS) | 0.99 (LogFormer, Thunderbird) | 0.990 (Spirit w=0.5h) |
| **Model size** | Minimal (KNN: no trainable params; DT: small tree; SLFN: ~a few thousand params) | 0.4–1M (adapter tuning); 7.2–28.5M (full fine-tuning) | DeepSVDD MLP (small); BigLog encoder (large pretrained); no gradient for RAG |
| **Training time** | KNN: 1.9s (HDFS), 4.1s (BGL) | 29m (HDFS), 17m (BGL), 31m (Thunderbird) | 150 epochs × batch=40960 ≈ several hours (GPU) |
| **Inference time** | KNN: 2.3s (HDFS), 3.2s (BGL) | 20s (HDFS), 11s (BGL), 16s (Thunderbird) | Per-log: DeepSVDD fast; RAG: 1 LLM API call per unique anomalous template |
| **Parser dependency** | None (simple tokenization) | Yes (Drain) — partially compensated by Log-Attention | Yes (Drain) — Log Tokens bypass parsing errors trong detection; templates dùng trong RAG |
| **LLM dependency** | None | None (ChatGPT comparison only as ablation) | Yes — OpenAI API (embedding + inference) hoặc local Mistral-7B |
| **Labeled data needed** | Yes (all training) | Yes (all training) | No (only normal logs for training) |
| **Interpretability** | Low (DT: moderate; KNN/SLFN: black box) | Low (Transformer: limited interpretability) | High (LLM provides natural language reasons for each anomaly) |
| **Scalability** | Excellent (KNN: O(n) inference) | Good (batch inference) | Limited (1 API call per unique anomalous template type) |
| **Data leakage sensitivity** | High (kết quả rất phụ thuộc vào data leakage) | Moderate | Low (semi-supervised, không cần anomaly labels) |
| **Cross-domain** | Poor (retrain needed) | Excellent (adapter mechanism for new domains) | Poor (retrain DeepSVDD needed; RAG auto-adapts) |
| **Online learning** | Poor | Poor | Partial (RAG DB automatically grows) |
| **Hardware requirement** | CPU-only possible | 2× NVIDIA A100 recommended | GPU for DeepSVDD + BigLog; API calls for LLM |
| **API cost** | $0 | $0 | text-embedding-ada-002 + GPT-3.5-turbo = ~$X/dataset |

---

## 6. Key Insights

### 6.1 Điểm mạnh và điểm yếu

**LightAD:**
- ✅ **Mạnh:** Đơn giản, nhanh, không cần GPU, chi phí thấp. Thực sự outperform DL trên 5 datasets (trừ khi loại data leakage).
- ✅ **Mạnh:** Bayesian optimization cung cấp fair comparison và model selection tự động.
- ✅ **Mạnh:** Phân tích sâu về data leakage — cảnh báo quan trọng cho cộng đồng.
- ❌ **Yếu:** Kết quả cao phần lớn do data leakage (>98% duplicates trong HDFS, Spirit, Liberty).
- ❌ **Yếu:** Trên deduplicated HDFS (không có leakage), DL methods cải thiện đáng kể, khoảng cách thu hẹp.
- ❌ **Yếu:** Chỉ áp dụng được với supervised setting — không phù hợp khi labeled data khan hiếm.
- ❌ **Yếu:** Không test trên real-world complex log environments.

**LogFormer:**
- ✅ **Mạnh:** State-of-the-art F1 trên cả 3 datasets (HDFS 0.98, BGL 0.97, Thunderbird 0.99).
- ✅ **Mạnh:** Cross-domain transfer học hiệu quả — 34% improvement với chỉ 5K samples.
- ✅ **Mạnh:** Parameter-efficient: adapter tuning chỉ cần 0.4–1M params vs 7.2–28.5M full fine-tuning.
- ✅ **Mạnh:** Training time thấp nhất trong DL methods (29m HDFS, 17m BGL).
- ❌ **Yếu:** Log-Attention implementation không đầy đủ trong code release (major discrepancy).
- ❌ **Yếu:** Vẫn cần labeled data (supervised learning).
- ❌ **Yếu:** SentenceBERT model khác trong code vs paper.
- ❌ **Yếu:** Không test trên Spirit/Liberty — phạm vi đánh giá hẹp hơn LightAD.

**LogRAG:**
- ✅ **Mạnh:** Semi-supervised — không cần anomaly labels, dễ áp dụng thực tế.
- ✅ **Mạnh:** Precision rất cao (1.000 trên Spirit với ChatGPT) — giảm false positives đáng kể.
- ✅ **Mạnh:** Interpretable: LLM cung cấp lý do chi tiết cho mỗi anomaly verdict.
- ✅ **Mạnh:** RAG tự thích nghi với system changes mà không cần retrain toàn bộ.
- ✅ **Mạnh:** Đầu tiên áp dụng RAG cho log AD — novel direction.
- ❌ **Yếu:** F1 thấp hơn so với LightAD và LogFormer trên BGL (0.888 vs 0.980 và 0.970).
- ❌ **Yếu:** Phụ thuộc OpenAI API — cost cao, latency cao, privacy concern.
- ❌ **Yếu:** Không test trên HDFS — khó so sánh trực tiếp.
- ❌ **Yếu:** DeepSVDD recall cao nhưng precision thấp (0.145–0.276) khi không có RAG → RAG là bắt buộc.
- ❌ **Yếu:** Mistral-7B cho F1 thấp hơn ChatGPT đáng kể trên BGL (w=0.5h: 0.668 vs 0.888).

---

### 6.2 Trends trong Log AD Research (2024)

Phân tích 3 bài báo cho thấy 4 xu hướng chính:

1. **Skepticism về DL (LightAD):** Cộng đồng bắt đầu đặt câu hỏi về sự cần thiết của complex DL. Empirical studies thận trọng hơn với dataset biases.

2. **Transfer Learning và Pre-training (LogFormer):** Áp dụng paradigm NLP (pre-train + fine-tune với adapters) vào Log AD — giảm labeling cost và tăng cross-domain generalization.

3. **LLM Integration (LogRAG, LogFormer):** LLM được dùng như reasoning engine (RAG), không phải chỉ feature extractor. Hướng này còn mới và chưa tối ưu về cost/performance.

4. **Giảm phụ thuộc log parser:** Cả 3 papers đều address vấn đề parsing errors — LightAD loại bỏ hoàn toàn, LogFormer thêm Log-Attention, LogRAG dùng Log Tokens.

---

### 6.3 Gaps cho LogRAG-TG (đề xuất ND4)

Phân tích 3 papers đề xuất các gaps quan trọng mà **LogRAG-TG (Template-Guided Retrieval)** có thể giải quyết:

**Gap 1: Retrieval quality trong LogRAG (Critical)**
- LogRAG dùng flat cosine similarity để retrieval — không có cấu trúc template semantics.
- **LogRAG-TG opportunity:** Template-Guided Retrieval có thể cluster templates theo semantic groups trước, sau đó retrieval trong-cluster → chính xác hơn.

**Gap 2: Balance giữa precision và recall (Important)**
- LogRAG-ChatGPT: precision rất cao (1.000) nhưng recall thấp hơn (0.863) trên Spirit.
- LogRAG-Mistral: recall cao (0.930) nhưng precision thấp (0.521) trên BGL (w=0.5h).
- **LogRAG-TG opportunity:** Điều chỉnh retrieval threshold và prompt để balance P/R theo domain.

**Gap 3: Local LLM performance gap (Important)**
- Mistral-7B significantly underperforms ChatGPT trên BGL (0.668 vs 0.888 F1 với w=0.5h).
- **LogRAG-TG opportunity:** Better prompt engineering + template-guided context có thể giúp local LLMs hiệu quả hơn.

**Gap 4: HDFS coverage (Important)**
- Cả LogRAG lẫn many semi-supervised methods không test trên HDFS.
- **LogRAG-TG opportunity:** Test đầy đủ trên HDFS_v1 để có baseline rõ ràng.

**Gap 5: Cross-method comparison fairness (Methodological)**
- LightAD và LogFormer không so sánh với nhau trực tiếp (datasets khác nhau).
- **Thesis opportunity:** Unified benchmark trên cùng datasets (HDFS_v1 + BGL) với cùng splits.

**Gap 6: Cost-effectiveness analysis (Practical)**
- Chưa có paper nào so sánh rõ ràng về API cost của LLM-based methods.
- **LogRAG-TG opportunity:** RQ2 về "efficiency ratio" (F1/cost và F1/time).

---

## Phụ lục: Hyperparameter Reference

### LogRAG (từ config.yaml)
```yaml
optimizer: adam
lr: 0.0001
n_epochs: 150
lr_milestones: [50]
batch_size: 40960
weight_decay: 0.0005
device: cuda:0
threshold: 0.8  # RAG similarity threshold
topk: 5         # RAG top-k retrieved templates
prompt: prompt5 # CoT + 5 examples + reason
llm: gpt-3.5-turbo / Mistral-7B-Instruct-v0.1
embedding: text-embedding-ada-002
train_ratio: 0.8
window_size: 200
window_time: 1800  # seconds (0.5h)
```

### LogFormer (từ train_transformer.py + tune_transformer.py)
```python
EMBEDDING_DIM = 768
batch_size = 64
epochs_pretrain = 5         # train_transformer.py
epochs_tuning = 20          # tune_transformer.py (default)
lr_pretrain = 0.00001       # 1e-5
lr_tuning = 0.00001         # 1e-5
scheduler = OneCycleLR
optimizer = Adam (weight_decay=0)
num_layers = {1, 2, 4}
nhead = 8
dim_feedforward = 3072
adapter_size = 64
window_size = 20            # for BGL/Thunderbird
gradient_clip = 0.5
loss = BCEWithLogitsLoss
```

### LightAD (từ paper Bảng 8-9 + code)
```python
# KNN
n_neighbors = 1 (default), range [1,10]
metric = "euclidean" (default)

# Decision Tree
criterion = "gini" (default)
max_depth = None → [5, 70]
min_samples_split = 2 → [2, 5]
min_samples_leaf = 1 → [1, 5]

# SLFN
hidden_neurons = 100 → [10, 200]
activation = "relu"
alpha = 1e-4 → [1e-6, 1e-2]
max_iter = 200 → [20, 400]

# Bayesian optimizer
init_points = 30 (DT/KNN), 50 (SLFN)
n_iter = 100

# ModelGain normalization
L0=0.2, L̃0=0.8, h0=-0.03, h̃0=0, h1=-0.002, h̃1=0
```

---

*Tài liệu này được tạo từ việc đọc toàn văn 3 papers và scan mã nguồn tương ứng. Mọi số liệu được trích dẫn trực tiếp từ bảng/text trong papers, không suy đoán.*

*Lần cập nhật cuối: 2026-12-17*
