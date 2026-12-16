# KẾ HOẠCH THỰC THI CHO AI AGENT (AGENT-EXECUTABLE PLAN — v2)

> **Vai trò file:** đặc tả kỹ thuật chi tiết để học viên hoặc AI agent thực thi từng task mà không phải đoán cấu trúc dữ liệu, giao diện mã nguồn hay tiêu chí nghiệm thu.
> - Nguồn chân lý: [`S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`](./S01.QuiTrinh.Mẫu%202_De%20cuong%20LVThS.md)
> - Kế hoạch tổng quan theo tuần: [`ke_hoach_thuc_hien.md`](./ke_hoach_thuc_hien.md) (mã task 1.0–6.16 khớp 1–1)
> - Lịch sử cập nhật: [`CHANGELOG_ke_hoach.md`](./CHANGELOG_ke_hoach.md)
>
> **Cập nhật:** 2026-12-16 — rà soát trực tiếp trên mã nguồn `LightAD/`, `LogFormer/`, `LogRAG/` hiện có trong workspace.

---

## 0. METADATA, TÀI NGUYÊN & KẾT QUẢ KIỂM TOÁN MÃ NGUỒN GỐC

### 0.1. Phạm vi cố định (theo đề cương S01)

| Hạng mục | Giá trị chốt |
|---|---|
| 3 phương pháp | **LightAD** (ML cổ điển — ICSE 2024), **LogFormer** (Transformer — AAAI 2024), **LogRAG** (LLM + RAG — ISSRE 2024) |
| 2 LLM backbone (LogRAG) | **Mistral-7B-Instruct-v0.2** (4-bit NF4 via `bitsandbytes`, local trên 1 T4) & **GPT-4o-mini** (OpenAI API, pin snapshot `gpt-4o-mini-2024-07-18`) |
| 2 bộ dữ liệu (LogHub) | **HDFS_v1** (11.175.629 dòng; 575.061 block; 16.838 bất thường = 2,93%) & **BGL** (4.747.963 dòng; 348.460 dòng bất thường = 7,34%) |
| Chia dữ liệu | HDFS_v1: **80/10/10** stratified theo `BlockId` (seed 42); BGL: **70/15/15** theo thời gian, cửa sổ trượt **20s / bước 10s** |
| Số cấu hình chính | 4 cấu hình/dataset (LightAD, LogFormer, LogRAG-Mistral, LogRAG-GPT-4o-mini) × 2 dataset = **8 cấu hình** |
| Xử lý bất định | 5 seeds cố định: **`[42, 43, 44, 45, 46]`** → **40 lần chạy** chính thức; mean ± std, CI 95% (t-dist, df=4), **Mann-Whitney U** (hai phía, α=0,05) + Holm + Vargha–Delaney A12 |
| Phần cứng chuẩn | **Kaggle Notebooks**: 2× NVIDIA Tesla T4 (16 GB VRAM/GPU), 4 vCPU, 29 GB RAM, 20 GB `/kaggle/working`, phiên tối đa 12 giờ |
| Môi trường nền | Docker mặc định của Kaggle (tham chiếu đề cương: Python 3.10, PyTorch 2.1, CUDA 11.8, scikit-learn 1.4, transformers 4.36; ghi phiên bản thực tế vào `env/versions.json`) |
| Cải tiến (ND4) | **LogRAG-TG** (Template-Guided Retrieval với ma trận đồng xuất hiện template từ tập train) |

### 0.2. Tài nguyên đã có sẵn trong workspace

- Bài báo PDF: `LightAD.pdf`, `LogFormer.pdf`, `LogRAG.pdf` (đã có ở thư mục gốc).
- Mã nguồn gốc: `LightAD/`, `LogFormer/`, `LogRAG/` (đã có ở thư mục gốc — **không** `git clone` lại; lưu ý hiện tại `.gitignore` đang bỏ qua các thư mục này, cần xử lý ở Task 1.0).
- Tài liệu chính thức:
  1. **LightAD:** Yu et al. (ICSE 2024). DOI: `10.1145/3597503.3623308` · Repo: `https://github.com/BoxiYu/LightAD`
  2. **LogFormer:** Guo et al. (AAAI 2024). arXiv: `2401.01758` · Repo: `https://github.com/LogIntelligence/LogFormer`
  3. **LogRAG:** Jiang et al. (ISSRE 2024). DOI: `10.5281/zenodo.13372812` · arXiv: `2409.08479` · Repo: `https://github.com/IceMoon1995/LogRAG`
  4. **LogHub (Zenodo):** `https://zenodo.org/records/8196385` (`HDFS_v1.zip`, `BGL.zip`) · GitHub: `https://github.com/logpai/loghub`
  5. **Drain:** He et al. (ICWS 2017) · bản dùng trong benchmark: `LogFormer/Drain.py` (`depth=4, st=0.5`, regex chuẩn HDFS & BGL có sẵn trong `LogFormer/parse_log.py`).
  6. **BigLog (encoder cho DeepSVDD của LogRAG):** `https://github.com/LogAIBox/BigLog` (đặt vào `LogRAG/pretrained/`; xem D5 nếu không tải được checkpoint gốc).
  7. **ACM SIGSOFT Empirical Standards:** `https://github.com/acmsigsoft/EmpiricalStandards`

### 0.3. Kiểm toán lỗi & hạn chế thực tế trong mã nguồn gốc (bắt buộc xử lý ở T3)

| Repo | Phát hiện từ mã nguồn thực tế | Cách xử lý trong kế hoạch |
|---|---|---|
| **LightAD** | 1. `main_hdfs.py:37` hardcode `/mnt/ssd1/yjy/.../shuffle_{i}.npz`.<br>2. Không có `main_bgl.py`; BGL chạy qua `main_super.py` và **chỉ dùng `semantics_match`** (1-NN theo tập token, khoảng cách Jaccard, lấy mẫu ngẫu nhiên 10% `x_train`, dùng `eval()` rất chậm).<br>3. `utils.py` tiền xử lý riêng (loại token chứa chữ số), **không dùng Drain**.<br>4. KNN, DT, SLFN đều là **giám sát** (dùng `y_train`). | Viết `runners/run_lightad.py`: nhận `hdfs_split.npz` / `bgl_split.npz`; chạy 3 bộ phân loại (`knn`, `dt`, `slfn`) trên event-count vector (baseline chung) và giữ tiền xử lý loại-chữ-số + `semantics_match` (đã bỏ `eval()`, vector hóa/cache) làm biến thể tối ưu riêng cho ablation. |
| **LogFormer** | 1. Lệch tên file giữa `preprocess_bgl.py` (`{log_name}_{mode}_data.npz`) và `train_transformer.py` (`{log_name}_training.npz`).<br>2. Lưu toàn bộ vector 768 chiều cho từng dòng vào `.npz` → tràn RAM 29 GB với HDFS/BGL.<br>3. `train_transformer.py` hardcode `seed=123`, `device_ids=[0, 1]`, không có tập `val`, không có early stopping, không có CLI `--seed`/`--epochs`.<br>4. `model.py` dùng `nn.TransformerEncoder` tự định nghĩa (không phải HuggingFace BERT), nên `output_attentions=True` **không tồn tại**. | Viết `runners/run_logformer.py`: lưu chuỗi `template_id` + bảng embedding `(N_templates, 768)` từ `distilbert-base-nli-mean-tokens`, tra cứu động trong `Dataset`; thêm `--seed`, early stopping trên `val`, xuất xác suất softmax cho PR-AUC; thêm flag `return_attn=True` vào `TransformerEncoderLayer` để lấy attention weights cho RQ4. |
| **LogRAG** | 1. `main.py:100` tự cắt `train_ratio=0.8` và chỉ hỗ trợ `Label == '-'` (BGL/Spirit), chưa hỗ trợ HDFS (`BlockId`).<br>2. `bgl.py:85` nhân bản tensor 768 chiều cho **từng dòng** trong RAM (`3,3M × 768 × 4B ≈ 10 GB` cho BGL, `~30 GB` cho HDFS → OOM).<br>3. `RAG.py:122` nạp Mistral full FP32 (`.to(self.device)` → ~28 GB VRAM → OOM trên T4 16 GB).<br>4. `RAG.py:59` hardcode `model="gpt-3.5-turbo"` trong hàm sửa JSON `ask_ChatGPT`.<br>5. `RAG.py:67` dùng `OpenAIEmbeddings("text-embedding-ada-002")` cho KB (trộn phụ thuộc OpenAI vào cả nhánh Mistral!).<br>6. `RAG.py:173-181` gọi LLM **1 lần cho mỗi `EventTemplate` duy nhất** trong số các dòng bị DeepSVDD gắn cờ (tiết kiệm chi phí API lớn).<br>7. `RAG.py:213` gõ nhầm `pos_event_template_counts` vào cột `frequency_intest`.<br>8. `requirements.txt` liệt kê `tensorflow==2.17.0` nhưng chỉ dùng ở `utils/dataloader.py` (không được `main.py` gọi). | Viết `runners/run_lograg.py`: (a) dùng unified split, không tự cắt; (b) cache embedding BigLog theo chuỗi `clean(content)` duy nhất, truyền chỉ số vào `Dataset`; (c) nạp Mistral-7B-Instruct-v0.2 4-bit NF4 (`BitsAndBytesConfig`); (d) dùng `gpt-4o-mini-2024-07-18` qua OpenAI API chuẩn, sửa cả `ask_ChatGPT` và thay bằng JSON parser regex trước khi fallback; (e) dùng local embedding chung cho KB (xem D6); (f) bỏ phụ thuộc TensorFlow; (g) ghi đầy đủ metadata retrieval, token input/output và cache câu trả lời LLM theo `(llm, prompt_hash, query_template, retrieved_templates)`. |

---

## 1. CÁC QUYẾT ĐỊNH THIẾT KẾ CẦN CHỐT (D1–D12)

> Các mục đánh dấu **[Xác nhận GVHD ở T1 — Task 1.12]** sẽ được trình bày trong buổi họp tháng 1.

- **D1 [GVHD] — Đơn vị đánh giá thống nhất (evaluation unit):**
  - **HDFS_v1:** mỗi đơn vị là 1 **block** (`BlockId`).
  - **BGL:** mỗi đơn vị là 1 **cửa sổ thời gian 20 giây, bước trượt 10 giây**, tạo riêng trong từng phần `train` / `val` / `test` sau khi chia theo thời gian 70/15/15 (không cửa sổ nào vắt qua ranh giới). Nhãn đơn vị = `1` nếu có ít nhất 1 dòng bất thường trong cửa sổ.
  - **Quy tắc gộp dự đoán mức dòng → đơn vị** (cho LightAD-BGL `semantics_match` và LogRAG): đơn vị bị dự đoán là `1` nếu có ít nhất 1 dòng trong đơn vị được dự đoán `1`; điểm bất thường của đơn vị = `max(score_line)` trong đơn vị.
- **D2 — Đại diện chính của LightAD trong bảng so sánh 3 phương pháp:** LightAD có 3 bộ phân loại (`knn`, `dt`, `slfn`). Trên mỗi dataset, chạy đủ cả 3 trên `val` và chọn 1 biến thể có F1 cao nhất trên `val` làm đại diện chính của LightAD trên dataset đó (báo cáo đủ cả 3 trong bảng chi tiết / phụ lục).
- **D3 [GVHD] — Giao thức Pre-train + Adapter Tuning của LogFormer:**
  - Cấu hình chính (đúng tinh thần bài báo AAAI 2024): pre-train trên `train` của dataset nguồn → adapter-tune trên `train` của dataset đích (chọn epoch/threshold trên `val` của dataset đích; **tuyệt đối không** dùng `test` của cả hai dataset):
    - Đánh giá trên **HDFS_v1**: pre-train trên `BGL train` → adapter-tune trên `HDFS train`.
    - Đánh giá trên **BGL**: pre-train trên `HDFS train` → adapter-tune trên `BGL train`.
  - Biến thể đối chiếu (ablation): huấn luyện từ đầu trên `train` của chính dataset đích (không transfer) để tách riêng lợi ích của pre-train.
- **D4 — Tối ưu riêng tiền xử lý (ablation ở T3):**
  - **Drain baseline chung:** tất cả 3 phương pháp dùng cùng `LogFormer/Drain.py` (`depth=4, st=0.5`) và cùng tập `BlockId` / cửa sổ trong `data/splits/`.
  - **Tối ưu riêng (tùy chọn từng phương pháp, giữ nguyên ranh giới train/val/test):**
    - LightAD: tiền xử lý gốc bỏ token chứa chữ số (không Drain) + `semantics_match` cho BGL.
    - LogFormer: tinh chỉnh `window_size` (20 vs 40) và ngưỡng `st` (0.4 vs 0.5) trên `val`.
    - LogRAG: tinh chỉnh `threshold` cosine retrieval (0.7 / 0.8 / 0.9) và `topk` (3 / 5) trên `val`.
- **D5 — Pretrained encoder cho DeepSVDD của LogRAG:** ưu tiên tải trọng số **BigLog** chính thức từ GitHub của tác giả BigLog. Nếu liên kết chết/không khả dụng, fallback sang `bert-base-uncased` (cùng kiến trúc BERT 768 chiều mà `bgl.py` dùng `BertModel.from_pretrained`), ghi rõ trong `experiments/deviations_log.md` và Chương 3.
- **D6 [GVHD] — Mô hình embedding cho Knowledge Base của LogRAG:** thay `OpenAIEmbeddings("text-embedding-ada-002")` bằng mô hình embedding cục bộ `BAAI/bge-small-en-v1.5` (384 chiều, nhẹ, miễn phí, chuẩn hóa cosine) cho **cả hai backbone** Mistral-7B và GPT-4o-mini. Lý do: (1) loại bỏ yếu tố nhiễu khi so sánh 2 LLM backbone; (2) tránh lộ phụ thuộc OpenAI API khi đo cấu hình "local hoàn toàn" với Mistral; (3) $0 chi phí embedding.
- **D7 — Kiểm soát rò rỉ dữ liệu RAG:**
  - Khi tinh chỉnh siêu tham số trên `val`: KB **chỉ** chứa unique normal templates từ `train`.
  - Khi đánh giá chính thức trên `test`: dựng lại KB từ unique normal templates của **`train + val`** (đúng như đề cương S01), không chứa bất kỳ dòng hay nhãn nào từ `test`.
  - File audit `results/lograg_kb_audit.json` xác minh tự động `test_line_ids ∩ kb_source_line_ids == ∅` và ghi thống kê độ phủ template (bao nhiêu % template trong `test` đã thấy trong `train+val`).
- **D8 [GVHD] — Tính PR-AUC cho LogRAG:** đầu ra sau bước LLM của LogRAG là nhãn nhị phân `{0, 1}` không kèm xác suất liên tục. Do đó: (a) báo cáo PR-AUC của **Giai đoạn 1 (DeepSVDD anomaly score)**; (b) ở cột PR-AUC của LogRAG đầy đủ ghi `N/A (binary)` (hoặc điểm kết hợp `svdd_score * llm_decision` ghi chú rõ là xấp xỉ) để không báo cáo con số sai lệch.
- **D9 [GVHD] — Thiết kế LogRAG-TG (ND4) và xử lý template chưa từng thấy:**
  - Ma trận đồng xuất hiện $M \in \mathbb{R}^{V \times V}$ xây trên tập `train` (+ `val` khi test): $M_{ij}$ = số block (HDFS) hoặc cửa sổ 20s (BGL) mà template $i$ và $j$ xuất hiện cùng nhau (không cần nhãn, chỉ dùng lịch sử bình thường trong KB). Chuẩn hóa bằng **PMI dương (PPMI)** hoặc tần suất có điều kiện $P(t_j \mid t_i) = M_{ij} / \text{count}(t_i)$ để tránh các template quá phổ biến thống trị.
  - Khi truy vấn 1 dòng/template bị DeepSVDD gắn cờ:
    - Nếu $T_q$ có trong $M$: lấy $\{T_q\} \cup \text{Top-}K_T$ template đồng xuất hiện cao nhất.
    - **Nếu $T_q$ chưa từng thấy (unseen — trường hợp phổ biến nhất của bất thường!):** lấy tập các template đã biết xuất hiện **cùng block / cửa sổ ngữ cảnh** với dòng bị gắn cờ ($C_q$), hợp nhất các template đồng xuất hiện với $C_q$ để lọc KB. Chỉ quay về pure semantic nếu cả $C_q$ rỗng.
  - Trong trường hợp 1 template xuất hiện ở nhiều block khác nhau, gom nhóm theo `(query_template, context_signature)` (hoặc lọc theo phân vị tần suất ngữ cảnh) để vẫn giữ số lần gọi LLM thấp.
- **D10 [GVHD] — Đo `Retrieval Precision@K` cho ND4:** KB của LogRAG gốc **chỉ chứa log bình thường** (`label = 0`), nên định nghĩa "% top-K có cùng nhãn ground-truth với query" sẽ cho kết quả `0%` với mọi query bất thường (`label = 1`) và `100%` với mọi query bình thường! Giải pháp:
  1. Đo **Contextual Relevance@K** trên KB thật (tỷ lệ mẫu truy xuất nằm trong tập template đồng xuất hiện/cùng thành phần hệ thống với query).
  2. Xây thêm một **diagnostic labeled index** từ `train + val` (chỉ phục vụ đo lường `Precision@K` cùng nhãn, **không** dùng làm KB cho mô hình phát hiện) để báo cáo đúng định nghĩa `Precision@K` của đề cương mà không làm hỏng kiến trúc bán giám sát của LogRAG.
- **D11 — Bản chất tất định khi chạy 5 seeds:** một số thành phần (KNN, Drain, LLM với `temperature=0`) có phương sai giữa các seed gần bằng 0. Vẫn chạy đủ 5 seeds (`42..46`) cho toàn bộ cấu hình (seed điều khiển khởi tạo mạng SLFN, DT tie-breaking, LogFormer weights/dataloader shuffle, DeepSVDD weights/minibatch, và thứ tự lấy mẫu đo latency). Ghi chú rõ những mô hình tất định trong Chương 4; khi mọi giá trị giống hệt nhau, Mann-Whitney U vẫn trả p-value hợp lệ (hoặc `p=1.0` nếu hai phân phối trùng nhau).
- **D12 — Giả thuyết khoa học cho ND4 (không biến mục tiêu thành điều kiện gian lận):** các con số `+2–4% F1`, `-20–30% retrieval latency`, `-15–25% API cost` trong đề cương là **giả thuyết kỳ vọng (H1, H2, H3)**. Tiêu chí nghiệm thu kỹ thuật của ND4 là cài đặt đúng, chạy đủ 5 seeds × 2 dataset × 2 LLM, ablation trung thực và kiểm định Mann-Whitney U — **không** điều chỉnh dữ liệu hay chọn lọc seed để ép đạt con số.

---

## 2. CẤU TRÚC THƯ MỤC & DATA CONTRACT CHUNG

### 2.1. Cấu trúc thư mục dự án

```text
code-papers-main/
├── S01.QuiTrinh.Mẫu 2_De cuong LVThS.md   # Đề cương chính thức (source of truth)
├── ke_hoach_thuc_hien.md                  # Kế hoạch tuần (cho người đọc)
├── ke_hoach_agent_executable.md           # File này (cho agent thực thi)
├── README_KE_HOACH.md                     # Chỉ mục hệ thống tài liệu
├── CHANGELOG_ke_hoach.md                  # Nhật ký thay đổi
├── LightAD/  LogFormer/  LogRAG/          # 3 mã nguồn gốc (giữ sạch, patch tối thiểu)
├── common/                                # Thư viện dùng chung cho benchmark
│   ├── seeds.py                           # set_seed(seed) cho random/numpy/torch
│   ├── evaluate.py                        # P/R/F1/PR-AUC/FPR + gộp dòng -> đơn vị
│   ├── profiler.py                        # Warmup+100 latency + thread polling 0.1s NVML/psutil
│   ├── pricing.py                         # Tính chi phí API GPT-4o-mini từ usage tokens
│   └── io_contract.py                     # Lưu/đọc kết quả chuẩn + ghi runs/test_access.log
├── scripts/                               # Scripts tiền xử lý, chia dữ liệu, phân tích
├── runners/                               # Wrappers chuẩn hóa cho 4 hệ thống
│   ├── run_lightad.py
│   ├── run_logformer.py
│   ├── run_lograg.py
│   └── run_lograg_tg.py
├── lograg_tg/                             # Module cải tiến ND4
│   ├── cooccurrence.py
│   └── template_filter.py
├── notebooks/kaggle/                      # 4 notebooks chạy trên Kaggle (LightAD, LogFormer, LogRAG, Analysis)
├── env/                                   # requirements-*.txt, versions.json
├── data/
│   ├── raw/{hdfs_v1,bgl}/                 # Dữ liệu thô từ LogHub (gitignored)
│   ├── parsed/                            # Parquet + templates CSV từ Drain (gitignored)
│   └── splits/                            # hdfs_split.npz, bgl_split.npz + *_meta.json
├── runs/                                  # Kết quả từng lần chạy (theo contract mục 2.3)
│   └── test_access.log                    # Nhật ký mọi lần đọc tập test
├── results/                               # Bảng tổng hợp CSV/JSON cho RQ1–RQ4 & ND4
├── analysis/                              # Báo cáo phân tích, mẫu lỗi, giải thích
├── literature/                            # Tổng quan tài liệu & BibTeX
├── methodology/                           # Taxonomy, RQs, ACM checklist
├── experiments/                           # Báo cáo smoke test, ablation, reproduction, budget
├── reviews/                               # Biên bản họp GVHD theo tháng
└── thesis/                                # Chương LaTeX/Word, bảng, hình, slide
```

### 2.2. Data Contract của Unified Splits (`data/splits/`)

Mỗi dataset có 2 file: `<ds>_split.npz` (dữ liệu chỉ số gọn nhẹ, không lưu chuỗi thô lặp lại) và `<ds>_meta.json` (metadata + bảng tra cứu template).

**`data/splits/hdfs_split.npz`** (đơn vị: block):
- `train_block_ids`, `val_block_ids`, `test_block_ids`: mảng `str` (`BlockId`, đôi một rời nhau).
- `train_seqs`, `val_seqs`, `test_seqs`: mảng `object` (mỗi phần tử là mảng `int32` các `template_idx` theo đúng thứ tự xuất hiện trong block).
- `train_line_ids`, `val_line_ids`, `test_line_ids`: mảng `object` (mỗi phần tử là mảng `int64` các `LineId` tương ứng trong `HDFS.log_structured.parquet`, dùng để nối dữ liệu cho LogRAG).
- `train_y`, `val_y`, `test_y`: mảng `int8` (`0` = Normal, `1` = Anomaly).

**`data/splits/bgl_split.npz`** (đơn vị: cửa sổ trượt 20s / bước 10s, **tạo riêng sau khi chia 70/15/15 theo dòng đã sắp theo `Timestamp`**):
- `train_line_range`, `val_line_range`, `test_line_range`: `[start_idx, end_idx)` trong `BGL.log_structured.parquet` (đảm bảo `train_end <= val_start` và `val_end <= test_start`, không rò rỉ thời gian).
- `train_win_ids`, `val_win_ids`, `test_win_ids`: mảng `int64` mã cửa sổ.
- `train_seqs`, `val_seqs`, `test_seqs`: mảng `object` (mảng `int32` các `template_idx` trong cửa sổ).
- `train_line_ids`, `val_line_ids`, `test_line_ids`: mảng `object` (mảng `int64` các `LineId` trong cửa sổ).
- `train_y`, `val_y`, `test_y`: mảng `int8` (`1` nếu có ≥1 dòng `Label != '-'` trong cửa sổ).

**`data/splits/<ds>_meta.json`**:
```json
{
  "dataset": "hdfs_v1",
  "split_date": "2027-03-02",
  "seed": 42,
  "drain_params": {"depth": 4, "st": 0.5},
  "split_protocol": "80/10/10 stratified by BlockId",
  "counts": {"train": 460048, "val": 57506, "test": 57507},
  "anomaly_rates": {"train": 0.02928, "val": 0.02928, "test": 0.02928},
  "num_templates": 48,
  "templates_file": "data/parsed/HDFS.log_templates.csv",
  "sha256_npz": "<hex>"
}
```

### 2.3. Data Contract của mỗi lần chạy (`runs/<method>/<dataset>/<variant>/<split>/seed<k>/`)

Ví dụ: `runs/lograg/bgl/gpt4o_mini_drain/test/seed42/`
Mọi runner bắt buộc sinh đủ 4 file:
1. `predictions.parquet`: cột `unit_id`, `y_true` (`0/1`), `y_pred` (`0/1`), `y_score` (`float32`, có thể `NaN` nếu chỉ có nhãn nhị phân).
2. `metrics.json`: `precision`, `recall`, `f1`, `pr_auc` (hoặc `null`), `fpr`, `tp`, `fp`, `tn`, `fn`.
3. `cost.json`: `train_time_sec`, `infer_total_sec`, `throughput_sps`, `latency_mean_ms`, `latency_p95_ms`, `latency_n_warmup`, `latency_n_measured`, `peak_vram_mb`, `peak_ram_mb`, `poll_interval_sec`, `api_prompt_tokens`, `api_completion_tokens`, `api_calls`, `api_latency_mean_ms`, `api_cost_usd`.
4. `meta.json`: `method`, `dataset`, `variant`, `split` (`val`|`test`), `seed`, `git_commit`, `hardware`, `versions`, `hyperparams`, `timestamp_utc`.
- Riêng LogRAG & LogRAG-TG sinh thêm `retrieval_log.jsonl` (mỗi dòng: `query_template`, `context_templates`, `retrieved_templates`, `cosine_scores`, `n_retrieved`, `search_space_before`, `search_space_after`, `llm_is_anomaly`, `llm_reason`, `prompt_tokens`, `completion_tokens`, `api_latency_ms`).

---

## 3. GIAI ĐOẠN 1 (T1 — 01/2027): DỮ LIỆU LOG VÀ PHÂN TÍCH LOG

### 📋 TASK 1.0: Chuẩn bị hạ tầng & kiểm soát phiên bản

**Input:** Tài khoản Kaggle, HuggingFace, OpenAI; repo hiện tại.

**Actions:**
1. Trên Kaggle: xác thực số điện thoại để bật **GPU T4 ×2** và **Internet**; kiểm tra hạn mức GPU/tuần trong Settings (~30h/tuần).
2. Trên HuggingFace: tạo read token; vào `https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2` chấp nhận điều khoản truy cập. Lưu `HF_TOKEN` vào **Kaggle Secrets** (tuyệt đối không commit key vào git).
3. Trên OpenAI: tạo API key, đặt hard spending limit `$30` (đủ cho toàn bộ luận văn); lưu `OPENAI_API_KEY` vào Kaggle Secrets.
4. Tạo cấu trúc thư mục ở mục 2.1. Kiểm tra `.gitignore`: giữ nguyên ignore cho `data/raw/`, `data/parsed/`, `runs/` (file lớn), nhưng **gỡ bỏ hoặc ghi rõ cách quản lý** `LightAD/`, `LogFormer/`, `LogRAG/` để các bản patch ở T3 được theo dõi bằng git (hoặc tạo `patches/` + giữ mã nguồn gốc nguyên bản).
5. Khởi tạo thư viện tài liệu tham khảo (Zotero / `literature/02_papers.bib`).

**Output:** `docs/setup_checklist.md`, cấu trúc thư mục dự án, Kaggle Secrets đã kiểm tra.

**Acceptance Criteria:**
- [ ] Kaggle GPU T4 ×2 chạy được `nvidia-smi`
- [ ] `HF_TOKEN` và `OPENAI_API_KEY` đọc được từ Kaggle Secrets (không nằm trong git)
- [ ] Thư mục dự án khớp mục 2.1

**Estimated Time:** 3–4 giờ · **Risk:** Low

---

### 📋 TASK 1.1: Đọc và đối chiếu 3 bài báo gốc với mã nguồn

**Input:** `LightAD.pdf`, `LogFormer.pdf`, `LogRAG.pdf`; mã nguồn `LightAD/`, `LogFormer/`, `LogRAG/`.

**Actions:**
1. Tóm tắt cho từng bài: bài toán, kiến trúc, dữ liệu & cách chia gốc, siêu tham số gốc, chỉ số đánh giá gốc, kết quả bảng chính, hạn chế tác giả nêu.
2. Lập bảng đối chiếu **Bài báo vs Mã nguồn thực tế** (kế thừa và bổ sung mục 0.3): ghi chính xác các điểm mã nguồn khác với bài báo (ví dụ: LightAD không có `main_bgl.py`, LogRAG chỉ có BGL/Spirit và dùng Chroma).

**Output:** `literature/01_core_papers_summary.md`

**Acceptance Criteria:**
- [ ] Đủ 3 bài báo với số liệu F1/P/R gốc trích chính xác từ PDF (không ước đoán)
- [ ] Có sơ đồ luồng xử lý của từng phương pháp
- [ ] Liệt kê đủ các sai khác giữa bài báo và mã nguồn trong repo

**Estimated Time:** 6–8 giờ · **Risk:** Low

---

### 📋 TASK 1.2: Tổng quan tài liệu (≥30 bài báo)

**Input:** 3 bài báo gốc (Task 1.1) làm hạt giống truy ngược/truy xuôi trích dẫn (Semantic Scholar / OpenAlex / Google Scholar).

**Actions:**
1. Thu thập ≥30 bài báo (2017–2025) từ hội nghị/tạp chí uy tín (ICSE, FSE, ASE, ISSRE, AAAI, IJCAI, CCS, DSN, TSE, TOSEM), chia nhóm:
   - Log parsing (≥4 bài): Drain, Spell, Logram, LogHub / LogHub-2.0.
   - Classical ML (≥5 bài): PCA, Invariants Mining, LogCluster, LightAD, SemPCA.
   - Deep Learning tuần tự/đồ thị/Transformer (≥14 bài): DeepLog (CCS'17), LogAnomaly (IJCAI'19), LogRobust (FSE'19), PLELog (ICSE'21 — Probabilistic Label Estimation), NeuralLog (ASE'21), LogBERT (IJCNN'21), LogSY, HitAnomaly, LogFormer (AAAI'24), Logs2Graph (ICSE-C'24), CoLog (2025).
   - LLM & RAG cho LogAD (≥5 bài): LogPrompt, DivLog, LogGPT, RAGLog, LogRAG (ISSRE'24), LogLLM.
   - Empirical studies & Surveys (≥3 bài): Le & Zhang (ICSE'22 — *Log-based Anomaly Detection with Deep Learning: How Far Are We?*), He et al. (CSUR'21), Landauer et al. (2023).
2. Xác minh lại DOI/năm/hội nghị của từng mục trước khi đưa vào `.bib` (không đưa citation chưa kiểm chứng).

**Output:** `literature/02_literature_review.md`, `literature/02_papers.bib`

**Acceptance Criteria:**
- [ ] ≥30 bài báo đầy đủ metadata đã kiểm chứng (tác giả, năm, hội nghị, kiểu học, dataset, đóng góp)
- [ ] File `.bib` biên dịch sạch với `bibtex` (không trùng key, không lỗi cú pháp)

**Estimated Time:** 12–16 giờ · **Risk:** Low

---

### 📋 TASK 1.3: Tổng hợp bản chất dữ liệu log

**Input:** Tài liệu từ Task 1.2 + mẫu thực tế từ `LightAD/datasets/original_datasets/hdfs` và `LogRAG/dataset/BGL/bgl-example.log_structured.csv`.

**Actions:**
1. Hệ thống hóa 4 đặc trưng cốt lõi kèm ví dụ dòng log thật: bán cấu trúc (header + free-text), phi dừng (template biến đổi khi cập nhật mã nguồn), tốc độ sinh cao, mất cân bằng lớp nghiêm trọng.
2. Tổng hợp 3 giai đoạn pipeline phân tích log: Log Parsing (Drain vs Spell vs heuristic) → Session/Window Grouping (BlockId vs Fixed/Sliding Window) → Feature Representation (Event Count Vector, TF-IDF, Semantic Embedding).

**Output:** `literature/03_log_data_characteristics.md`

**Acceptance Criteria:**
- [ ] Đủ 4 đặc trưng + 3 bước pipeline kèm ví dụ thật từ HDFS_v1 và BGL
- [ ] Bảng so sánh các cách biểu diễn đặc trưng (liên kết trực tiếp với 3 phương pháp nghiên cứu)

**Estimated Time:** 3–4 giờ · **Risk:** Low

---

### 📋 TASK 1.4: Checklist ACM SIGSOFT Empirical Standards

**Input:** `https://github.com/acmsigsoft/EmpiricalStandards`

**Actions:**
1. Đọc các chuẩn phù hợp với nghiên cứu benchmark thực nghiệm: **General Standard**, **Data Science**, **Replication** và các bổ trợ **Benchmarking**, **Open Science** *(lưu ý: không dùng chuẩn "Experiments with Human Participants" vì luận văn không thực hiện thí nghiệm trên người dùng)*.
2. Xây dựng bảng kiểm (checklist) ánh xạ từng yêu cầu "Essential" và "Desirable" sang phần tương ứng của luận văn + khung **Threats to Validity** (Internal, External, Construct, Conclusion).

**Output:** `methodology/04_empirical_standards_checklist.md`

**Acceptance Criteria:**
- [ ] Ánh xạ đầy đủ các mục Essential từ General + Benchmarking + Data Science
- [ ] Có mẫu Threats to Validity 4 nhóm sẵn sàng đưa vào Chương 5

**Estimated Time:** 3–4 giờ · **Risk:** Low

---

### 📋 TASK 1.5: Tải bộ dữ liệu HDFS_v1 và BGL từ LogHub

**Input:** LogHub Zenodo (`https://zenodo.org/records/8196385`).

**Actions:**
```bash
mkdir -p data/raw/hdfs_v1 data/raw/bgl

# Tải HDFS_v1 (khoảng 1.5 GB zip -> HDFS.log + preprocessed/anomaly_label.csv)
curl -L -o data/raw/hdfs_v1/HDFS_v1.zip "https://zenodo.org/records/8196385/files/HDFS_v1.zip?download=1"
unzip -o data/raw/hdfs_v1/HDFS_v1.zip -d data/raw/hdfs_v1/

# Tải BGL (khoảng 743 MB uncompressed -> BGL.log)
curl -L -o data/raw/bgl/BGL.zip "https://zenodo.org/records/8196385/files/BGL.zip?download=1"
unzip -o data/raw/bgl/BGL.zip -d data/raw/bgl/

# Kiểm tra nhanh số dòng và SHA256
wc -l data/raw/hdfs_v1/HDFS.log data/raw/bgl/BGL.log
shasum -a 256 data/raw/hdfs_v1/HDFS.log data/raw/bgl/BGL.log > data/raw/checksums.sha256
```
*(Ghi chú: file `LightAD/datasets/original_datasets/anomaly_label.csv` đã có sẵn 17,8 MB trong repo — đối chiếu SHA256 với bản vừa tải từ LogHub để xác nhận khớp 100%.)*

**Output:** `data/raw/hdfs_v1/HDFS.log`, `data/raw/hdfs_v1/preprocessed/anomaly_label.csv`, `data/raw/bgl/BGL.log`, `data/raw/checksums.sha256`, `data/README.md`.

**Acceptance Criteria:**
- [ ] `HDFS.log` có đúng **11.175.629** dòng; `anomaly_label.csv` có **575.061** block (16.838 Anomaly ≈ 2,93%)
- [ ] `BGL.log` có đúng **4.747.963** dòng (348.460 dòng có `Label != '-'` ≈ 7,34%)
- [ ] Lưu checksum và nguồn tải trong `data/README.md`

**Estimated Time:** 1–2 giờ · **Risk:** Low

---

### 📋 TASK 1.6: Xây dựng pipeline Log Parsing bằng Drain (baseline chung)

**Input:** `data/raw/hdfs_v1/HDFS.log`, `data/raw/bgl/BGL.log`, `LogFormer/Drain.py`, regex chuẩn trong `LogFormer/parse_log.py`.

**Actions:**
Viết `scripts/parse_logs.py` gọi trực tiếp `LogFormer/Drain.py` với đúng tham số của đề cương (`depth=4, st=0.5`, `keep_para=False` để tăng tốc và tiết kiệm đĩa), trích `BlockId` cho HDFS bằng regex `r'blk_-?\d+'` và lưu định dạng **Parquet** (nhỏ hơn CSV ~5×, đọc nhanh ~10×) kèm `*_templates.csv`:

```python
# scripts/parse_logs.py
import os, re, sys, time, json
import pandas as pd

sys.path.insert(0, os.path.abspath("LogFormer"))
import Drain

CONFIGS = {
    "HDFS": {
        "indir": "data/raw/hdfs_v1",
        "log_file": "HDFS.log",
        "log_format": "<Date> <Time> <Pid> <Level> <Component>: <Content>",
        "regex": [
            r"blk_(|-)[0-9]+",
            r"(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)",
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
        ],
    },
    "BGL": {
        "indir": "data/raw/bgl",
        "log_file": "BGL.log",
        "log_format": "<Label> <Timestamp> <Date> <Node> <Time> <NodeRepeat> <Type> <Component> <Level> <Content>",
        "regex": [
            r"core\.\d+",
            r"(?:\/[\*\w\.-]+)+",
            r"(/|)([0-9]+\.){3}[0-9]+(:[0-9]+|)(:|)",
            r"0x[0-9a-f]+(?: [0-9a-f]{8})*",
            r"[0-9a-f]{8}(?: [0-9a-f]{8})*",
            r"(?<=[^A-Za-z0-9])(\-?\+?\d+)(?=[^A-Za-z0-9])|[0-9]+$",
        ],
    },
}

def run_parse(name, outdir="data/parsed", depth=4, st=0.5):
    os.makedirs(outdir, exist_ok=True)
    cfg = CONFIGS[name]
    t0 = time.time()
    parser = Drain.LogParser(
        cfg["log_format"], indir=cfg["indir"], outdir=outdir,
        depth=depth, st=st, rex=cfg["regex"], keep_para=False
    )
    parser.parse(cfg["log_file"])
    elapsed = time.time() - t0

    csv_path = os.path.join(outdir, cfg["log_file"] + "_structured.csv")
    df = pd.read_csv(csv_path, low_memory=False)
    if name == "HDFS":
        df["BlockId"] = df["Content"].astype(str).str.extract(r"(blk_-?\d+)")
    else:
        df["Timestamp"] = pd.to_numeric(df["Timestamp"], errors="coerce")
        df["BinaryLabel"] = (df["Label"].astype(str) != "-").astype("int8")

    pq_path = os.path.join(outdir, f"{name}.log_structured.parquet")
    df.to_parquet(pq_path, index=False)
    os.remove(csv_path)  # giữ parquet để tiết kiệm ổ đĩa; xuất CSV slice khi cần
    return {"dataset": name, "rows": len(df), "elapsed_sec": round(elapsed, 2)}
```

**Output:**
- `data/parsed/HDFS.log_structured.parquet`, `data/parsed/HDFS.log_templates.csv`
- `data/parsed/BGL.log_structured.parquet`, `data/parsed/BGL.log_templates.csv`
- `scripts/parse_logs.py`, `data/parsed/parse_summary.json`

**Acceptance Criteria:**
- [ ] Không mất dòng so với file thô (`rows` khớp 100%: HDFS = 11.175.629, BGL = 4.747.963)
- [ ] HDFS: >99,9% dòng trích được `BlockId`, số unique template khoảng 40–60
- [ ] BGL: cột `Timestamp` hợp lệ (không NaN), số unique template khoảng 350–1.500 (ghi nhận chính xác)
- [ ] Thời gian parse được ghi vào `parse_summary.json`

**Estimated Time:** 4–6 giờ · **Risk:** Low

---

### 📋 TASK 1.7: Phân tích thống kê mô tả hai bộ dữ liệu

**Input:** `data/parsed/{HDFS,BGL}.log_structured.parquet`, `data/parsed/{HDFS,BGL}.log_templates.csv`, `data/raw/hdfs_v1/preprocessed/anomaly_label.csv`.

**Actions:**
Viết `scripts/analyze_datasets.py` tính:
1. **HDFS_v1:** tổng số dòng, số unique templates, số block có nhãn, tỷ lệ block bất thường (kỳ vọng 2,93%), phân phối độ dài chuỗi sự kiện/block (min, P50, P95, P99, max), top-10 template phổ biến nhất.
2. **BGL:** tổng số dòng, số unique templates, số & tỷ lệ dòng bất thường (7,34%), khoảng thời gian min–max `Timestamp`, **thử nghiệm cửa sổ trượt 20s / bước 10s** trên toàn bộ chuỗi thời gian (và riêng trên từng phần 70/15/15) để đếm **chính xác số cửa sổ thực tế** và tỷ lệ cửa sổ bất thường — đối chiếu ngay với con số dự kiến trong đề cương (`60.493 / 12.963 / 12.963`), ghi nhận chênh lệch nếu có.
3. Sinh biểu đồ phân phối tần suất template (log-scale) và phân phối độ dài chuỗi.

**Output:** `analysis/dataset_statistics.json`, `analysis/dataset_comparison_table.md`, `thesis/figures/fig_dataset_distributions.pdf`

**Acceptance Criteria:**
- [ ] Số liệu HDFS_v1 khớp LogHub (575.061 block, 2,93% bất thường)
- [ ] Có số cửa sổ BGL thực tế với 20s/10s và so sánh rõ với số trong đề cương
- [ ] Biểu đồ độ phân giải ≥300 DPI / vector PDF

**Estimated Time:** 3–4 giờ · **Risk:** Low

---

### 📋 TASK 1.8: So sánh đặc điểm HDFS_v1 vs BGL và hệ quả thực nghiệm

**Input:** `analysis/dataset_statistics.json`, bài báo LogHub & 3 bài báo gốc.

**Actions:**
Phân tích ít nhất 6 trục khác biệt và hệ quả trực tiếp lên giao thức thực nghiệm: (1) kiến trúc hệ thống (phân tán vs siêu máy tính); (2) cơ chế lỗi (fault injection vs lỗi tự nhiên); (3) cấp độ nhãn (block-level vs line-level); (4) cách gom nhóm (BlockId vs time sliding window 20s/10s); (5) giao thức chia (stratified vs chronological để tránh rò rỉ thời gian); (6) mức độ biến thiên template giữa train và test (unseen template rate).

**Output:** `analysis/hdfs_vs_bgl_comparison.md`

**Acceptance Criteria:**
- [ ] ≥6 trục so sánh có số liệu thực từ Task 1.7
- [ ] Liên kết rõ ràng sang lý do chọn D1 (đơn vị đánh giá) và cách chia dữ liệu

**Estimated Time:** 2–3 giờ · **Risk:** Low

---

### 📋 TASK 1.9 – 1.12: Hoàn thiện RQ, nháp Chương 1–2, họp GVHD

- **Task 1.9:** Viết `methodology/research_questions.md` phát biểu chính thức RQ1–RQ4 + giả thuyết H1–H3 cho ND4 (khớp 100% mục 4 đề cương S01).
- **Task 1.10–1.11:** Viết nháp `thesis/chapters/01_introduction.tex` (12–15 trang) và `thesis/chapters/02_background_part1.tex` (10 trang — bản chất log, pipeline parsing, mô tả 2 dataset).
- **Task 1.12:** Tổng hợp gói review tháng 1 + danh sách **6 quyết định thiết kế cần GVHD xác nhận** (D1, D3, D6, D8, D9, D10) và số cửa sổ BGL thực tế → lưu biên bản `reviews/month1.md`.

**Gate T1:** Kiểm tra đủ 11 đầu mục deliverable T1 trước khi chuyển sang T2.

---

## 4. GIAI ĐOẠN 2 (T2 — 02/2027): PHÁT HIỆN BẤT THƯỜNG + MÔI TRƯỜNG

### 📋 TASK 2.1 – 2.5: Khung khái niệm, Taxonomy & Nháp Chương 2 (phần 2)

**Input:** `literature/02_literature_review.md`, `literature/01_core_papers_summary.md`.

**Actions:**
1. **Task 2.1–2.2 (`methodology/05_anomaly_taxonomy.md`):** Định nghĩa chuẩn *Anomaly vs Fault vs Failure* (theo Avizienis et al. & He et al.); phân loại *Point / Collective / Contextual anomaly* kèm ví dụ log thật từ HDFS_v1 (collective: thiếu bước ghi block) và BGL (point: dòng lỗi phần cứng `FATAL`/`FAILURE`).
2. **Task 2.3–2.4 (`methodology/06_method_taxonomy.md`):**
   - Phân loại theo mức độ giám sát (**sửa lỗi của kế hoạch v1**):
     - **Supervised:** LightAD (KNN, DT, SLFN — tất cả dùng nhãn `y_train`), LogFormer (phân loại nhị phân có nhãn).
     - **Semi-supervised:** LogRAG (DeepSVDD chỉ huấn luyện trên dữ liệu bình thường; RAG truy xuất template bình thường).
     - **Unsupervised:** PCA, Invariants Mining (nêu trong cơ sở lý thuyết để đối chiếu).
   - Phân loại theo họ kỹ thuật (ML cổ điển / DL tuần tự & Transformer / LLM + RAG) + sơ đồ cây taxonomy 3 tầng (`thesis/figures/fig_taxonomy.pdf`).
3. **Task 2.5:** Viết `thesis/chapters/02_background_part2.tex` (10–12 trang: định nghĩa, taxonomy, chi tiết 3 phương pháp LightAD/LogFormer/LogRAG, các chỉ số P/R/F1/PR-AUC/FPR cho dữ liệu mất cân bằng).

**Acceptance Criteria:**
- [ ] Xếp đúng kiểu giám sát của cả 3 phương pháp (không gán nhầm LightAD-KNN là unsupervised)
- [ ] Mỗi dạng bất thường có ví dụ thật trích từ HDFS_v1 / BGL
- [ ] Chương 2 biên dịch PDF sạch

**Estimated Time:** 20–25 giờ · **Risk:** Low

---

### 📋 TASK 2.6 – 2.8: Thiết lập môi trường Kaggle & Dataset riêng tư

**Input:** `LightAD/requirements.txt`, `LogRAG/requirements.txt`, `data/parsed/`.

**Actions:**
1. Tạo 4 Kaggle Notebooks độc lập trong `notebooks/kaggle/` (tránh xung đột thư viện giữa các phương pháp):
   - `01_lightad.ipynb` (CPU/GPU, dùng `scikit-learn`, `numpy`, `scipy`, `rapidfuzz` hoặc `distance`)
   - `02_logformer.ipynb` (GPU T4, dùng PyTorch sẵn của Kaggle + `sentence-transformers`)
   - `03_lograg.ipynb` (GPU T4, dùng PyTorch sẵn của Kaggle + `transformers`, `bitsandbytes`, `accelerate`, `chromadb`, `sentence-transformers`, `openai`, `langchain==0.2.14` — **không cài `tensorflow`**)
   - `04_analysis.ipynb` (CPU, dùng `scipy`, `statsmodels`, `matplotlib`, `seaborn`, `pandas`)
2. Ở đầu mỗi notebook, ghi tự động phiên bản phần cứng/phần mềm thực tế vào `env/versions_<nb>.json` (`python`, `torch`, `cuda`, `transformers`, `sklearn`, `bitsandbytes`, `openai`, tên GPU).
3. Upload thư mục `data/parsed/` (Parquet + templates) và `anomaly_label.csv` lên **Kaggle Private Dataset** (`logad-bench-data`) để mount read-only tại `/kaggle/input/logad-bench-data` — giữ trống toàn bộ 20 GB của `/kaggle/working` cho checkpoint và kết quả.
4. Kiểm tra tải trọng số **BigLog** (cho LogRAG) và lưu vào Kaggle Dataset phụ `logad-pretrained` (hoặc ghi nhận fallback sang `bert-base-uncased` theo D5).

**Output:** `notebooks/kaggle/*.ipynb`, `env/requirements-*.txt`, `env/versions.json`, Kaggle Dataset `logad-bench-data`.

**Acceptance Criteria:**
- [ ] Cả 3 notebook import thành công toàn bộ thư viện mà không xung đột
- [ ] `/kaggle/input/logad-bench-data` mount thành công và đọc được Parquet trong <5 giây
- [ ] Dung lượng dùng trong `/kaggle/working` < 1 GB trước khi chạy thí nghiệm

**Estimated Time:** 5–6 giờ · **Risk:** Medium

---

### 📋 TASK 2.9: Smoke Test cả 3 repo trên Kaggle (giảm rủi ro sớm)

**Input:** Kaggle Notebooks (Task 2.6), dữ liệu mẫu có sẵn (`LightAD/datasets/original_datasets/hdfs`, `LogRAG/dataset/BGL/bgl-example.log_structured.csv`).

**Actions:**
Chạy thử end-to-end bản nhỏ (1–5 phút mỗi repo) trên Kaggle 2× T4:
1. **LightAD:** chạy `preprocess.py` + `knn/dt/slfn` trên HDFS 100k mẫu.
2. **LogFormer:** tạo 1.000 cửa sổ mẫu, chạy `train_transformer.py` 1 epoch + `tune_transformer.py` 1 epoch.
3. **LogRAG (quan trọng nhất):**
   - Nạp `mistralai/Mistral-7B-Instruct-v0.2` với `BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)`, đo VRAM đỉnh (kỳ vọng ~4,5–5,5 GB / 16 GB T4) và tốc độ sinh JSON cho 10 template mẫu.
   - Gọi `gpt-4o-mini-2024-07-18` qua OpenAI API cho 10 template mẫu, đo latency, token input/output và kiểm tra tỷ lệ trả về JSON hợp lệ.
   - Chạy DeepSVDD 5 epoch trên `bgl-example.log_structured.csv` với BigLog (hoặc fallback D5).

**Output:** `experiments/00_smoke_test.md` (bảng thời gian, VRAM, RAM, chi phí ước lượng, mọi lỗi cài đặt đã xử lý).

**Acceptance Criteria:**
- [ ] Cả 3 phương pháp chạy thông 1 vòng hoàn chỉnh trên dữ liệu mẫu
- [ ] Mistral-7B 4-bit nạp gọn trên 1 GPU T4 (< 8 GB VRAM) và sinh được JSON hợp lệ
- [ ] GPT-4o-mini trả về JSON hợp lệ kèm `usage.prompt_tokens` và `usage.completion_tokens`

**Estimated Time:** 6–8 giờ · **Risk:** High (đưa lên T2 để xử lý dứt điểm trước T3)

---

### 📋 TASK 2.10: Xây dựng bộ thư viện tiện ích dùng chung (`common/`)

**Input:** Data Contract (mục 2.3) và yêu cầu xử lý bất định trong S01.

**Actions:**
Viết và unit-test 5 module trong `common/`:
1. `common/seeds.py`: `set_seed(seed)` cố định `random`, `numpy`, `torch`, `torch.cuda`, `PYTHONHASHSEED`.
2. `common/profiler.py`:
   - `PeakMemoryMonitor(poll_interval=0.1)`: chạy luồng nền (`threading.Thread`) gọi `pynvml` (VRAM đỉnh trên tất cả GPU dùng) và `psutil.Process().memory_info().rss` (RAM đỉnh, cộng cả tiến trình con) mỗi **0,1 giây** (khớp chính xác yêu cầu đề cương S01).
   - `measure_latency(predict_one_fn, samples, n_warmup=10, n_measure=100)`: chạy **10 mẫu warmup** (bỏ qua) → đo **100 mẫu tiếp theo** với `torch.cuda.synchronize()` (nếu dùng GPU) và `time.perf_counter()`, trả về `mean_ms`, `std_ms`, `p50_ms`, `p95_ms`, `p99_ms`.
3. `common/pricing.py`: tính chi phí USD theo đơn giá tách biệt `input_per_1m` và `output_per_1m` (đọc từ `env/pricing.json` có ghi ngày cập nhật, ví dụ GPT-4o-mini: `$0.15 / 1M` input, `$0.60 / 1M` output — xác minh lại trên trang giá OpenAI vào thời điểm chạy).
4. `common/io_contract.py`: hàm `save_run(...)` kiểm tra schema bắt buộc trước khi ghi, và `load_split(dataset, split)` tự động ghi timestamp + script + git commit vào `runs/test_access.log` bất cứ khi nào `split == "test"`.
5. `tests/test_common.py`: kiểm thử `PeakMemoryMonitor`, `measure_latency`, `pricing`, và `test_access.log`.

**Output:** `common/*.py`, `env/pricing.json`, `tests/test_common.py`.

**Acceptance Criteria:**
- [ ] `pytest tests/test_common.py` pass 100%
- [ ] `PeakMemoryMonitor` bắt được mức tăng RAM/VRAM giả lập với độ phân giải 0,1s
- [ ] Mọi lần đọc `test` đều ghi dấu vết vào `runs/test_access.log`

**Estimated Time:** 5–6 giờ · **Risk:** Low

---

### 📋 TASK 2.11 – 2.13: Nháp Chương 3, Ngân sách & Họp GVHD

- **Task 2.11:** Viết `thesis/chapters/03_methodology.tex` (15 trang): pipeline 5 bước, giao thức chia dữ liệu, bảng quyết định thiết kế D1–D10, kiểm soát công bằng & rò rỉ RAG, cấu hình Kaggle 2× T4 & 2 LLM backbone, giao thức đo độ trễ/bộ nhớ/chi phí API, Mann-Whitney U.
- **Task 2.12:** Ngoại suy từ `experiments/00_smoke_test.md` sang `experiments/budget.md` (số giờ GPU Kaggle mỗi tuần cho T3–T5 và ngân sách USD cho GPT-4o-mini).
- **Task 2.13:** Họp GVHD duyệt Chương 2 (hoàn chỉnh) + Chương 3 (nháp) + ngân sách → `reviews/month2.md`.

**Gate T2:** Smoke test pass 3/3 repo + `common/` unit test pass + GVHD duyệt Chương 2–3.

---

## 5. GIAI ĐOẠN 3 (T3 — 03/2027): UNIFIED SPLITS & TÁI LẬP 3 BASELINE

### 📋 TASK 3.1: Xây dựng Unified Splits (`.npz` + metadata)

**Input:** `data/parsed/{HDFS,BGL}.log_structured.parquet`, `data/raw/hdfs_v1/preprocessed/anomaly_label.csv`.

**Actions:**
Viết `scripts/split_data.py` tuân thủ đúng Data Contract mục 2.2:
1. **HDFS_v1 (80/10/10 stratified, `seed=42`):**
   - Nhóm `HDFS.log_structured.parquet` theo `BlockId` (giữ nguyên thứ tự `LineId`), gán nhãn từ `anomaly_label.csv` (`Anomaly -> 1, Normal -> 0`).
   - Dùng `train_test_split(..., test_size=0.2, stratify=y, random_state=42)` → tách tiếp 20% thành 10% `val` + 10% `test` (`test_size=0.5, stratify=y_temp, random_state=42`).
   - Kiểm tra assertion: 3 tập `BlockId` đôi một rời nhau, tỷ lệ bất thường lệch < 0,05%.
2. **BGL (70/15/15 chronological + cửa sổ trượt 20s / bước 10s không vượt ranh giới):**
   - Sắp xếp `BGL.log_structured.parquet` ổn định (`mergesort`) theo `(Timestamp, LineId)`.
   - Cắt theo vị trí dòng: `[0 : 0.70*N)` = `train`, `[0.70*N : 0.85*N)` = `val`, `[0.85*N : N)` = `test`.
   - Trong **từng phần riêng biệt**, tạo cửa sổ trượt thời gian `[t, t + 20)` với bước `t += 10` (bỏ cửa sổ rỗng không chứa dòng nào). Nhãn cửa sổ = `1` nếu có ≥1 dòng `BinaryLabel == 1`.
   - Kiểm tra assertion: `max(train_line_id) < min(val_line_id)` và `max(val_line_id) < min(test_line_id)` (hoặc theo vị trí đã sắp thời gian), không có dòng nào thuộc 2 split.
3. Lưu `data/splits/hdfs_split.npz`, `data/splits/bgl_split.npz`, `hdfs_meta.json`, `bgl_meta.json` và upload lên Kaggle Dataset `logad-bench-splits`.

**Output:** `scripts/split_data.py`, `data/splits/{hdfs,bgl}_split.npz`, `data/splits/{hdfs,bgl}_meta.json`.

**Acceptance Criteria:**
- [ ] HDFS: 0 giao nhau giữa `train/val/test` `BlockId`; tổng = 575.061 block; tỷ lệ bất thường ~2,93% ở cả 3 tập
- [ ] BGL: thứ tự thời gian bảo toàn tuyệt đối; 0 dòng chung giữa các split; ghi rõ số cửa sổ thực tế trong `bgl_meta.json`
- [ ] Tổng dung lượng `.npz` nằm trong giới hạn lưu trữ Kaggle (tham chiếu đề cương ~341 MB)

**Estimated Time:** 4–6 giờ · **Risk:** Low

---

### 📋 TASK 3.2: Xây dựng `common/evaluate.py` thống nhất

**Input:** Định nghĩa chỉ số trong S01 (P, R, F1, PR-AUC, FPR) và quy tắc gộp dòng → đơn vị (D1).

**Actions:**
Viết `common/evaluate.py` gồm:
- `aggregate_line_to_unit(unit_line_ids, line_pred_map, line_score_map=None)`: ánh xạ dự đoán/điểm mức dòng lên từng block (HDFS) hoặc cửa sổ (BGL) bằng phép `any` (cho `y_pred`) và `max` (cho `y_score`).
- `compute_metrics(y_true, y_pred, y_score=None)`: tính `precision`, `recall`, `f1` (`zero_division=0`), `fpr = fp / (fp + tn)`, `pr_auc = average_precision_score(y_true, y_score)` khi `y_score` hợp lệ (không có NaN và có cả lớp 0 và 1), cùng `tp, fp, tn, fn`.
- Unit test `tests/test_evaluate.py` kiểm tra trường hợp biên (toàn 0, toàn 1, `y_score=None`, khớp với công thức tay).

**Output:** `common/evaluate.py`, `tests/test_evaluate.py`.

**Acceptance Criteria:**
- [ ] `pytest tests/test_evaluate.py` pass 100%
- [ ] Xử lý an toàn mọi trường hợp biên mà không sinh `NaN` hoặc `ZeroDivisionError`

**Estimated Time:** 3–4 giờ · **Risk:** Low

---

### 📋 TASK 3.3: Tái lập & chuẩn hóa LightAD

**Input:** `LightAD/`, `data/splits/{hdfs,bgl}_split.npz`, `common/`.

**Actions:**
Viết `runners/run_lightad.py` (không phụ thuộc đường dẫn hardcode `/mnt/ssd1/...`):
1. **Biến thể Drain baseline chung (`--preproc drain`):**
   - Biểu diễn mỗi block (HDFS) / cửa sổ 20s (BGL) thành **event-count vector** (độ dài = số template trong `train`, thêm 1 cột `OOV` cho template chưa thấy — tuyệt đối chỉ fit từ điển trên `train`).
   - Chạy cả 3 bộ phân loại gốc của LightAD: `knn` (`n_neighbors=1`, giữ deduplicate train như `LightAD/models/classifiers.py`), `dt` (`DecisionTreeClassifier(random_state=seed)`), `slfn` (`MLPClassifier(hidden_layer_sizes=(25,), random_state=seed)`).
   - Tinh chỉnh siêu tham số / ngưỡng xác suất (cho `dt`, `slfn`) trên `val` để tối ưu F1; lưu mô hình tốt nhất theo `val` (D2).
2. **Biến thể tối ưu riêng (`--preproc native`, cho ablation Task 3.10):**
   - Tiền xử lý gốc bỏ token chứa chữ số của `LightAD/utils.py` trên đúng ranh giới `train/val/test` của unified splits; với BGL chạy thêm `semantics_match` (Jaccard 1-NN, đã loại bỏ `eval()` bằng `frozenset` token để chạy nhanh và an toàn) rồi gộp dự đoán dòng → cửa sổ 20s/10s bằng `aggregate_line_to_unit`.
3. Chạy đủ 5 seeds (`42..46`) trên `val` (cả HDFS & BGL) và ghi theo Data Contract mục 2.3.

**Output:** `runners/run_lightad.py`, `runs/lightad/{hdfs,bgl}/*/val/seed{42..46}/`, `experiments/01_lightad_reproduction.md`.

**Acceptance Criteria:**
- [ ] Chạy xong cả 3 bộ phân loại × 2 dataset × 5 seeds trên `val` không lỗi
- [ ] Biến thể `native` trên BGL chạy không dùng `eval()`, hoàn tất trong thời gian hợp lý
- [ ] Chốt được 1 bộ phân loại đại diện LightAD cho HDFS và 1 cho BGL dựa trên F1 tập `val`

**Estimated Time:** 6–8 giờ · **Risk:** Low

---

### 📋 TASK 3.4 – 3.6: Tái lập LogRAG (BGL + Kiểm soát rò rỉ + Mở rộng HDFS_v1)

> **Ưu tiên thực hiện ở Tuần 2 của T3** vì có rủi ro kỹ thuật cao nhất. Nếu đến cuối tuần 2 vẫn tắc nghẽn không giải quyết được, kích hoạt phương án dự phòng đã nêu trong `ke_hoach_thuc_hien.md`.

**Input:** `LogRAG/`, `data/splits/{bgl,hdfs}_split.npz`, `data/parsed/*.parquet`, Kaggle Secrets (`HF_TOKEN`, `OPENAI_API_KEY`).

**Actions:**
Viết `runners/run_lograg.py` khắc phục toàn bộ 8 vấn đề đã kiểm toán ở mục 0.3:

1. **Giai đoạn 1 — DeepSVDD trên BGL & HDFS_v1:**
   - Trích các dòng thuộc `train` của unified split:
     - BGL: lấy dòng bình thường (`BinaryLabel == 0`) trong `train_line_range`.
     - HDFS_v1 (**Task 3.6 — mở rộng**): lấy toàn bộ dòng thuộc các block có `train_y == 0` (từ `train_line_ids`).
   - **Tối ưu bộ nhớ (tránh OOM 29 GB RAM):** tính `clean(content)` và gom nhóm theo chuỗi sạch duy nhất `unique_texts`; encode một lần bằng BigLog (hoặc `bert-base-uncased` theo D5) theo batch trên GPU → lưu bảng `embeddings.npy` (`N_unique × 768`, float16) và mảng chỉ số `line_to_emb_idx.npy` (`int32`). `Dataset` tra cứu theo chỉ số khi train DeepSVDD!
   - Huấn luyện `DeepSVDD('soft-boundary')` với `--seed` (`42..46`), chọn ngưỡng điểm bất thường trên `val` (tối ưu F1 trên đơn vị block/cửa sổ, lưu `svdd_threshold`).
   - Xuất danh sách `LineId` bị gắn cờ trên `val` (hoặc `test`), lưu kèm `svdd_score` để tính PR-AUC giai đoạn 1 (D8).

2. **Giai đoạn 2 — RAG Post-Processing + Kiểm soát rò rỉ (Task 3.5):**
   - **Xây dựng Knowledge Base:**
     - Khi chạy trên `val`: KB = tập `EventTemplate` duy nhất của các dòng bình thường trong `train`.
     - Khi chạy trên `test`: KB = tập `EventTemplate` duy nhất của các dòng bình thường trong `train + val`.
   - Embed KB bằng `BAAI/bge-small-en-v1.5` (chuẩn hóa L2, cosine similarity — D6) và lưu vào Chroma/FAISS (dùng `chromadb` hoặc `faiss.IndexFlatIP` vì tập unique templates nhỏ chỉ 50–1.500 mẫu → tìm kiếm <1 ms!).
   - **Chạy kiểm toán rò rỉ tự động (`scripts/audit_rag_leakage.py`):** xác nhận 0 dòng `test` nào nằm trong nguồn xây KB, lưu `results/lograg_kb_audit.json`.
   - **Hai LLM backbone:**
     - `mistral`: `mistralai/Mistral-7B-Instruct-v0.2` nạp 4-bit NF4 (`BitsAndBytesConfig`), `do_sample=False`, `max_new_tokens=256`.
     - `gpt4o_mini`: OpenAI client chính thức (`https://api.openai.com/v1`), model `gpt-4o-mini-2024-07-18`, `temperature=0`, `response_format={"type": "json_object"}` (loại bỏ gần như 100% lỗi parse JSON và bỏ hàm `ask_ChatGPT` gọi `gpt-3.5-turbo`!).
   - **Cache LLM & ghi log đầy đủ:** suy luận 1 lần cho mỗi `EventTemplate` duy nhất bị DeepSVDD gắn cờ (đúng cơ chế `RAG.py:173-181`), cache theo `(llm_id, prompt_version, query_template, tuple(retrieved_templates))` để không tốn tiền gọi lại nếu phiên Kaggle bị ngắt giữa chừng; ghi đầy đủ `retrieval_log.jsonl` (mục 2.3).
   - Sửa lỗi gõ nhầm cột `frequency_intest` của `RAG.py:213`.
   - Gộp các `LineId` được LLM xác nhận `is_anomaly == 1` lên đơn vị block (HDFS) / cửa sổ 20s (BGL) bằng `aggregate_line_to_unit` (D1).

**Output:**
- `runners/run_lograg.py`, `scripts/audit_rag_leakage.py`
- `results/lograg_kb_audit.json`
- `runs/lograg/{bgl,hdfs}/{mistral,gpt4o_mini}_drain/val/seed{42..46}/`
- `experiments/03_lograg_reproduction.md`

**Acceptance Criteria:**
- [ ] `audit_rag_leakage.py` pass 100% (0 rò rỉ nhãn/dòng test vào KB)
- [ ] Chạy thông trên cả BGL và HDFS_v1 với cả Mistral-7B 4-bit và GPT-4o-mini
- [ ] Không OOM trên Kaggle T4 (16 GB VRAM, 29 GB RAM)
- [ ] `retrieval_log.jsonl` ghi đủ `cosine_scores`, `n_retrieved`, `prompt_tokens`, `completion_tokens`, `api_latency_ms`

**Estimated Time:** 16–22 giờ · **Risk:** High

---

### 📋 TASK 3.7 – 3.8: Tái lập & chuẩn hóa LogFormer

**Input:** `LogFormer/`, `data/splits/{hdfs,bgl}_split.npz`, `common/`.

**Actions:**
Viết `runners/run_logformer.py` sử dụng trực tiếp kiến trúc `LogFormer/model.py` (`Model`, `TransformerEncoderLayer`, `Adapter`) nhưng sửa toàn bộ lỗi ở mục 0.3:
1. **Tiết kiệm RAM:** encode danh sách unique `EventTemplate` bằng `SentenceTransformer('distilbert-base-nli-mean-tokens')` thành ma trận `E` kích thước `(N_templates + 1, 768)` (hàng 0 = vector 0 cho padding/OOV). `Dataset` nhận mảng `template_idx` từ `*_split.npz`, cắt/pad theo `window_size` (mặc định 20, thử 40 cho biến thể tối ưu riêng) và tra cứu `E[seq_ids]` ngay khi lấy batch.
2. **Hỗ trợ seed, GPU linh hoạt & early stopping:**
   - Nhận `--seed` (`42..46`) thay vì hardcode `123`.
   - Chỉ dùng `DataParallel` khi `torch.cuda.device_count() > 1` (chạy được cả 1 T4 lẫn 2 T4).
   - Sau mỗi epoch, đánh giá F1 trên `val`, lưu checkpoint tốt nhất (early stopping `patience=3`), tối ưu ngưỡng xác suất `p(anomaly) = softmax(logits)[:, 1]` trên `val`.
3. **Pipeline 2 giai đoạn (Task 3.8 — D3):**
   - Pre-train (`mode='adapter'`, huấn luyện toàn bộ mạng) trên `train` của dataset nguồn (`BGL -> HDFS` và `HDFS -> BGL`) cho từng seed.
   - Adapter-tune (`model.train_adapter()`, chỉ mở khóa `adapter1, adapter2, norm1, norm2, fc1`) trên `train` của dataset đích, chọn checkpoint tốt nhất trên `val` của dataset đích.
   - Chạy thêm biến thể huấn luyện trực tiếp (không pre-train chéo) trên `val` để ghi vào ablation.
4. **Hook trích Attention cho RQ4:** bổ sung tùy chọn `return_attn=True` trong `TransformerEncoderLayer.forward` truyền `need_weights=True, average_attn_weights=False` vào `self.self_attn` để lưu ma trận attention ở T5.

**Output:** `runners/run_logformer.py`, `runs/logformer/{hdfs,bgl}/*/val/seed{42..46}/`, `experiments/02_logformer_reproduction.md`.

**Acceptance Criteria:**
- [ ] Pre-train + adapter-tune hội tụ ổn định trên cả 2 chiều chuyển giao (BGL→HDFS, HDFS→BGL) với 5 seeds
- [ ] Xuất được `y_score` liên tục để tính PR-AUC chính xác
- [ ] Trích xuất được ma trận attention `(n_layers, n_heads, L, L)` trên mẫu thử cho RQ4

**Estimated Time:** 10–14 giờ · **Risk:** Medium

---

### 📋 TASK 3.9 – 3.12: Chạy thông 8×5 seeds, Ablation tiền xử lý & Reproduction Report

**Actions:**
1. **Task 3.9 (`scripts/sanity_check.py`):** Xác minh đủ 40 thư mục kết quả trên `val` (8 cấu hình × 5 seeds), đủ 4 file theo contract, 0 giá trị `NaN`/ngoài đoạn `[0, 1]`, `runs/test_access.log` vẫn **trống** (chưa chạm tập `test`).
2. **Task 3.10 (Ablation tiền xử lý — theo yêu cầu phản biện ĐVCM):** So sánh `Drain baseline chung` vs `tối ưu riêng` của từng phương pháp trên tập `val` (định lượng ΔF1, ΔRecall, ΔLatency); chốt lựa chọn cấu hình cho benchmark chính.
3. **Task 3.11 (Đối chiếu bài báo gốc):** Chạy kiểm chứng theo **giao thức gốc của từng bài báo** (tách riêng khỏi unified splits) để xác nhận tái lập đúng mã nguồn gốc (chấp nhận sai lệch ±5% F1 do khác phần cứng/phiên bản LLM).
4. **Task 3.12:** Viết `experiments/reproduction_report.md` (tóm tắt mọi bản patch, bảng so sánh bài gốc, kết quả ablation tiền xử lý, so sánh sơ bộ Mistral-7B vs GPT-4o-mini trên `val`).
5. **Đóng băng cấu hình:** tạo git tag `freeze-v1` trước khi được phép mở khóa tập `test` ở T4.

**Output:** `scripts/sanity_check.py`, `experiments/ablation_preprocessing.md`, `experiments/reproduction_vs_paper.csv`, `experiments/reproduction_report.md`, git tag `freeze-v1`.

**Gate T3:** 40/40 run trên `val` pass `sanity_check.py`; `lograg_kb_audit.json` = PASS; `runs/test_access.log` = 0 truy cập; đã gắn tag `freeze-v1`.

---

## 6. GIAI ĐOẠN 4 (T4 — 04/2027): BENCHMARK CHÍNH (RQ1 + RQ2 + RQ3)

### 📋 TASK 4.1 – 4.4: RQ1 — Hiệu quả phát hiện trên tập Test

**Input:** Code đã đóng băng tại tag `freeze-v1`, cấu hình tốt nhất từ `val`, `data/splits/{hdfs,bgl}_split.npz`.

**Actions:**
1. **Task 4.1:** Chạy chính thức **8 cấu hình × 5 seeds (`42, 43, 44, 45, 46`) = 40 lần chạy** trên tập `test` (với LogRAG, dựng lại KB từ `train + val` theo D7). Chia lịch chạy theo tuần để nằm trong quota ~30 giờ GPU/tuần của Kaggle.
2. **Task 4.2–4.3 (`scripts/aggregate_rq1.py`):**
   - Gom toàn bộ `runs/*/test/seed*/metrics.json` thành `results/rq1_runs.csv` (40 dòng + các bộ phân loại phụ của LightAD).
   - Tính `mean`, `std` (`ddof=1`), và **khoảng tin cậy 95%** theo phân phối Student-$t$ ($t_{0.975, df=4} = 2.776$, $\text{CI} = \bar{x} \pm t \cdot s / \sqrt{5}$) cho 5 chỉ số: Precision, Recall, F1, PR-AUC, FPR.
   - Xuất `results/rq1_summary.csv` và bảng LaTeX `thesis/tables/tab_rq1.tex`.
3. **Task 4.4 (`scripts/stats_tests.py`):**
   - Dùng `scipy.stats.mannwhitneyu(x, y, alternative="two-sided")` (khớp đúng đề cương S01) cho mọi cặp cấu hình trên cùng dataset (6 cặp/dataset cho F1 và Latency).
   - Tính kích thước hiệu ứng phi tham số **Vargha–Delaney $A_{12}$** và áp dụng **hiệu chỉnh Holm–Bonferroni** (`statsmodels.stats.multitest.multipletests(..., method="holm")`) để tránh tăng sai lầm loại I khi so sánh nhiều cặp.
   - *(Ghi chú lý thuyết cho Chương 4: với $n_1 = n_2 = 5$, p-value hai phía nhỏ nhất có thể của Mann-Whitney U là $2 / \binom{10}{5} = 0.00794$, đủ để phát hiện khác biệt ở mức $\alpha = 0.05$ khi hai tập không chồng lấn.)*

**Output:** `results/rq1_runs.csv`, `results/rq1_summary.csv`, `results/stats_rq1.csv`, `thesis/tables/tab_rq1.tex`.

**Acceptance Criteria:**
- [ ] Đủ 40/40 lần chạy test, mỗi lần có đủ 4 file theo contract
- [ ] Bảng RQ1 đầy đủ 5 chỉ số với mean ± std và CI 95%
- [ ] Kiểm định Mann-Whitney U + Holm + A12 hoàn tất

**Estimated Time:** 12–16 giờ máy + 4 giờ phân tích · **Risk:** Medium (quota GPU Kaggle)

---

### 📋 TASK 4.5 – 4.9: RQ2 — Chi phí tính toán & So sánh Mistral-7B vs GPT-4o-mini

**Input:** Mô hình đã huấn luyện và `cost.json` / `retrieval_log.jsonl` từ 40 lần chạy Task 4.1; `common/profiler.py`.

**Actions:**
1. **Task 4.5 (Thời gian huấn luyện):** Tổng hợp `train_time_sec` (wall-clock, mean ± std qua 5 seeds). Với LogFormer tách rõ `pretrain_time_sec` và `adapter_tune_time_sec`; với LogRAG tách rõ `deepsvdd_train_sec` và `kb_build_sec`.
2. **Task 4.6 (Độ trễ suy luận & Throughput):**
   - Đo độ trễ đơn mẫu (`batch_size=1`): chạy **10 mẫu warmup** rồi đo **100 mẫu tiếp theo** cố định (cùng 100 `unit_id` cho mọi phương pháp), báo cáo `mean`, `std`, **P95** (ms/mẫu). Với LogRAG, tách rõ 2 trường hợp: mẫu không bị DeepSVDD gắn cờ (chỉ qua SVDD) vs mẫu bị gắn cờ (SVDD + Retrieval + LLM) và tính trung bình có trọng số theo tỷ lệ gắn cờ thực tế.
   - Đo `throughput` (samples/sec) khi suy luận theo lô trên toàn bộ tập `test`.
3. **Task 4.7 (Bộ nhớ đỉnh):** Tổng hợp `peak_vram_mb` (NVML) và `peak_ram_mb` (psutil), polling **0,1s**, lấy **max qua 5 lần chạy** (đúng S01).
4. **Task 4.8 (Chi phí API GPT-4o-mini):** Viết `scripts/aggregate_rq2.py` tổng hợp từ `retrieval_log.jsonl`: tổng `prompt_tokens`, tổng `completion_tokens`, số lần gọi API, độ trễ API trung bình/P95, tổng chi phí USD và chi phí USD / 1.000 mẫu test (ghi rõ đơn giá và ngày lấy giá từ `env/pricing.json`).
5. **Task 4.9 (Bảng so sánh Mistral-7B local vs GPT-4o-mini API):** Lập `results/mistral_vs_gpt.csv` và `thesis/tables/tab_mistral_vs_gpt.tex` so sánh trực tiếp 2 backbone trên cả HDFS_v1 & BGL về F1, Precision, Recall, Latency P95, Peak VRAM, Chi phí USD, kèm p-value Mann-Whitney U.

**Output:** `results/rq2_cost.csv`, `results/rq2_api_cost.csv`, `results/mistral_vs_gpt.csv`, `thesis/tables/tab_rq2.tex`, `thesis/tables/tab_mistral_vs_gpt.tex`.

**Acceptance Criteria:**
- [ ] Mọi chỉ số thời gian/độ trễ có mean ± std (5 runs) và P95 từ giao thức warmup 10 + 100 mẫu
- [ ] Bộ nhớ đỉnh đo bằng NVML + psutil polling 0,1s (max qua 5 runs)
- [ ] Chi phí API GPT-4o-mini tính chính xác từ `usage` thực tế (không dùng giá GPT-3.5)

**Estimated Time:** 8–10 giờ · **Risk:** Low

---

### 📋 TASK 4.10 – 4.12: RQ3 — Đánh đổi hiệu năng–chi phí (Pareto & Efficiency Ratio)

**Input:** `results/rq1_summary.csv`, `results/rq2_cost.csv`, `results/rq2_api_cost.csv`.

**Actions:**
Viết `scripts/analyze_rq3.py` thực hiện:
1. **Biên Pareto (Pareto frontier):** tính riêng cho từng dataset (không trộn HDFS và BGL vào chung một đường biên) trên 3 mặt phẳng:
   - `F1 vs Latency P95 (ms, trục log)` (có thanh sai số ±std trên cả hai trục)
   - `F1 vs Peak Memory (VRAM + RAM, GB)`
   - `F1 vs Cost (USD / 10K mẫu test — gồm chi phí API cho GPT-4o-mini và chi phí quy đổi giờ GPU cho các phương pháp local)`
2. **Efficiency Ratio** kèm khoảng tin cậy 95% (tính theo từng seed rồi lấy mean ± CI95):
   - `F1 / latency_p95_sec`
   - `F1 / peak_memory_gb`
   - `F1 / (cost_usd + eps)` (ghi rõ đơn vị và quy ước cho trường hợp local API cost = 0)
3. Viết nháp phân tích kết quả RQ1–RQ3 trong `analysis/rq1_rq3_report.md`.

**Output:** `results/rq3_efficiency.csv`, `thesis/figures/rq3_pareto_latency.pdf`, `thesis/figures/rq3_pareto_memory.pdf`, `thesis/figures/rq3_pareto_cost.pdf`, `analysis/rq1_rq3_report.md`.

**Acceptance Criteria:**
- [ ] Biên Pareto tính riêng theo từng dataset, có thanh sai số (error bars)
- [ ] Có đủ 3 efficiency ratio + CI 95% khớp mục 4 & 5 đề cương S01
- [ ] Hình xuất vector PDF cỡ chữ đọc rõ khi in trên giấy A4

**Estimated Time:** 6–8 giờ · **Risk:** Low

---

### 📋 TASK 5.1* – 5.2* (kéo sớm sang cuối T4): Phân tích điểm yếu LogRAG & Dựng Ma trận Co-occurrence

> Kéo 2 task không cần GPU nặng này sang tuần 4 của T4 để giảm tải cho T5.

**Task 5.1* (`scripts/analyze_lograg_weakness.py`):**
- Input: `runs/lograg/{hdfs,bgl}/*/test/seed42/retrieval_log.jsonl`, `data/splits/*_split.npz`.
- Tính tỷ lệ trường hợp retrieval nhiễu (các mẫu truy xuất đến từ template không có quan hệ đồng xuất hiện với ngữ cảnh query), độ đa dạng template truy xuất, độ dài token trung bình của context, và mối tương quan giữa nhiễu retrieval với FP/FN của LLM.
- Tính thêm `Precision@K` trên diagnostic labeled index (D10) để làm điểm gốc (baseline) trước khi cải tiến.
- Output: `analysis/lograg_weakness.md`, `analysis/lograg_retrieval_stats.csv`.

**Task 5.2* (`lograg_tg/cooccurrence.py`):**
- Input: `data/splits/{hdfs,bgl}_split.npz` (chỉ đọc `train_seqs` khi đánh giá `val`; đọc `train_seqs + val_seqs` khi đánh giá `test` — **tuyệt đối không đọc `test_seqs`**).
- Dựng ma trận thưa đối xứng `scipy.sparse.csr_matrix` kích thước $V \times V$ đếm số block/cửa sổ mà cặp template $(i, j)$ cùng xuất hiện (chỉ xét các cặp $i \neq j$ rồi đặt đường chéo = tần suất xuất hiện của $i$); tính thêm ma trận chuẩn hóa **PPMI** (Positive Pointwise Mutual Information) để xếp hạng template đồng xuất hiện không bị thiên lệch bởi các template quá phổ biến.
- Lưu `models/lograg_tg/{hdfs,bgl}_cooc_{train,trainval}.npz` + `*_stats.json`.
- Acceptance Criteria: ma trận đối xứng (`(M - M.T).nnz == 0`), không dùng dữ liệu `test`, unit test `tests/test_cooccurrence.py` pass.

**Estimated Time:** 5–6 giờ · **Risk:** Low

---

## 7. GIAI ĐOẠN 5 (T5 — 05/2027): ĐỀ XUẤT LogRAG-TG (ND4) & PHÂN TÍCH SÂU (RQ4)

### 📋 TASK 5.3: Cài đặt Template-Guided Retrieval (`lograg_tg/`)

**Input:** `lograg_tg/cooccurrence.py`, `models/lograg_tg/*_cooc_*.npz`, `runners/run_lograg.py`.

**Actions:**
Viết `lograg_tg/template_filter.py` và `runners/run_lograg_tg.py` theo thiết kế **D9**:
1. Lớp `TemplateGuidedFilter(cooc_npz, top_k_templates, min_cooc=1, score_mode="ppmi")`:
   - `get_allowed_templates(query_tid, context_tids)`:
     - Nếu `query_tid` đã xuất hiện trong ma trận co-occurrence: chọn `{query_tid}` hợp với Top-$K_T$ template có điểm PPMI cao nhất với `query_tid`.
     - Nếu `query_tid` là **unseen template**: tổng hợp điểm PPMI từ các template đã biết trong `context_tids` (các template cùng block HDFS hoặc cùng cửa sổ 20s BGL), chọn Top-$K_T$ template đồng xuất hiện liên quan nhất.
     - Fallback sang toàn bộ KB nếu cả `query_tid` và `context_tids` đều chưa từng thấy (ghi cờ `fallback=True` vào log để thống kê tỷ lệ fallback).
   - `filter_kb_indices(allowed_tids, kb_tids)`: trả về chỉ số con trong KB và ghi `search_space_reduction = 1 - len(filtered)/len(kb)`.
2. Hỗ trợ 3 chế độ cho ablation:
   - `pure_semantic`: LogRAG gốc (không lọc).
   - `pure_template`: chỉ lấy top-K template có điểm co-occurrence/PPMI cao nhất (không dùng cosine embedding).
   - `hybrid` (**LogRAG-TG đề xuất**): lọc ứng viên bằng `TemplateGuidedFilter` rồi chọn top-K bằng cosine similarity trên tập đã lọc.
3. Chọn siêu tham số `top_k_templates` (ví dụ `{10, 20, 30, 50}`) trên tập **`val`** trước khi chạy trên `test`.
4. Unit test `tests/test_template_filter.py` kiểm tra cả 3 nhánh: template đã thấy, template chưa thấy (unseen dùng ngữ cảnh), và fallback.

**Output:** `lograg_tg/template_filter.py`, `runners/run_lograg_tg.py`, `tests/test_template_filter.py`.

**Acceptance Criteria:**
- [ ] Unit tests pass cho cả 3 nhánh xử lý (seen / unseen-with-context / fallback)
- [ ] Chọn `top_k_templates` hoàn toàn trên `val`
- [ ] Ghi `search_space_before`, `search_space_after`, `fallback` vào `retrieval_log.jsonl`

**Estimated Time:** 5–7 giờ · **Risk:** Low

---

### 📋 TASK 5.4 – 5.7: Thử nghiệm LogRAG-TG, Ablation & Kiểm định giả thuyết

**Input:** `runners/run_lograg_tg.py`, `data/splits/{hdfs,bgl}_split.npz`, kết quả LogRAG gốc từ T4.

**Actions:**
1. **Task 5.4:** Chạy LogRAG-TG (`hybrid`) trên **full HDFS_v1 và BGL** × **2 LLM (Mistral-7B 4-bit, GPT-4o-mini)** × **5 seeds (`42..46`)** = 20 runs trên `test` (tái sử dụng kết quả DeepSVDD của cùng seed từ T4 để so sánh hoàn toàn công bằng — chỉ khác bước retrieval + LLM!).
2. **Task 5.5 (`scripts/compare_lograg_tg.py`):** So sánh trực tiếp LogRAG-TG vs LogRAG gốc trên 5 nhóm chỉ số:
   - F1, Precision, Recall, FPR (mean ± std, CI 95%)
   - Retrieval quality: Contextual Relevance@K + Diagnostic Precision@K (D10)
   - Độ trễ (tách riêng `retrieval_ms` và `llm_ms`, mean & P95)
   - Chi phí API (tổng tokens input/output, USD)
   - Tỷ lệ giảm không gian tìm kiếm (%) & tỷ lệ fallback (%)
3. **Task 5.6 (Ablation 3 biến thể):** Chạy `pure_template` trên full HDFS_v1 & BGL (5 seeds) để lập bảng 3 biến thể (`pure_semantic` vs `pure_template` vs `hybrid`).
4. **Task 5.7 (Kiểm định thống kê & kết luận giả thuyết):** Chạy Mann-Whitney U (α=0,05) + Vargha–Delaney A12 cho chênh lệch F1, Latency và Cost giữa LogRAG-TG và LogRAG gốc; kết luận khách quan 3 giả thuyết H1 (F1 +2–4%), H2 (retrieval latency -20–30%), H3 (API cost -15–25%) theo D12.

**Output:**
- `runs/lograg_tg/{hdfs,bgl}/{mistral,gpt4o_mini}_{hybrid,pure_template}/test/seed{42..46}/`
- `results/lograg_tg_vs_base.csv`, `results/lograg_ablation.csv`, `results/stats_lograg_tg.csv`
- `thesis/tables/tab_lograg_tg.tex`, `thesis/tables/tab_lograg_ablation.tex`

**Acceptance Criteria:**
- [ ] Đủ 20 runs `hybrid` + ablation `pure_template` dùng chung đầu ra DeepSVDD theo từng seed
- [ ] Có đủ 5 nhóm chỉ số và kiểm định Mann-Whitney U + A12
- [ ] Báo cáo trung thực cả trường hợp giả thuyết được ủng hộ hoặc bị bác bỏ kèm phân tích nguyên nhân

**Estimated Time:** 10–14 giờ · **Risk:** Medium

---

### 📋 TASK 5.8 – 5.10: RQ4(a) — Phân tích lỗi FP/FN có cấu trúc

**Input:** `runs/*/test/seed42/predictions.parquet`, `data/parsed/*.parquet`, `data/splits/*_split.npz`.

**Actions:**
1. **Task 5.8 (`scripts/sample_errors_rq4.py`):** Với mỗi trong 3 phương pháp (LightAD đại diện, LogFormer, LogRAG-GPT-4o-mini & LogRAG-Mistral) × 2 dataset, trích ngẫu nhiên cố định `random_state=42` tối đa **50–100 mẫu FP** và **50–100 mẫu FN** (nếu tổng số lỗi < 50 thì lấy toàn bộ) kèm nội dung log thô, chuỗi template, độ dài chuỗi và cờ template chưa thấy trong `train` → xuất `analysis/rq4_samples/<method>_<dataset>_{fp,fn}.csv`.
2. **Task 5.9 (Gán nhãn thủ công có kiểm soát độ tin cậy):**
   - Xây dựng `methodology/rq4_error_codebook.md` định nghĩa rõ các nhóm lỗi loại trừ/đa nhãn:
     1. *Unseen / rare template* (template chưa từng thấy hoặc tần suất < 0,1% trong train)
     2. *Short / truncated sequence* (chuỗi quá ngắn thiếu ngữ cảnh)
     3. *Log parsing error* (Drain tách sai tham số/gộp nhầm template)
     4. *Sequential / order anomaly missed* (mô hình chỉ dùng tần suất hoặc mức dòng bỏ sót lỗi thứ tự)
     5. *Label noise / window boundary artifact* (lỗi thuộc cửa sổ kế cận hoặc nhãn nhiễu)
     6. *LLM hallucination / noisy retrieval* (riêng LogRAG)
   - Gán nhãn thủ công (có hỗ trợ gợi ý sơ bộ bằng script về unseen/length nhưng **phải kiểm duyệt thủ công**, không phụ thuộc hoàn toàn vào rule tự động sơ sài).
   - **Đo độ nhất quán (intra-rater reliability):** chọn ngẫu nhiên 20% mẫu đã gán nhãn, che nhãn cũ và gán lại sau 5–7 ngày → tính **Cohen's κ** (mục tiêu κ ≥ 0,75).
3. **Task 5.10:** Tổng hợp bảng phân bố lỗi FP và FN riêng biệt (`thesis/tables/tab_rq4_errors.tex`) + viết **2–3 case study chi tiết** cho mỗi phương pháp kèm log minh họa (`analysis/rq4_error_report.md`).

**Output:** `methodology/rq4_error_codebook.md`, `analysis/rq4_samples/*.csv`, `analysis/rq4_error_coding.csv`, `analysis/rq4_error_report.md`, `thesis/tables/tab_rq4_errors.tex`.

**Acceptance Criteria:**
- [ ] Trích đủ 50–100 FP và 50–100 FN cho mỗi cấu hình (hoặc 100% nếu tổng lỗi < 50)
- [ ] Có báo cáo Cohen's κ trên 20% mẫu kiểm tra lại
- [ ] ≥6 case study cụ thể (có log/template thực tế và phân tích nguyên nhân gốc)

**Estimated Time:** 12–16 giờ · **Risk:** Low

---

### 📋 TASK 5.11 – 5.12: RQ4(b) — Đánh giá khả năng giải thích

**Input:** Mô hình tốt nhất của 3 phương pháp (seed 42); chọn chung **15–20 mẫu test đại diện** (gồm TP, FP, FN trên HDFS_v1 và BGL) để so sánh trực tiếp cùng một mẫu giữa 3 phương pháp.

**Actions:**
1. **Task 5.11 (`scripts/extract_explanations_rq4.py`):**
   - **LightAD:** đường quyết định (decision path với tên template thực của `DecisionTreeClassifier`), `k` láng giềng gần nhất kèm khoảng cách (KNN), hoặc độ lớn trọng số đầu vào (SLFN).
   - **LogFormer:** gọi `model(x, return_attn=True)` (từ hook đã thêm ở Task 3.7) lấy ma trận attention trung bình qua các head, vẽ heatmap theo **EventTemplate ID** thực tế (`thesis/figures/rq4_logformer_attention.pdf`).
   - **LogRAG & LogRAG-TG:** trích chuỗi `retrieved_templates` + `cosine_scores` + `llm_reason` trực tiếp từ `retrieval_log.jsonl`.
2. **Task 5.12 (Chấm điểm theo Rubric chuẩn hóa):**
   - Định nghĩa rubric thang **1–5** cho 3 tiêu chí: **Actionability** (SRE có dùng để khoanh vùng sự cố được không?), **Clarity** (kỹ sư không chuyên ML có hiểu ngay không?), **Correctness / Faithfulness** (lý do giải thích có khớp với lỗi thực tế trong log không — kiểm tra ảo giác của LLM).
   - Chấm điểm trên cùng bộ 15–20 mẫu cho cả 3 phương pháp (không gắn sao cảm tính như kế hoạch v1!), tổng hợp mean ± std của từng tiêu chí và ví dụ đối chiếu cạnh nhau.

**Output:** `analysis/rq4_explanations/samples_comparison.json`, `thesis/figures/rq4_logformer_attention.pdf`, `analysis/rq4_explainability.md`, `thesis/tables/tab_rq4_explainability.tex`.

**Acceptance Criteria:**
- [ ] Cùng một bộ ≥15 mẫu được trích giải thích từ đủ cả 3 phương pháp
- [ ] Heatmap attention của LogFormer trích từ `nn.MultiheadAttention` thật (không dùng API giả định của HuggingFace)
- [ ] Điểm đánh giá dựa trên rubric 1–5 có giải trình từng mẫu

**Estimated Time:** 8–10 giờ · **Risk:** Low

---

### 📋 TASK 5.13 – 5.16: Cây quyết định, Nháp Chương 4–5 & Họp GVHD

- **Task 5.13 (`analysis/decision_guide.md` + `thesis/figures/fig_decision_tree.pdf`):** Xây dựng cây quyết định / cẩm nang chọn giải pháp LogAD cho SRE dựa trực tiếp trên số liệu thực nghiệm RQ1–RQ4 + ND4 (nhánh theo ràng buộc: chỉ có CPU / yêu cầu latency < 10 ms / cần giải thích ngôn ngữ tự nhiên / ngân sách API / dữ liệu có biến thiên template cao).
- **Task 5.14:** Viết `thesis/chapters/04_results.tex` (15–20 trang — trình bày đầy đủ RQ1, RQ2, Mistral vs GPT, RQ3, RQ4, và kết quả ND4 LogRAG-TG).
- **Task 5.15:** Viết `thesis/chapters/05_discussion.tex` (10–12 trang — trả lời RQ1–RQ4, cẩm nang khuyến nghị, phân tích Threats to Validity theo 4 nhóm ACM SIGSOFT, bài học kinh nghiệm).
- **Task 5.16:** Họp GVHD duyệt Chương 4–5 → `reviews/month5.md`.

**Gate T5:** Mọi con số trong Chương 4 đều có thể truy ngược về `results/*.csv`; có đủ kết quả ND4 + RQ4 + biên bản duyệt Chương 4–5.

---

## 8. GIAI ĐOẠN 6 (T6 — 06/2027): HOÀN THIỆN, ĐÓNG GÓI & BẢO VỆ

### 📋 TASK 6.1 – 6.6: Hoàn thiện toàn văn 6 chương

**Actions:**
1. Rà soát và hoàn thiện Chương 1 (cập nhật kết quả & đóng góp thực tế, bao gồm ND4 LogRAG-TG), Chương 2, Chương 3 (đảm bảo mọi siêu tham số khớp 100% với code chạy thật), Chương 4, Chương 5.
2. Viết Chương 6 (`thesis/chapters/06_conclusion.tex`): tóm tắt kết quả trả lời 4 RQ + ND4, đóng góp chính, hạn chế trung thực, hướng phát triển (cross-system generalization, online/streaming LogAD, kết hợp log–metric–trace).

**Estimated Time:** 20–25 giờ

---

### 📋 TASK 6.7 – 6.12: Rà soát, Phụ lục, Reproducibility Package & Review GVHD

**Actions:**
1. **Task 6.7–6.9:** Rà soát thuật ngữ nhất quán (HDFS_v1, BGL, 5 seeds 42–46, Kaggle 2× T4, GPT-4o-mini, Mistral-7B-Instruct-v0.2, Mann-Whitney U); kiểm tra chéo toàn bộ số hình/bảng/trích dẫn; viết Phụ lục A (thống kê chi tiết datasets), Phụ lục B (siêu tham số & lệnh chạy), Phụ lục C (kết quả 40 runs theo từng seed), Phụ lục D (codebook & ví dụ mẫu lỗi RQ4).
2. **Task 6.10–6.11 (Đóng gói Reproducibility Package — chuẩn Kaggle):**
   - Đóng gói repository công khai gồm: `common/`, `scripts/`, `runners/`, `lograg_tg/`, `notebooks/kaggle/`, `env/`, `results/`, `README.md` hướng dẫn tái lập từng bước trên Kaggle (đúng môi trường thực nghiệm thực tế, thay vì Dockerfile Python 3.8 / RTX 3090 lỗi thời của v1).
   - Quét bảo mật trước khi công khai: đảm bảo **0 API key / HF token** nằm trong git history (`git log -S "sk-"` và `git log -S "hf_"`).
   - **Kiểm định tái lập (Gate T6):** tạo 1 Kaggle notebook sạch từ repository công khai, chạy lại tối thiểu 1 cấu hình trên `test` (ví dụ LightAD-HDFS hoặc LogFormer-BGL seed 42) và xác nhận F1 nằm trong `mean ± 2·std` đã báo cáo trong luận văn.
3. **Task 6.12:** Gửi bản hoàn chỉnh cho GVHD duyệt → `reviews/month6.md`.

**Estimated Time:** 15–20 giờ

---

### 📋 TASK 6.13 – 6.16: Chỉnh sửa sau review, Slide & Luyện tập bảo vệ

**Actions:**
1. **Task 6.13:** Cập nhật toàn bộ góp ý của GVHD, biên dịch bản nộp cuối `thesis/thesis_final.pdf`.
2. **Task 6.14:** Soạn slide bảo vệ (`25–30` slide, ngắn gọn, ưu tiên bảng/biểu đồ Pareto/sơ đồ LogRAG-TG/cây quyết định).
3. **Task 6.15:** Diễn tập bấm giờ **15–20 phút** (tối thiểu 3 lần).
4. **Task 6.16 (`defense_preparation/anticipated_questions.md`):** Chuẩn bị câu trả lời có dẫn chứng số liệu cho các câu hỏi phản biện trọng tâm:
   - Tính công bằng giữa 3 họ mô hình (Drain baseline + ablation tối ưu riêng).
   - Kiểm soát rò rỉ dữ liệu RAG & mở rộng LogRAG sang HDFS_v1.
   - Cơ sở của đơn vị đánh giá (block vs cửa sổ 20s/10s) và cách gộp mức dòng.
   - Độ tin cậy của kiểm định Mann-Whitney U với 5 seeds và mô hình tất định.
   - So sánh chi phí & tính khả thi triển khai giữa Mistral-7B local vs GPT-4o-mini API.
   - Giá trị kỹ thuật và giới hạn thực tế của LogRAG-TG (kể cả phân tích trung thực nếu mức cải thiện nhỏ ở một cấu hình).

**Estimated Time:** 15–20 giờ

---

## 9. TỔNG HỢP CÔNG SỨC & QUY TRÌNH VẬN HÀNH AGENT

### 9.1. Ước lượng công sức theo tháng

| Tháng | Nội dung chính | Giờ người | Giờ máy (Kaggle) | Gate bắt buộc |
|:---:|---|:---:|:---:|---|
| **T1** | ND1: TL + Dữ liệu + Drain + Ch.1–2 | 55–70 | 2–5 | Parse khớp 100% số dòng LogHub; chốt D1–D10 |
| **T2** | ND2: Taxonomy + Môi trường + Smoke test + Ch.3 | 50–65 | 5–10 | Smoke test pass 3/3 repo; `common/` test pass |
| **T3** | ND3(a): Splits + 3 baseline + Ablation + Report | 50–65 | 25–40 | 40 runs `val` pass; 0 rò rỉ; tag `freeze-v1` |
| **T4** | ND3(b): Benchmark RQ1–RQ3 + Prep ND4 | 30–40 | 30–45 | 40 runs `test` pass; Mistral vs GPT; 3 Pareto |
| **T5** | ND4: LogRAG-TG + ND3(c): RQ4 + Ch.4–5 | 55–70 | 20–35 | 20 runs TG + ablation; κ ≥ 0,75; Ch.4–5 nháp |
| **T6** | Hoàn thiện luận văn + Đóng gói + Bảo vệ | 55–70 | 2–5 | Repro gate pass; 0 lộ key; luận văn & slide cuối |
| **Tổng** | **6 tháng (~15–20 giờ/tuần)** | **295–380** | **84–140** | |

### 9.2. Quy trình vận hành cho AI Agent

1. **Trước mỗi task:** đọc Input + các Quyết định D1–D12 liên quan + kiểm tra file đầu vào từ task trước đã tồn tại.
2. **Khi chạy trên Kaggle (phiên 12 giờ):** mọi vòng lặp nhiều seed hoặc gọi LLM phải **checkpoint sau từng seed / từng batch 20 templates** và hỗ trợ `--resume` để tiếp tục nếu hết phiên 12 giờ.
3. **Bảo vệ tập `test`:** tuyệt đối không truyền `--split test` trước khi có git tag `freeze-v1`.
4. **Khi gặp lỗi:** thử gỡ lỗi tối đa 2 lần; nếu vượt quá hoặc phát hiện mâu thuẫn với đề cương S01, dừng lại ghi vào `experiments/deviations_log.md` và báo cho người dùng quyết định.
5. **Sau mỗi task:** kiểm tra toàn bộ Acceptance Criteria, ghi nhật ký:
   ```bash
   echo "$(date -Iseconds) | DONE | TASK X.Y | <tóm tắt>" >> progress.log
   git add <output_files> && git commit -m "Complete TASK X.Y: <mô tả ngắn>"
   ```

---

**Trạng thái:** ✅ Bản v2 hoàn chỉnh — đã đồng bộ 100% với đề cương `S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`, `ke_hoach_thuc_hien.md` và mã nguồn thực tế `LightAD/`, `LogFormer/`, `LogRAG/`.
**Bước đầu tiên để bắt đầu ngay:** thực hiện **TASK 1.0** và **TASK 1.1**.
