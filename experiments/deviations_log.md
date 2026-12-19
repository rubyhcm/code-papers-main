# Nhật Ký Đối Chiếu & Sai Lệch Có Chủ Đích (Deviations Log)

> **Mục đích:** Ghi nhận đầy đủ mọi khác biệt giữa **(1) Bài báo gốc**, **(2) Mã nguồn công khai của tác giả**, và **(3) Bản tái lập thống nhất trong luận văn** (`runners/` + `notebooks/kaggle/`) nhằm đảm bảo tính minh bạch, khả năng tái tạo theo chuẩn ACM SIGSOFT Empirical Standards và phục vụ trực tiếp **Chương 3 (Phương pháp nghiên cứu)** và **Chương 5 (Threats to Validity)**.  
> **Cập nhật:** 2026-12-18

---

## 1. Thông tin gốc của 3 phương pháp Baseline

| Phương pháp | Bài báo gốc | Hội nghị | DOI | Kho mã nguồn gốc | Runner & Notebook trong luận văn |
|---|---|---|---|---|---|
| **LightAD** | Yu et al., *Deep Learning or Classical Machine Learning? An Empirical Study on Log-Based Anomaly Detection* | ICSE 2024 | `10.1145/3597503.3623308` | `https://github.com/BoxiYu/LightAD` | `runners/run_lightad.py`, `notebooks/kaggle/01_baseline_lightad_v7.ipynb` |
| **LogFormer** | Guo et al., *LogFormer: A Pre-train and Tuning Pipeline for Log Anomaly Detection* | AAAI 2024 | `10.1609/aaai.v38i1.27764` | `https://github.com/HC-Guo/LogFormer` | `runners/run_logformer.py`, `notebooks/kaggle/02_baseline_logformer.ipynb` |
| **LogRAG** | Zhang et al., *Leveraging RAG-Enhanced Large Language Model for Semi-Supervised Log Anomaly Detection* | IEEE ISSRE 2024 | `10.1109/ISSRE62328.2024.00026` | `https://github.com/WanhaoZhang/LogRAG` | `runners/run_lograg.py`, `notebooks/kaggle/03_baseline_lograg.ipynb` |

---

## 2. Quy ước thống nhất toàn benchmark (Áp dụng chung cho cả 3 phương pháp)

| Mã | Hạng mục | Thực tế trong các bài báo gốc (không đồng nhất) | Quy ước thống nhất của luận văn | Lý do |
|---|---|---|---|---|
| **D1** | Đơn vị đánh giá & phân chia dữ liệu | LightAD: HDFS 80/20 random, BGL 80/20 theo thời gian (cửa sổ 10 dòng). LogFormer: 80/20 theo thời gian, BGL cửa sổ 20 dòng. LogRAG: BGL 80/20 theo thời gian, cửa sổ 200 dòng & 0.5h. | **HDFS_v1:** `80/10/10` phân tầng theo `BlockId` (`460,048 / 57,506 / 57,507` blocks; `29` templates). **BGL:** `70/15/15` theo thời gian + cửa sổ trượt **20 giây / bước 10 giây** tạo riêng trong từng phần (`36,274 / 27,345 / 22,791` cửa sổ; `1,820` `EventId` duy nhất). Quy tắc gộp dòng → đơn vị: `any(y_pred_line)`, `max(y_score_line)`. | Loại bỏ rò rỉ dữ liệu từ tập `test` (nhiều mã nguồn gốc chọn checkpoint trên `test`), đảm bảo mọi phương pháp đánh giá trên đúng cùng một tập đơn vị (`sha256_npz` cố định). |
| **D11** | Số hạt giống (seeds) | LightAD: 5 lần chạy; LogFormer: hardcode `seed=123`; LogRAG: không cố định đa seed. | Chạy thống nhất **5 seeds** `[42, 123, 456, 789, 2024]` cho mọi cấu hình, báo cáo `mean ± std` và kiểm định Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$. | Đảm bảo độ tin cậy thống kê theo chuẩn ACM SIGSOFT. |
| **I/O** | Lưu kết quả & nhật ký truy cập `test` | Mỗi repo in ra stdout/CSV định dạng riêng. | Chuẩn hóa 4 file bắt buộc qua `common/io_contract.py` (`predictions.parquet`, `metrics.json`, `cost.json`, `meta.json` + `retrieval_log.jsonl` cho LogRAG) và tự động ghi `test_access.log`. | Đảm bảo tái lập, kiểm toán không rò rỉ và tự động hóa phân tích Chương 4. |

---

## 3. Đối chiếu chi tiết từng phương pháp

### 3.1. LightAD (Yu et al., ICSE 2024)

#### A. Các thành phần giữ nguyên đúng bài báo & mã nguồn gốc (`LightAD/`)
- **Kiểu học:** Có giám sát (`supervised`, dùng đầy đủ nhãn `y_train`).
- **3 bộ phân loại trên event-count vector thô** (`LightAD/models/classifiers.py`, `main_hdfs.py`):
  - `knn`: `KNeighborsClassifier(n_neighbors=1)` có khử trùng lặp vector huấn luyện (giữ lần xuất hiện đầu như `drop_duplicate`) và cache dự đoán theo vector duy nhất (`pre_dict`).
  - `dt`: `DecisionTreeClassifier(criterion='gini', max_depth=None)`.
  - `slfn`: `MLPClassifier(hidden_layer_sizes=(25,))`.
- **Biến thể gốc cho BGL (`semantics_match`):** Tiền xử lý tách token theo khoảng trắng, loại bỏ token chứa chữ số, giữ token có ký tự chữ (`LightAD/utils.py:189-199`, **không dùng Drain**); exact-match ưu tiên số phiếu, unseen dùng 1-NN khoảng cách Jaccard $1 - |A \cap B|/|A \cup B|$ (`LightAD/models/match.py`).

#### B. Các sửa lỗi kỹ thuật & sai lệch có chủ đích

| ID | Thành phần | Bản gốc (`LightAD/`) | Bản trong luận văn (`runners/run_lightad.py`) | Phân loại | Ảnh hưởng dự kiến |
|---|---|---|---|---|---|
| **L1** | Đường dẫn dữ liệu & CLI | `main_hdfs.py:37` hardcode `/mnt/ssd1/yjy/.../shuffle_{i}.npz`; không có `main_bgl.py`. | Đọc trực tiếp unified splits (`hdfs_split.npz`, `bgl_split.npz`) + `BGL.log_structured.parquet`. | Sửa lỗi kỹ thuật | Không ảnh hưởng thuật toán. |
| **L2** | Vector hóa `semantics_match` & sửa bug tie-break | `models/match.py:35,57` dùng `eval(train_data)` trong vòng lặp Python rất chậm; dòng 86 gõ nhầm `elif vote_normal > vote_normal:` (luôn `False`). | Thay bằng nhân ma trận thưa CSR tính chính xác ma trận Jaccard; sửa dòng 86 thành `vote_normal > vote_abnormal` kèm tie-break Levenshtein. | Sửa lỗi / tối ưu | Tương đương toán học (chính xác hơn khi hoà), giảm thời gian chạy từ nhiều giờ xuống **0.056s** trên toàn bộ BGL. |
| **L3** | Tỷ lệ lấy mẫu train của `semantics_match` | `main_super.py:29` lấy mẫu ngẫu nhiên 10% `x_train` do vòng lặp `eval()` chậm. | Mặc định dùng **100% `train`** (hỗ trợ `--sm-sample-ratio 0.1` cho ablation). | Chuẩn hóa công bằng | Công bằng với DT/SLFN/LogFormer/LogRAG; kết quả tất định và ổn định hơn. |
| **L4** | Tiền xử lý đầu vào (D4) | HDFS dùng tách từ bỏ số (`utils.py`); BGL dùng `line[8:]` (bao gồm cả cột mức độ `INFO`/`FATAL`). | HDFS dùng Drain `29` templates; BGL chạy **cả hai**: Drain count-vector (`knn`/`dt`/`slfn`) để so sánh công bằng trên cùng đặc trưng và `semantics_match` trên thuần `Content` (không chứa nhãn `FATAL`/`INFO` ở cột 8). | Sai lệch có chủ đích (D4) | Trên BGL, không dùng cột `FATAL`/`INFO` + chia 70/15/15 làm F1 `semantics_match` đạt **0.9665** (so với **0.9802** trong Table 2 bài báo); Drain count-vector tụt còn **0.5117** do 83.5% cửa sổ bất thường ở test chứa Drain template mới (minh chứng định lượng cho RQ4). |
| **L5** | Chọn mô hình & PR-AUC (D2) | `main_opt.py` dùng Bayesian Tuner tối ưu `ModelGain`; chỉ báo cáo P/R/F1. | Chọn đại diện chính trên `val` theo **D2** (báo cáo đủ mọi biến thể); bổ sung điểm liên tục `y_score` (`d_normal/(d_normal+d_anom)` cho KNN/`semantics_match`, `predict_proba[:, 1]` cho DT/SLFN) để tính PR-AUC (không thay đổi dự đoán nhị phân). | Mở rộng đánh giá | Không làm thay đổi P/R/F1; cho phép so sánh PR-AUC công bằng giữa các phương pháp. |

---

### 3.2. LogFormer (Guo et al., AAAI 2024)

#### A. Các thành phần giữ nguyên đúng bài báo & mã nguồn gốc (`LogFormer/`)
- **Bộ trích đặc trưng:** `SentenceTransformer('distilbert-base-nli-mean-tokens')` (768 chiều, `preprocess_hdfs.py`, `preprocess_bgl.py`).
- **Kiến trúc (`LogFormer/model.py`):** Sinusoidal `PositionalEncoding(d_model=768, dropout=0.1)`, `4` lớp Transformer Encoder (`nhead=8`, `dim_feedforward=3072`, `GELU`, `dropout=0.1`), Bottleneck Serial `Adapter` (`Linear(768→64) → GELU → Linear(64→768) + x`) sau Self-Attention và FFN, đầu phân loại `fc1(768 * window_size → 2)` với `window_size=20`.
- **Chiến lược huấn luyện (`train_transformer.py`, `tune_transformer.py`, Paper §Implementation Details):** `BCEWithLogitsLoss` trên nhãn one-hot `[1, 0]`/`[0, 1]`, `Adam(betas=(0.9, 0.99), eps=1e-8)`, `OneCycleLR`, `clip_grad_norm_(0.5)`, `batch_size=64`, `lr=5e-5`. Khi adapter-tuning, bỏ `fc1` của domain nguồn, đóng băng backbone và chỉ huấn luyện `adapter1`, `adapter2`, `norm1`, `norm2`, `fc1` (~5% tổng tham số).

#### B. Các khác biệt giữa Bài báo, Code công khai và Bản luận văn

| ID | Thành phần | Bài báo / Code gốc (`LogFormer/`) | Bản trong luận văn (`runners/run_logformer.py`) | Phân loại | Ảnh hưởng dự kiến |
|---|---|---|---|---|---|
| **F1** | **Log-Attention vs Self-Attention chuẩn** | Bài báo (Eq. 4–5) đề xuất thêm Parameter Encoding $\phi_p$ vào attention, nhưng **mã nguồn công khai `LogFormer/model.py` không phát hành mô-đun này** (README ghi *"base code version"*, dùng `nn.MultiheadAttention` chuẩn). | Cài đặt trung thực đúng **`LogFormer/model.py`** (kèm cờ `return_attn=True` để trích attention weights cho phân tích RQ4). | Giới hạn của mã nguồn gốc | Theo Table 5 của bài báo gốc, Self-Attention 4 lớp thấp hơn Log-Attention trung bình ~3.6% F1 (HDFS 0.911 vs 0.952; BGL 0.943 vs 0.974 cho bản scratch). **Cần nêu rõ trong Chương 3 & Threats to Validity.** |
| **F2** | Lưu trữ embedding 768d | `preprocess_*.py` lưu vector 768 chiều cho từng dòng log vào `.npz` → tràn RAM 29 GB trên Kaggle. | Mã hóa 1 lần cho mỗi template duy nhất → bảng tra cứu động `(N_templates+1, 768)` trên GPU (~6 MB), chỉ số dịch `+1` để `0` dành riêng cho padding. | Sửa lỗi OOM | Tương đương 100% về mặt toán học; giảm RAM hàng trăm lần. |
| **F3** | Tập `val`, early stopping & đa GPU | `train_transformer.py` hardcode `seed=123`, `device_ids=[0, 1]`, không có `val` và chọn checkpoint tốt nhất trực tiếp trên **`test`** (rò rỉ!). | Chạy linh hoạt 1 GPU + AMP FP16, truyền `--seed`, chọn best checkpoint (deep-copy `state_dict`) & early stopping nghiêm ngặt trên **`val`**, đánh giá **`test` một lần duy nhất**; xuất `softmax[:, 1]` cho PR-AUC. | Sửa lỗi phương pháp học | Loại bỏ rò rỉ dữ liệu `test`; số liệu trung thực hơn code gốc. |
| **F4** | Cặp domain chuyển giao (D3) | Bài báo pre-train trên BGL rồi tune trên HDFS & Thunderbird; không pre-train trên HDFS cho BGL (do HDFS ít template). | Theo **D3**, đánh giá 2 chiều trong phạm vi 2 dataset: `BGL → HDFS` và `HDFS → BGL`, kèm biến thể ablation `scratch` (`LogFormer_S` trong Table 2) trên cả 2 dataset. | Chuẩn hóa phạm vi 2 dataset | Cho phép tách riêng lợi ích của pre-train trên cả HDFS và BGL. |

---

### 3.3. LogRAG (Zhang et al., ISSRE 2024)

#### A. Các thành phần giữ nguyên đúng bài báo & mã nguồn gốc (`LogRAG/`)
- **Kiến trúc 2 giai đoạn bán giám sát:**
  - **Giai đoạn 1 (DeepSVDD):** Làm sạch raw `Content` bằng đúng hàm `clean()` (`datasets/bgl.py`: tách dấu phân cách, camelCase split, bỏ token chứa số & dấu câu, chuyển chữ thường); mạng `MLP(768 → 128 → 128 → 32)` (`networks/mlp.py`, `networks/main.py`); hàm mục tiêu `soft-boundary` DeepSVDD (`nu=0.1`, `warm_up_epochs=10`, `Adam(lr=1e-4, weight_decay=5e-4)`, `MultiStepLR([50])`, `batch_size=40960`, `n_epochs=150`), huấn luyện **chỉ trên dòng bình thường (`BinaryLabel == 0`)**; gắn cờ khi $\|\phi(x)-c\|^2 - R^2 > 0$.
  - **Giai đoạn 2 (RAG Post-processing):** Chỉ hậu kiểm các dòng bị DeepSVDD gắn cờ, gọi LLM **1 lần cho mỗi `EventTemplate` duy nhất** (`postprocess/RAG.py:168-178`); truy xuất Knowledge Base bình thường theo cosine similarity **$> 0.8$**, **`top_k = 5`**; dùng **nguyên văn `prompt5`** (`postprocess/prompts.py:59-76`, CoT 3 bước, trả về JSON `{is_anomaly, reason}`).

#### B. Các sửa lỗi kỹ thuật & sai lệch có chủ đích

| ID | Thành phần | Bản gốc (`LogRAG/`) | Bản trong luận văn (`runners/run_lograg.py`) | Phân loại | Ảnh hưởng dự kiến |
|---|---|---|---|---|---|
| **R1** | Cache embedding Stage 1 | `datasets/bgl.py:85` nhân bản tensor 768d cho từng dòng (3.3M × 768 × 4B ≈ 10 GB RAM → OOM). | Chỉ lưu bảng embedding cho **836 chuỗi `clean(Content)` duy nhất** (~2.5 MB RAM) và chỉ số `int64` trong `DataLoader`. | Sửa lỗi OOM | Tương đương 100% về mặt toán học; giảm RAM từ ~10 GB xuống ~2.5 MB. |
| **R2** | Cắt token đầu dòng `Content` | `datasets/bgl.py:80` cắt `content[content.find(' ')+1:]` do CSV cũ dính token header. | Giữ nguyên toàn bộ `Content` từ `BGL.log_structured.parquet` (đã tách sạch header). | Sửa lỗi tương thích dữ liệu | Tránh mất các từ khóa đầu quan trọng (`ciod:`, `data`, `instruction`). |
| **R3** | Encoder Stage 1 (D5) | Dùng trọng số **BigLog** (`./pretrained`). | Ưu tiên BigLog nếu truyền `--encoder-path`; mặc định fallback sang **`bert-base-uncased`** (cùng kiến trúc `BertModel` 768d) khi chưa có file trọng số BigLog. | Sai lệch có kiểm soát (D5) | Có thể giảm nhẹ độ tách biệt Stage 1 so với BigLog chuyên biệt cho log; ghi nhận rõ trong `meta.json` và Chương 3. |
| **R4** | Embedding Knowledge Base (D6) | `RAG.py:67` dùng `OpenAIEmbeddings("text-embedding-ada-002")` cho cả nhánh Mistral (trộn phụ thuộc OpenAI vào cấu hình local!). | Thay bằng embedding cục bộ **`BAAI/bge-small-en-v1.5`** (384d, chuẩn hóa L2 cosine, $0) dùng chung cho cả Mistral và GPT; tính cosine trực tiếp bằng nhân ma trận (bỏ phụ thuộc `langchain`/`chromadb`/`tensorflow`). | Sai lệch có chủ đích (D6) | Loại bỏ yếu tố nhiễu khi so sánh 2 LLM backbone; cấu hình Mistral-7B chạy 100% local với $0 API. |
| **R5** | Phiên bản & lượng tử hóa LLM | `Mistral-7B-Instruct-v0.1` nạp FP32 (~28 GB VRAM → OOM trên T4) và `gpt-3.5-turbo` (**đã bị OpenAI chính thức ngừng phục vụ ngày 23/10/2026**, API trả lỗi `404 NotFoundError`); `ask_ChatGPT` hardcode `gpt-3.5-turbo` để sửa JSON. | **`Mistral-7B-Instruct-v0.2` 4-bit NF4** (`BitsAndBytesConfig`, ~2.3–2.7 GB VRAM trên 1× T4, chỉ decode token mới sinh) và nhánh OpenAI chính **`gpt-4.1-2025-04-14`** (JSON mode, `temperature=0`), kèm 2 bộ đối chiếu quy mô lưu trữ **`gpt-4.1-mini-2025-04-14`** & **`gpt-4o-mini-2024-07-18`** (`table_llm_scale_sensitivity.md`), bộ parse JSON bằng regex & disk cache `llm_cache_*.jsonl`. | Cập nhật phần cứng / API (bắt buộc do deprecation) | Chạy ổn định trên Kaggle T4 16 GB, chi phí API minh bạch qua `common/pricing.py`, không gọi ẩn `gpt-3.5-turbo`; phơi bày rõ hiệu ứng *over-conservatism* xuyên quy mô của họ GPT-4o/4.1 dưới `PROMPT5`. |
| **R6** | Tách sạch KB & PR-AUC (D7, D8) | Bài báo không có tập `val`; chỉ báo cáo P/R/F1. | KB `val` chỉ dùng normal templates từ `train` (`811` BGL / `17` HDFS); KB `test` dùng `train + val` (`1,291` BGL / `17` HDFS) kèm kiểm toán tự động `lograg_kb_audit_{dataset}.json` (`overlap == 0`). Báo cáo PR-AUC của **Stage 1 DeepSVDD** song song với nhãn nhị phân cuối cùng (D8). | Chuẩn hóa phương pháp (D7, D8) | Đảm bảo 0 rò rỉ dữ liệu từ `test` và báo cáo PR-AUC trung thực. |
| **R7** | Mở rộng HDFS & batching GPU | Repo gốc chỉ hỗ trợ BGL/Spirit (`Label == '-'`), chưa hỗ trợ HDFS (`BlockId`). | Bổ sung adapter HDFS theo đúng kiến trúc template-level 2 giai đoạn (29 templates chuẩn hóa `[*]`→`<*>`, DeepSVDD trên 8.71M sự kiện của normal blocks, D7 KB theo `BlockId`, gộp mức block bằng `np.maximum.reduceat` theo D1) + batching chỉ số trực tiếp trên GPU trong `DeepSVDDModel.fit()` (~50× nhanh hơn `DataLoader(TensorDataset)`). | Mở rộng phạm vi 2 dataset / tối ưu | Tương đương toán học; giúp đánh giá công bằng cả 3 baseline trên HDFS & BGL và phơi bày giới hạn cấu trúc của LogRAG trên bất thường chuỗi (77.8% block bất thường HDFS chỉ gồm template bình thường). |

---

## 4. Tóm tắt kiểm chứng tính tương thích trước khi chạy chính thức

- **LightAD:** Đã chạy kiểm chứng thành công cả **Kaggle Smoke Test** (`result-lightad/`, 12/12 artifacts hợp lệ, TASK 2.8 ✅) và **Local Full (seed=42)**:
  - HDFS: DT **0.9997** / KNN **0.9991** / SLFN **0.9976** (bài báo Table 2: **0.9990 / 0.9988 / 0.9962**).
  - BGL: `semantics_match` **0.9665** (PR-AUC **0.9862**) vs Drain count-vector DT **0.5117** (bài báo Table 2: **0.9802**).
- **LogFormer:** Đã kiểm chứng cú pháp, AST notebook và căn chỉnh template (`29/29` HDFS, `1,820/1,820` BGL); sẵn sàng chạy smoke test GPU T4 (**TASK 2.9**).
- **LogRAG:** Đã kiểm chứng cú pháp, AST notebook, `clean_log_tokens`, `parse_llm_json`, thứ tự cài `bitsandbytes` và kiểm toán **D7** trên toàn bộ 4,713,479 dòng BGL (`0` rò rỉ, `836` chuỗi sạch duy nhất); sẵn sàng chạy smoke test GPU T4 (**TASK 2.10 & 2.11**).
