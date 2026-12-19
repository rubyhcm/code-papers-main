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
- **3 phương pháp baseline:** LightAD (Yu et al., ICSE 2024), LogFormer (Guo et al., AAAI 2024), LogRAG (Zhang et al., ISSRE 2024)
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
- **Thực nghiệm:** 85 runs baseline chính thức (5 seeds trên HDFS & BGL cho toàn bộ biến thể LightAD, LogFormer và LogRAG — chi tiết tại Mục 3.4.1) + **20 runs chính thức & 3 runs ablation ND4 (`LogRAG-TG`)** + 2 bộ lưu trữ đối chiếu quy mô LLM (`gpt-4.1-mini` & `gpt-4o-mini`)
- Statistical test: Mann-Whitney U + Holm correction

**RQ2: Hiệu suất** - *Trade-off về hiệu suất (latency/throughput/VRAM) là gì?*
- Metrics: Inference time, throughput (samples/sec), peak VRAM
- Profiling: Cùng 85 runs baseline như RQ1 (tự động ghi vào `cost.json` qua `common/profiler.py`)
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
- Đại diện: LogRAG (Zhang et al., ISSRE 2024), LogGPT (Qi et al., 2023), LLMParser (Ma et al., 2024)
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

#### 3.2.2.2. LogFormer (Transformer — Pre-train & Adapter Tuning)

**Nguồn:** Guo et al. (AAAI 2024) - *LogFormer: A Pre-train and Tuning Pipeline for Log Anomaly Detection* (DOI: `10.1609/aaai.v38i1.27764`, mã nguồn: https://github.com/HC-Guo/LogFormer)

**Kiến trúc (đúng `LogFormer/model.py` & `runners/run_logformer.py`):**
```
Input (chuỗi TemplateIdx độ dài W=20, dịch +1 để 0 làm padding)
  → Dynamic Lookup Table từ Sentence-BERT đóng băng
    (`distilbert-base-nli-mean-tokens`, 768 chiều, ~6 MB VRAM/RAM)
  → Sinusoidal Positional Encoding (d_model=768, dropout=0.1)
  → 4 lớp Transformer Encoder (nhead=8, FFN=3072, GELU, dropout=0.1):
      - Giai đoạn 1 (Pre-train trên domain nguồn): huấn luyện toàn bộ backbone
      - Giai đoạn 2 (Adapter-tuning trên domain đích): đóng băng backbone,
        gắn Bottleneck Serial Adapter (768 → 64 → 768, skip-connection)
        sau Self-Attention và sau FFN; chỉ cập nhật Adapter + LayerNorm + fc1 (~5% tham số)
  → Flatten (B, 768 × 20) → Linear fc1(15360 → 2)
  → BCEWithLogitsLoss (one-hot) | Suy luận: argmax (y_pred), softmax[:, 1] (y_score)
```

**Ưu điểm:**
- Hiệu quả tham số cao ở giai đoạn thích ứng (chỉ huấn luyện `836,098 / 29,175,298` tham số, tương đương **2.87%**)
- Khai thác ngữ nghĩa câu từ Sentence-BERT và chuyển giao tri thức liên miền (cross-domain transfer)
- Học được quan hệ thứ tự chuỗi trong cửa sổ log

**Nhược điểm:**
- Yêu cầu GPU (Kaggle T4) và thời gian huấn luyện lớn hơn nhiều so với LightAD
- Mã nguồn công khai `LogFormer/model.py` chỉ phát hành bản cơ sở dùng `nn.MultiheadAttention` chuẩn (không bao gồm mô-đun Log-Attention mã hóa biến số $\phi_p$ mô tả ở phương trình 4–5 trong bài báo — xem Mục 3.6.1, mục F1)

**Cấu hình thực nghiệm (`runners/run_logformer.py` — Quyết định D3):**
- Giao thức 2 giai đoạn (D3): **HDFS** (pre-train trên `BGL train` → adapter-tune trên `HDFS train`); **BGL** (pre-train trên `HDFS train` → adapter-tune trên `BGL train`); kèm biến thể đối chiếu `scratch` (`LogFormer_S`) không chuyển giao
- Kiến trúc: `num_layers=4`, `nhead=8`, `dim=768`, `dim_feedforward=3072`, `adapter_size=64`, `window_size=20`, `dropout=0.1`
- Tối ưu hóa: `Adam(betas=(0.9, 0.99), eps=1e-8)`, `OneCycleLR(max_lr=5e-5)`, `clip_grad_norm_(0.5)`, `batch_size=256` (tối ưu tốc độ trên 460K blocks HDFS trong ~1.5 GB VRAM T4), AMP FP16 (`GradScaler` có kiểm tra scale trước `scheduler.step()`)
- Early stopping & chọn checkpoint tốt nhất (deep-copy `state_dict`) nghiêm ngặt trên tập `val` (không chạm `test`)

#### 3.2.2.3. LogRAG (Bán giám sát — DeepSVDD + RAG Post-processing)

**Nguồn:** Zhang et al. (ISSRE 2024) - *Leveraging RAG-Enhanced Large Language Model for Semi-Supervised Log Anomaly Detection* (DOI: `10.1109/ISSRE62328.2024.00026`, mã nguồn: https://github.com/WanhaoZhang/LogRAG)

**Kiến trúc 2 giai đoạn (đúng `LogRAG/main.py`, `postprocess/RAG.py`, `prompts.py` & `runners/run_lograg.py`):**
```
Giai đoạn 1 — Phát hiện sơ bộ bán giám sát (DeepSVDD trên Log Tokens):
  Input (raw Content từng dòng log, CHỈ dòng bình thường BinaryLabel=0 khi train)
    → Làm sạch clean(): tách dấu phân cách, camelCase split, bỏ số/dấu câu, chữ thường
    → Cache mã hóa theo chuỗi sạch duy nhất (BGL: 4.71M dòng → 836 chuỗi, ~2.5 MB RAM)
      bằng BigLog (hoặc fallback bert-base-uncased 768d theo D5)
    → Soft-boundary DeepSVDD: MLP(768 → 128 → 128 → 32), nu=0.1, warm_up=10
    → Điểm bất thường: score(x) = ||φ(x) − c||² − R² (gắn cờ nếu score > 0)

Giai đoạn 2 — Hậu kiểm RAG (chỉ trên các EventTemplate duy nhất bị gắn cờ):
  Flagged EventTemplate (gọi LLM 1 lần/template duy nhất — không cần subsample test!)
    → Truy xuất Knowledge Base template bình thường (embedding BAAI/bge-small-en-v1.5, D6)
      theo cosine similarity > 0.8, top_k = 5 (sạch rò rỉ theo D7)
    → Prompt5 gốc (CoT 3 bước, yêu cầu JSON {is_anomaly, reason})
    → LLM Backbone:
        • Mistral-7B-Instruct-v0.2 (4-bit NF4, ~2.4–2.6 GB peak VRAM trên 1× T4, chỉ decode token mới)
        • GPT-4o-mini-2024-07-18 (OpenAI API, JSON mode, temperature=0)
    → Parse JSON bằng regex + disk cache → Gộp mức dòng/sự kiện về cửa sổ 20s/10s (BGL) hoặc block (HDFS) theo D1
```

**Ưu điểm:**
- **Bán giám sát (Semi-supervised):** Giai đoạn 1 không cần nhãn bất thường khi huấn luyện
- **Khả năng giải thích (Explainability):** Sinh lý do ngôn ngữ tự nhiên (`reason`) hỗ trợ vận hành chẩn đoán nguyên nhân gốc
- **Hiệu quả chi phí API:** Nhờ cơ chế gọi LLM theo `EventTemplate` duy nhất bị DeepSVDD gắn cờ (thay vì từng dòng hay từng cửa sổ), đánh giá được trên **toàn bộ tập test** mà chi phí API vẫn kiểm soát được

**Nhược điểm:**
- Độ trễ xử lý template mới cao hơn nhiều so với ML cổ điển và phụ thuộc năng lực LLM (đặc biệt với mô hình 7B lượng tử hóa 4-bit)
- Trần Recall bị giới hạn bởi Giai đoạn 1 (các bất thường bị DeepSVDD bỏ sót sẽ không đi vào Giai đoạn 2 RAG)
- Phụ thuộc chất lượng truy xuất ngữ nghĩa của Knowledge Base (động lực trực tiếp cho đề xuất **LogRAG-TG** ở ND4)

**Cấu hình thực nghiệm (`runners/run_lograg.py` — Quyết định D5–D8 & mở rộng HDFS R7):**
- DeepSVDD: `MLP(768, 128, 32)`, `nu=0.1`, `lr=1e-4`, `weight_decay=5e-4`, `MultiStepLR([50])`, `batch_size=40960` (vector hóa batching trực tiếp trên GPU), `150` epochs (`5` epochs cho smoke test)
- Hỗ trợ đồng thời **BGL** (mức dòng `4,713,479` dòng → `836` chuỗi sạch duy nhất) và **HDFS** (`29` templates chuẩn hóa `[*]`→`<*>`, DeepSVDD huấn luyện trên `8,711,116` sự kiện của `446,578` normal blocks, gộp block bằng `np.maximum.reduceat` theo D1)
- Knowledge Base (D6 & D7): `BAAI/bge-small-en-v1.5` (384d, \$0), cosine `> 0.8`, `top_k=5`; đánh giá `val` chỉ dùng normal templates từ `train` (`811` BGL / `17` HDFS), đánh giá `test` dùng `train + val` (`1,291` BGL / `17` HDFS) kèm kiểm toán tự động `lograg_kb_audit_{hdfs,bgl}.json` (`overlap == 0`)
- Biến thể đánh giá: `deepsvdd_only` (`LogRAG_D` ablation), `mistral` (4-bit NF4, notebook `03b_baseline_lograg_mistral.ipynb`), `gpt` (nhánh chính flagship **`gpt-4.1-2025-04-14`** sau khi `gpt-3.5-turbo-0125` bị OpenAI ngừng phục vụ ngày 23/10/2026; kèm 2 bộ đối chiếu quy mô **`gpt-4.1-mini-2025-04-14`** & **`gpt-4o-mini-2024-07-18`**, notebook `03a_baseline_lograg_gpt.ipynb`, theo dõi token & USD qua `common/pricing.py`)

---

## 3.3. DỮ LIỆU VÀ TIỀN XỬ LÝ

### 3.3.1. Datasets

**HDFS_v1 (Hadoop Distributed File System)**
- **Nguồn:** LogHub (He et al., 2020; Xu et al., 2009)
- **Quy mô:** `11,175,629` dòng log → **`575,061` blocks** (gom theo `BlockId`)
- **Nhãn:** Mức block từ `anomaly_label.csv` (`575,061` nhãn nhị phân)
- **Tỷ lệ bất thường:** `2.93%` (`16,838` blocks bất thường), bảo toàn đều ở cả 3 tập `train/val/test` (`80/10/10` phân tầng)
- **Templates:** **`29` event templates** duy nhất (`HDFS.log_templates.csv`, chỉ số `0..28`)
- **Đặc trưng bài toán:** Hệ thống phân tán, cấu trúc chuỗi theo `BlockId`, độ lặp mẫu rất cao (99.96% theo Table 6 của LightAD)

**BGL (BlueGene/L Supercomputer)**
- **Nguồn:** LogHub (He et al., 2020; Oliner & Stearley, 2007)
- **Quy mô:** `4,747,963` dòng thô → `4,713,479` dòng đã parse thành công (`BGL.log_structured.parquet`, `348,460` dòng bất thường) → **`86,410` cửa sổ thời gian 20 giây, bước trượt 10 giây** (`36,274` train / `27,345` val / `22,791` test)
- **Nhãn:** Mức dòng (`BinaryLabel`) và mức cửa sổ (bằng `1` nếu có ≥ 1 dòng bất thường trong cửa sổ)
- **Tỷ lệ bất thường theo split thời gian (`70/15/15`):** `10.51%` (train), `5.72%` (val), `6.34%` (test) — phản ánh rõ sự dịch chuyển phân phối theo thời gian thực tế
- **Templates:** **`1,820` `EventId` duy nhất** (2,383 dòng biến thể template trong `BGL.log_templates.csv`, đã chuẩn hóa chỉ số liên tục `0..1819` trong `scripts/create_bgl_split.py`)
- **Hiện tượng template drift đo được trực tiếp:** Dưới phân chia theo thời gian 70/15/15, **47.1% cửa sổ test** và **83.5% cửa sổ bất thường ở test** chứa ít nhất một Drain template chưa từng xuất hiện trong `train` — tạo phép thử khắc nghiệt cho RQ1 và RQ4

**Lý do chọn 2 bộ dữ liệu:**
- Đại diện hai lớp hệ thống bổ trợ: hệ thống phân tán theo phiên (`BlockId`, template ổn định — HDFS) và siêu máy tính theo dòng thời gian (template đa dạng, drift mạnh — BGL).
- Là hai benchmark phổ biến nhất trong văn liệu, có mặt đồng thời trong các bài báo nền tảng để đối chiếu trực tiếp kết quả tái lập.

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

**Quyết định thiết kế chính (D1–D10, chi tiết đối chiếu tại `experiments/deviations_log.md`):**
- **D1:** Đơn vị đánh giá thống nhất — HDFS theo `BlockId`, BGL theo cửa sổ thời gian 20s/10s tạo riêng trong từng split `70/15/15`; gộp dòng → đơn vị bằng `any(y_pred_line)` và `max(y_score_line)`.
- **D2:** Chọn đại diện chính của LightAD trên mỗi dataset theo F1 trung bình cao nhất trên `val` (báo cáo đủ tất cả biến thể `knn`, `dt`, `slfn`, và `semantics_match` trên BGL).
- **D3:** Giao thức Pre-train + Adapter Tuning 2 chiều cho LogFormer (`BGL → HDFS` và `HDFS → BGL`), kèm ablation `scratch` (`LogFormer_S`).
- **D4:** Giữ Drain (`depth=4, st=0.5`) làm tiền xử lý baseline chung, đồng thời đánh giá biến thể tiền xử lý gốc của LightAD (`semantics_match` bỏ số không qua Drain trên BGL) để phân tích tác động của log parsing.
- **D5:** Ưu tiên encoder BigLog cho DeepSVDD của LogRAG; fallback sang `bert-base-uncased` (cùng kiến trúc `BertModel` 768d) khi không có file trọng số BigLog.
- **D6:** Dùng embedding cục bộ `BAAI/bge-small-en-v1.5` (384d, $0) làm Vector KB chung cho cả Mistral-7B và GPT-4o-mini, loại bỏ phụ thuộc OpenAI khỏi cấu hình local.
- **D7:** Kiểm soát rò rỉ KB nghiêm ngặt (`val` dùng normal templates của `train`; `test` dùng `train + val`; xuất tự động `lograg_kb_audit.json` xác minh `overlap == 0`).
- **D8:** Báo cáo PR-AUC của Giai đoạn 1 DeepSVDD song song với đầu ra nhị phân sau LLM của LogRAG.
- **D9–D10:** Thiết kế LogRAG-TG (ma trận đồng xuất hiện PPMI + fallback theo ngữ cảnh cho unseen templates) và tách riêng Contextual Relevance@K với diagnostic labeled index để đo Precision@K mà không làm hỏng tính bán giám sát.

---

## 3.4. THIẾT KẾ THỰC NGHIỆM

### 3.4.1. Cấu hình thực nghiệm

**Tổng số runs chính thức:** **105 runs chính thức 5 seeds** (**85 runs baseline** + **20 runs đề xuất `LogRAG-TG`** = 210 thư mục `val`/`test` + 6 thư mục ablation BGL ND4 = **216 thư mục** chuẩn `io_contract.py`), kèm 2 bộ đối chiếu quy mô LLM lưu trữ (`runs/archive_gpt41_mini/`, `runs/archive_gpt4o_mini/`):
- **LightAD (35 runs):** `knn`, `dt`, `slfn` trên HDFS & BGL + `semantics_match` trên BGL (× 5 seeds; chọn đại diện chính theo D2 trên `val`)
- **LogFormer (20 runs):** `adapter` (D3) + ablation `scratch` trên HDFS & BGL (× 5 seeds)
- **LogRAG (30 runs) & LogRAG-TG (20 runs + 3 ablations):** `deepsvdd_only` (ablation Stage 1) + `mistral` (4-bit NF4) + `gpt` (`gpt-4.1-2025-04-14`, đối chiếu thêm `gpt-4.1-mini` & `gpt-4o-mini`) trên **toàn bộ tập test của cả HDFS và BGL** (× 5 seeds) — **không subsample tập test** nhờ cơ chế gọi LLM 1 lần/unique flagged `EventTemplate`
- **ND4 (LogRAG-TG):** 2 LLM × 5 seeds (so sánh trực tiếp với LogRAG gốc trên cùng tập dữ liệu và cùng Stage 1 DeepSVDD)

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
- ✅ **Train/val/test split:** HDFS 80/10/10 phân tầng theo `BlockId`; BGL 70/15/15 theo thời gian (cửa sổ 20s/10s), xác minh tự động qua `scripts/validate_splits.py` & `lograg_kb_audit.json`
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

## 3.6. SAI LỆCH CÓ CHỦ ĐÍCH & THREATS TO VALIDITY

Để đảm bảo minh bạch tuyệt đối theo ACM SIGSOFT Replication Standard, mọi khác biệt giữa bài báo gốc, mã nguồn công khai của tác giả và bản tái lập thống nhất đều được lập bảng kiểm toán chi tiết trong `experiments/deviations_log.md` (mã **L1–L5**, **F1–F4**, **R1–R6**). Bốn nhóm đe dọa tính hợp lệ chính và biện pháp giảm thiểu:

### 3.6.1. Internal Validity (Tính hợp lệ nội tại)
- **Đe dọa:** Lỗi cài đặt, rò rỉ dữ liệu từ tập `test`, hoặc chênh lệch giữa bài báo và mã nguồn gốc (đặc biệt: mã nguồn công khai `LogFormer/model.py` không phát hành mô-đun **Log-Attention** $\phi_p$ như mô tả ở phương trình 4–5 của bài báo — mục **F1**; `LightAD/models/match.py:86` có lỗi tie-break `vote_normal > vote_normal` — mục **L2**; mã nguồn gốc LogFormer chọn best checkpoint ngay trên `test` — mục **F3**).
- **Giảm thiểu:** Kiểm chứng chéo từng dòng mã gốc, sửa các bug rõ ràng và ghi nhật ký tại `experiments/deviations_log.md`; mọi lựa chọn mô hình/siêu tham số thực hiện nghiêm ngặt trên `val`; tự động ghi `test_access.log` và `lograg_kb_audit.json` (`overlap == 0`); kiểm chứng smoke test + full run cho từng runner trước khi chạy chính thức.

### 3.6.2. External Validity (Tính khái quát)
- **Đe dọa:** Phạm vi gồm 2 tập dữ liệu (HDFS_v1, BGL — thu thập giai đoạn 2005–2009), 2 LLM backbone (Mistral-7B 4-bit và GPT-4o-mini), chạy trên một nền tảng phần cứng (Kaggle 2× T4).
- **Giảm thiểu:** Chọn 2 tập dữ liệu đại diện cho 2 chế độ đối lập (session-based ổn định vs. time-series có template drift mạnh 83.5%); báo cáo đầy đủ phiên bản phần cứng/phần mềm trong `env/versions_*.json` và giới hạn khái quát rõ ràng ở Chương 5.

### 3.6.3. Construct Validity (Tính hợp lệ đo lường)
- **Đe dọa:** Chỉ số F1 đơn lẻ không phản ánh đánh đổi FP/FN, chi phí suy luận hay tính hữu ích của giải thích; LogRAG chỉ xuất nhãn nhị phân ở Giai đoạn 2; lượng tử hóa 4-bit NF4 và fallback `bert-base-uncased` (D5) / `bge-small-en-v1.5` (D6) có thể tạo chênh lệch nhỏ so với bài báo gốc.
- **Giảm thiểu:** Báo cáo đồng thời P/R/F1/PR-AUC/FPR (với PR-AUC Giai đoạn 1 DeepSVDD riêng cho LogRAG theo D8), thời gian huấn luyện/suy luận, latency (warmup+100), VRAM/RAM peak và chi phí USD (cố định snapshot **`gpt-4.1-2025-04-14`** kèm đối chiếu `gpt-4.1-mini-2025-04-14` & `gpt-4o-mini-2024-07-18` trong `env/pricing.json`, ghi nhận việc OpenAI ngừng phục vụ `gpt-3.5-turbo-0125` ngày 23/10/2026); tách rõ sai lệch có chủ đích trong `experiments/deviations_log.md`.

### 3.6.4. Conclusion Validity (Tính hợp lệ kết luận)
- **Đe dọa:** Số lượng seed (`n=5`) nhỏ, một số thành phần mang tính tất định (KNN, `semantics_match`, LLM ở `temperature=0`), và nhiều phép so sánh cặp có thể làm tăng sai số loại I.
- **Giảm thiểu:** Dùng kiểm định phi tham số Mann-Whitney U kết hợp hiệu chỉnh Holm-Bonferroni và độ lớn hiệu ứng Vargha-Delaney $A_{12}$; báo cáo `mean ± std` cùng bản chất tất định của từng mô hình (D11).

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
