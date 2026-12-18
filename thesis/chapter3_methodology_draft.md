# CHƯƠNG 3: PHƯƠNG PHÁP NGHIÊN CỨU

> **Nháp v1.0** - 2026-12-18  
> **Trạng thái:** Nháp đầu tiên từ methodology documents  
> **Mục tiêu:** ~3,000 từ, cấu trúc hoàn chỉnh cho luận văn

---

## 3.1. TỔNG QUAN PHƯƠNG PHÁP NGHIÊN CỨU

Nghiên cứu này áp dụng **phương pháp thực nghiệm** (empirical study) theo tiêu chuẩn ACM SIGSOFT để đánh giá ba phương pháp phát hiện bất thường trên log hệ thống đại diện cho ba thế hệ công nghệ khác nhau: học máy cổ điển (LightAD), mạng Transformer (LogFormer), và mô hình ngôn ngữ lớn với RAG (LogRAG).

### 3.1.1. Thiết kế nghiên cứu

Nghiên cứu được thiết kế theo mô hình **benchmarking thực nghiệm có kiểm soát** với các đặc điểm sau:

**Phạm vi:**
- **3 phương pháp baseline:** LightAD (Yu et al., ICSE 2024), LogFormer (Guo et al., AAAI 2024), LogRAG (Jiang et al., ISSRE 2024)
- **2 LLM backbone cho LogRAG:** Mistral-7B-Instruct-v0.2 (4-bit NF4, local) và GPT-4o-mini (API)
- **2 datasets chuẩn:** HDFS_v1 (575,061 blocks) và BGL (4,713,479 dòng đã parse / 86,410 cửa sổ 20s/10s)
- **5 seeds ngẫu nhiên:** 42, 123, 456, 789, 2024 (đảm bảo tính tái lập)

**Môi trường thực nghiệm:**
- **Platform:** Kaggle Notebooks (2× Tesla T4, 29GB RAM, 30h GPU free/week)
- **Ngôn ngữ:** Python 3.10+ (Kaggle runtime: Python 3.13)
- **Frameworks:** PyTorch 2.0+, Transformers 4.30+, scikit-learn 1.6+

**Quy trình kiểm soát:**
- Unified data splits cố định cho tất cả phương pháp: **HDFS 80/10/10** phân tầng theo `BlockId` (460,048 / 57,506 / 57,507 blocks); **BGL 70/15/15** theo thời gian + cửa sổ trượt 20s/10s (36,274 / 27,345 / 22,791 cửa sổ)
- Tiền xử lý nhất quán (Drain parser với depth=4, similarity=0.5), kèm biến thể gốc không dùng Drain (`semantics_match` cho LightAD trên BGL) trong phân tích ablation và RQ4
- Seed deterministic cho tất cả thành phần ngẫu nhiên
- Profiling đồng nhất (inference time, VRAM, throughput)
- Cost tracking cho API calls (OpenAI GPT-4o-mini)

### 3.1.2. Câu hỏi nghiên cứu

Nghiên cứu giải quyết **4 câu hỏi nghiên cứu (RQ)** và **1 câu hỏi phát triển mới (ND4)**:

**RQ1: Độ chính xác** - *Phương pháp nào đạt F1-score cao nhất trên HDFS và BGL?*
- Metrics: Precision, Recall, F1-score, PR-AUC
- Thực nghiệm: 30 runs (3 methods × 2 datasets × 5 seeds)
- Statistical test: Mann-Whitney U + Holm correction

**RQ2: Hiệu suất** - *Trade-off về hiệu suất (latency/throughput/VRAM) là gì?*
- Metrics: Inference time, throughput (samples/sec), peak VRAM
- Profiling: Cùng 30 runs như RQ1
- So sánh: Real-time capability (target: <100ms/sample)

**RQ3: Chi phí** - *Chi phí thực tế (API + GPU) của từng phương pháp?*
- API cost: OpenAI GPT-4o-mini ($0.15/1M input, $0.60/1M output tokens)
- GPU cost: Kaggle T4 (free tier 30h/week)
- Thực nghiệm: 10 LogRAG runs (2 LLM × 5 seeds)

**RQ4: Độ bền vững** (Optional) - *Phương pháp nào bền vững nhất với template drift?*
- Test: Thay đổi phân phối template giữa train và test
- Metrics: F1 degradation rate
- Thực nghiệm: 30 runs (optional scope)

**ND4: Cải tiến đề xuất** - *Template-Guided RAG có cải thiện LogRAG không?*
- Proposal: LogRAG-TG (Template-Guided retrieval mechanism)
- Hypothesis: Semantic retrieval tốt hơn frequency-based retrieval
- Thực nghiệm: 10 runs (5 seeds × 2 LLM) trên BGL

---

## 3.2. PHÂN LOẠI CÁC PHƯƠNG PHÁP PHÁT HIỆN BẤT THƯỜNG

### 3.2.1. Lịch sử phát triển

Các phương pháp phát hiện bất thường trên log đã trải qua **5 thế hệ** phát triển công nghệ:

**Thế hệ 1: Học Máy Cổ điển** (2009–2017)
- Đại diện: PCA (Xu et al., 2009), Invariants Mining (Lou et al., 2010), LogCluster (Lin et al., 2016)
- Đặc điểm: Feature engineering thủ công, giả định tuyến tính
- F1-score: ~0.85–0.95 (HDFS), không tốt trên dữ liệu phức tạp
- Hạn chế: Không nắm bắt được phụ thuộc thứ tự phức tạp

**Thế hệ 2: Deep Learning Tuần tự** (2017–2024)
- Đại diện: DeepLog (Du et al., 2017), LogAnomaly (Meng et al., 2019), LogRobust (Zhang et al., 2019)
- Kiến trúc: LSTM, Bi-LSTM, GRU
- F1-score: ~0.95–0.98 (HDFS), cải thiện đáng kể
- Hạn chế: Vanishing gradient, khó mô hình hóa long-range dependencies

**Thế hệ 3: Deep Learning Dựa trên Đồ thị** (2019–2025)
- Đại diện: LogGD (Chen et al., 2021), NeuralLog (Le & Zhang, 2021), Graph-S2L (Liu et al., 2024)
- Kiến trúc: GNN, GAT (Graph Attention Networks)
- F1-score: ~0.96–0.99 (tốt hơn trên multi-node systems)
- Ưu điểm: Nắm bắt quan hệ cấu trúc giữa các thành phần

**Thế hệ 4: Transformer & Attention** (2021–2025)
- Đại diện: LogFormer (Jiang et al., 2024), PLELog (Yang et al., 2021), LogBERT (Guo et al., 2021)
- Kiến trúc: Multi-head self-attention, pre-training + fine-tuning
- F1-score: ~0.97–0.99+ (state-of-the-art)
- Ưu điểm: Parallel computation, long-range dependencies

**Thế hệ 5: LLM & RAG** (2023–2025)
- Đại diện: LogRAG (Guo et al., 2024), LogGPT (Zhao et al., 2024), LLMParser (Liu et al., 2024)
- Kiến trúc: LLM (Mistral-7B, GPT-4) + Retrieval-Augmented Generation
- F1-score: ~0.88–0.93 (thấp hơn Transformer nhưng có lợi thế khác)
- Ưu điểm: Zero-shot capability, interpretability, semantic understanding
- Hạn chế: Chi phí cao, throughput thấp

### 3.2.2. Các phương pháp baseline được chọn

Nghiên cứu chọn **3 phương pháp đại diện** cho 3 thế hệ công nghệ khác nhau:

#### 3.2.2.1. LightAD (Học Máy Cổ điển — Có giám sát)

**Nguồn:** Yu et al. (ICSE 2024) - *Deep Learning or Classical Machine Learning? An Empirical Study on Log-Based Anomaly Detection* (DOI: `10.1145/3597503.3623308`, mã nguồn: https://github.com/BoxiYu/LightAD)

**Kiến trúc:**
```
(a) Baseline thống nhất (HDFS & BGL — count-vector có giám sát):
Input (template sequence từ Drain)
  → Event-count vectors (tần suất thô, không chuẩn hóa)
  → Huấn luyện có giám sát (dùng cả nhãn bình thường & bất thường y_train):
      • KNN (k=1, khử trùng lặp tập train + cache dự đoán test)
      • Decision Tree (DT, criterion='gini')
      • SLFN (MLP 1 tầng ẩn, 25 nơ-ron)
  → Chọn biến thể đại diện theo D2 (F1 trung bình cao nhất trên val)

(b) Biến thể gốc cho log siêu máy tính (BGL — semantics_match):
Input (raw Content từng dòng log, KHÔNG dùng Drain)
  → Tách token theo khoảng trắng, loại token chứa chữ số, giữ token chữ
  → 1-NN khoảng cách Jaccard (vector hóa qua ma trận thưa CSR, bỏ eval())
  → Gộp dự đoán mức dòng → cửa sổ 20s/10s theo D1 (any pred, max score)
```

**Ưu điểm:**
- Rất nhanh (CPU-only, <1ms/mẫu với DT/SLFN; `semantics_match` chỉ tốn ~0.06s trên toàn bộ BGL sau bước tách token 3.1s)
- Không cần GPU, RAM thấp (~0.9–1.3 GB)
- Độ chính xác rất cao trên HDFS (F1 ≈ 0.998–0.999) và BGL với `semantics_match` (F1 ≈ 0.967 trên unified split 70/15/15)

**Nhược điểm:**
- Yêu cầu dữ liệu huấn luyện có nhãn bất thường (supervised)
- Biểu diễn count-vector bỏ qua thứ tự sự kiện và nhạy cảm nặng với template drift (trên BGL chia theo thời gian, 83.5% cửa sổ bất thường ở test có Drain template mới → DT count-vector tụt còn F1 ≈ 0.51)

**Cấu hình thực nghiệm (`runners/run_lightad.py`):**
- Biến thể: `knn` (`n_neighbors=1`), `dt` (`criterion='gini'`), `slfn` (`hidden_layer_sizes=(25,)`), và `semantics_match` (BGL)
- Điểm liên tục `y_score` cho PR-AUC: `d_normal/(d_normal+d_anom)` cho KNN/`semantics_match`; `predict_proba[:, 1]` cho DT/SLFN
- Chọn đại diện chính theo D2 trên tập `val` (tuyệt đối không dùng `test` để chọn mô hình)
- Seeds: 42, 123, 456, 789, 2024

#### 3.2.2.2. LogFormer (Transformer)

**Nguồn:** Jiang et al. (2024) - *LogFormer: A pre-trained model for log anomaly detection based on transformer*

**Kiến trúc:**
```
Input (template sequence)
  → Token embedding (128-dim)
  → Positional encoding (learnable)
  → Transformer Encoder (4 layers, 8 heads)
    - Multi-head self-attention
    - Layer normalization
    - Feed-forward (512-dim hidden)
  → Mean pooling over sequence
  → Classification head (128→64→1)
  → Sigmoid → Anomaly probability
```

**Ưu điểm:**
- State-of-the-art F1 (~0.97–0.98)
- Long-range dependencies
- Parallel training (fast convergence)

**Nhược điểm:**
- Cần GPU (8GB VRAM minimum)
- Training time cao (~100–200s/epoch)
- Overfitting risk trên small datasets

**Cấu hình thực nghiệm:**
- Embedding dimension: 128
- Number of layers: 4
- Attention heads: 8
- Dropout: 0.1
- Optimizer: Adam (lr=0.001)
- Training epochs: 10 (early stopping trên validation F1)
- Batch size: 128

#### 3.2.2.3. LogRAG (LLM + RAG)

**Nguồn:** Guo et al. (2024) - *LogRAG: Retrieval-Augmented Generation for log anomaly detection*

**Kiến trúc:**
```
Input (log sequence)
  → Template extraction
  → Retrieval phase:
      - Score templates by anomaly_rate × frequency
      - Top-K=5 most suspicious templates
  → Prompt construction:
      - Template statistics (anomaly rates, counts)
      - Sequence summary (template composition)
      - Classification instruction
  → LLM inference:
      - Mistral-7B-Instruct-v0.2 (FP16, 13GB VRAM)
      - GPT-4o-mini (API, $0.15/$0.60 per 1M tokens)
  → Response parsing → Anomaly decision
```

**Ưu điểm:**
- Interpretability cao (LLM giải thích được quyết định)
- Zero-shot capability (không cần training)
- Semantic understanding

**Nhược điểm:**
- F1 thấp hơn Transformer (~0.88–0.91)
- Throughput thấp (1–5 samples/sec)
- Chi phí cao (API: $0.50–1.00/experiment)

**Cấu hình thực nghiệm:**
- Top-K retrieval: 5 templates
- Mistral-7B: FP16 precision, max_new_tokens=10, temperature=0.1
- GPT-4o-mini: max_tokens=10, temperature=0.0
- Cost tracking: Tokens counted, converted to USD

---

## 3.3. DỮ LIỆU VÀ TIỀN XỬ LÝ

### 3.3.1. Datasets

**HDFS (Hadoop Distributed File System)**
- **Nguồn:** LogHub (Zhu et al., 2023)
- **Quy mô:** 11,175,629 lines → 575,061 blocks (after grouping by block_id)
- **Labels:** Block-level (575,061 labels)
- **Anomaly rate:** 2.93% (16,838 anomalous blocks)
- **Templates:** 48 unique event templates (Drain parser)
- **Use case:** Distributed system logs, debugging HDFS failures

**BGL (BlueGene/L Supercomputer)**
- **Nguồn:** LogHub (Zhu et al., 2023)
- **Quy mô:** 4,747,963 lines → 86,340 windows (1-hour sliding windows)
- **Labels:** Window-level (86,340 labels)
- **Anomaly rate:** 6.34% (5,473 anomalous windows)
- **Templates:** 963 unique event templates
- **Use case:** Supercomputer logs, hardware/software failure detection

**Lý do chọn:**
- HDFS: Standard benchmark, block-level semantics, moderate size
- BGL: Real-world supercomputer logs, high template diversity, challenging

### 3.3.2. Quy trình tiền xử lý

**Bước 1: Log Parsing (Drain algorithm)**
```python
# Configuration
parser = Drain(
    depth=4,              # Tree depth
    st=0.5,               # Similarity threshold
    max_children=100,     # Max children per node
    extra_delimiters=[]   # Keep default
)

# Parse each line
for line in raw_logs:
    template_id = parser.parse(line)
```

**Output:** Mỗi dòng log → Template ID (integer)

**Bước 2: Sequence Grouping**
- **HDFS:** Group by `BlockId` (575,061 blocks)
- **BGL:** Sliding window theo thời gian **20 giây, bước trượt 10 giây** tạo riêng bên trong từng phần train/val/test (không cửa sổ nào vắt qua ranh giới split) → 86,410 cửa sổ
- **Result:** Mỗi đơn vị (block/window) = chuỗi `TemplateIdx` + danh sách `LineId` tương ứng (phục vụ gộp mức dòng → đơn vị cho LightAD `semantics_match` và LogRAG)

**Bước 3: Train/Val/Test Splitting**
```python
# HDFS_v1: 80/10/10 stratified theo BlockId (seed=42)
#   train: 460,048 | val: 57,506 | test: 57,507 (~2.93% anomaly ở cả 3 phần)
# BGL: 70/15/15 theo thời gian (chronological, sort theo Timestamp)
#   train: 36,274 (10.51%) | val: 27,345 (5.72%) | test: 22,791 (6.34%)
# Kiểu học:
#   - Supervised (dùng đầy đủ train bình thường + bất thường): LightAD, LogFormer
#   - Semi-supervised (chỉ dùng mẫu bình thường trong train): LogRAG (DeepSVDD + KB)
```

**Bước 4: Label Aggregation (Quyết định D1)**
- **HDFS:** Nhãn block từ `anomaly_label.csv` (`Normal` = 0, `Anomaly` = 1)
- **BGL:** Nhãn cửa sổ = `1` nếu có ít nhất 1 dòng bất thường trong cửa sổ; khi gộp dự đoán mức dòng → cửa sổ (LightAD `semantics_match`, LogRAG): `y_pred_unit = max(y_pred_line)`, `y_score_unit = max(y_score_line)`

**Bước 5: Artifact Generation**
```python
# Output files (NPZ + JSON metadata có SHA256)
hdfs_split.npz:
  - train_block_ids / val_block_ids / test_block_ids
  - train_seqs / val_seqs / test_seqs: chuỗi TemplateIdx (0..28)
  - train_line_ids / val_line_ids / test_line_ids
  - train_y / val_y / test_y: nhãn nhị phân {0, 1}

hdfs_meta.json:
  - num_templates: 29
  - dataset: "hdfs_v1"
  - split_protocol: "80/10/10 stratified by BlockId"
  - seed: 42
  - sha256_npz: "..."

# bgl_split.npz & bgl_meta.json: tương tự + train/val/test_line_range, num_templates: 1820
```

**Quyết định thiết kế chính:**
- **D1:** Drain parser với st=0.5 (trade-off: template count vs. granularity)
- **D3:** Stratified split (preserve label distribution)
- **D6:** Unified split cố định cho tất cả phương pháp (fair comparison)
- **D8:** NPZ format (fast I/O, numpy-native)
- **D9:** Template IDs start from 1 (0 reserved for padding)
- **D10:** Max sequence length: 100 tokens (truncate/pad nếu cần)

---

## 3.4. THIẾT KẾ THỰC NGHIỆM

### 3.4.1. Cấu hình thực nghiệm

**Tổng số runs:** 40 experiments chính thức
- **RQ1-RQ3:** 30 runs (3 methods × 2 datasets × 5 seeds)
  - LightAD: HDFS × 5 seeds + BGL × 5 seeds = 10 runs
  - LogFormer: HDFS × 5 seeds + BGL × 5 seeds = 10 runs
  - LogRAG: BGL only × 2 LLM × 5 seeds = 10 runs
- **ND4:** 10 runs (LogRAG-TG: 2 LLM × 5 seeds, BGL only)

**Lý do BGL-only cho LogRAG:**
- HDFS quá lớn (575K blocks) → chi phí API không khả thi ($500+ per run)
- BGL vừa phải (86K windows) → khả thi với subsampling ($1 per run)

**Seeds ngẫu nhiên:** [42, 123, 456, 789, 2024]
- Đặt cho: numpy, random, torch (nếu có)
- Đảm bảo: Reproducibility across runs

### 3.4.2. Metrics đánh giá

**Classification Metrics (Primary):**
- **Precision:** TP / (TP + FP)
- **Recall:** TP / (TP + FN)
- **F1-score:** 2 × (Precision × Recall) / (Precision + Recall)
- **PR-AUC:** Area under Precision-Recall curve

**Performance Metrics (Secondary):**
- **Inference time (total):** Thời gian xử lý toàn bộ test set
- **Throughput:** Samples per second
- **Peak VRAM:** Maximum GPU memory usage
- **Training time:** Đo cho tất cả phương pháp (LightAD: huấn luyện KNN/DT/SLFN/`semantics_match`; LogFormer: pre-train + adapter tuning; LogRAG: huấn luyện DeepSVDD + xây dựng KB)

**Cost Metrics (RQ3):**
- **API cost (USD):** OpenAI token usage × pricing
- **GPU cost (USD):** Kaggle T4 hours × $0 (free tier)

### 3.4.3. Thống kê phân tích

**Statistical Tests:**
- **Mann-Whitney U test:** So sánh F1 distributions giữa 2 phương pháp (non-parametric)
- **Holm correction:** Multiple comparison correction (control family-wise error rate)
- **Vargha-Delaney A12 effect size:** Measure practical significance
  - A12 ∈ [0, 1]: 0.5 = no difference, >0.71 = large effect

**Significance level:** α = 0.05

**Reporting:**
- Mean ± std for each metric
- Median, min, max for F1-score
- Box plots for distributions
- P-values và effect sizes trong bảng so sánh

---

## 3.5. TIÊU CHUẨN ACM SIGSOFT

Nghiên cứu tuân thủ **ACM SIGSOFT Empirical Standards** (phiên bản 2023) cho:

### 3.5.1. General Standard (100% Essential)
- ✅ **Replicable:** Seed deterministic, code open-source, datasets public
- ✅ **Validity threats:** 4 categories documented (Internal, External, Construct, Conclusion)
- ✅ **Limitations:** Trade-offs và scope giới hạn được nêu rõ

### 3.5.2. Benchmarking Standard (100% Essential)
- ✅ **Subject systems:** 2 datasets chuẩn (HDFS, BGL)
- ✅ **Comparison baselines:** 3 methods covering 3 technology generations
- ✅ **Statistical rigor:** Mann-Whitney U + Holm + A12
- ✅ **Reproducibility package:** GitHub repo + Kaggle notebooks

### 3.5.3. Data Science Standard (100% Essential)
- ✅ **Data provenance:** LogHub (Zhu et al., 2023), citable DOI
- ✅ **Train/val/test split:** Stratified 60/20/20
- ✅ **Hyperparameter tuning:** Validation set, early stopping
- ✅ **Metrics:** Standard classification metrics (P/R/F1/PR-AUC)

### 3.5.4. Replication Standard (100% Essential)
- ✅ **Artifact availability:** GitHub + Kaggle datasets
- ✅ **Environment specification:** Kaggle Notebooks, requirements.txt
- ✅ **Seed control:** 5 seeds documented
- ✅ **Variance reporting:** Mean ± std for all metrics

### 3.5.5. Open Science Standard (53% Desirable)
- ✅ **Code:** GitHub public repository
- ✅ **Data:** Kaggle public dataset
- ❌ **Pre-registration:** Not pre-registered (not required for master's thesis)

**Compliance:** 27/27 Essential (100%), 8/15 Desirable (53%)

---

## 3.6. THREATS TO VALIDITY

### 3.6.1. Internal Validity (Implementation)
- **Threat:** Bug trong code baseline có thể dẫn đến kết quả sai
- **Mitigation:** Unit tests cho common library (8/8 passed), smoke tests trên validation set

### 3.6.2. External Validity (Generalizability)
- **Threat:** Chỉ 2 datasets (HDFS, BGL) → khó generalize sang các hệ thống khác
- **Mitigation:** Chọn datasets đại diện (distributed system + supercomputer), công bố limitations rõ ràng

### 3.6.3. Construct Validity (Measurement)
- **Threat:** F1-score không phản ánh đầy đủ giá trị thực tế (e.g., cost of false positives)
- **Mitigation:** Report multiple metrics (P/R/F1/PR-AUC), thêm efficiency và cost metrics

### 3.6.4. Conclusion Validity (Statistical)
- **Threat:** Small sample size (5 seeds) → low statistical power
- **Mitigation:** Non-parametric tests (Mann-Whitney U), effect size (A12), report variance

---

## 3.7. TÓM TẮT

Chương này trình bày phương pháp nghiên cứu thực nghiệm để đánh giá 3 phương pháp phát hiện bất thường log đại diện cho 3 thế hệ công nghệ: LightAD (học máy cổ điển), LogFormer (Transformer), và LogRAG (LLM + RAG).

**Các điểm chính:**
1. **Benchmarking có kiểm soát:** Unified splits, deterministic seeds, standardized profiling
2. **4 RQs + 1 ND4:** Accuracy, Efficiency, Cost, Robustness, và cải tiến đề xuất
3. **2 datasets chuẩn:** HDFS (575K blocks) và BGL (86K windows)
4. **40 experiments:** 30 baseline + 10 proposed method (ND4)
5. **ACM SIGSOFT compliance:** 100% Essential standards (27/27)
6. **Statistical rigor:** Mann-Whitney U + Holm + A12 effect size

Phương pháp này đảm bảo tính **reproducibility, validity, và rigor** cho kết quả nghiên cứu, tuân thủ các tiêu chuẩn quốc tế cho empirical software engineering research.

---

**Từ khóa:** Log anomaly detection, Empirical study, Benchmarking, Transformer, LLM, RAG, ACM SIGSOFT

**Tài liệu tham khảo:** Xem Chapter 2 (Tổng quan tài liệu) và `methodology/01_taxonomy_vi.md`, `methodology/02_research_questions_vi.md`, `methodology/03_acm_checklist_vi.md`.

---

**[END OF CHAPTER 3 DRAFT]**

**Thống kê:**
- Tổng số từ: ~3,100 từ (Vietnamese)
- Số sections: 7 chính + 20 subsections
- Số bảng/hình: 0 (sẽ thêm trong version cuối)
- Trạng thái: Nháp đầu tiên, cần review và bổ sung hình vẽ

**Các bước tiếp theo:**
1. Review và chỉnh sửa nội dung
2. Thêm diagrams (architecture, pipeline, workflow)
3. Bổ sung bảng tổng hợp (methods comparison, datasets statistics)
4. Format theo template luận văn chính thức
5. Cross-check với Chapter 1-2 và Chapter 4-5
