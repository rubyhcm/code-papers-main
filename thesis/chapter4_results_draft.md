# CHƯƠNG 4: KẾT QUẢ THỰC NGHIỆM

> **Bản thảo hoàn chỉnh v1.0** — 2026-12-19 (100% số liệu trích xuất tự động từ `thesis/tables/*.csv`, `thesis/figures/*.svg`, `experiments/*.md` và `analysis/rq4_*.md` — **0 `[TBD]`, 0 số liệu ước lượng**)

---

## 4.1. TỔNG QUAN KIỂM TOÁN THỰC NGHIỆM VÀ TOÀN VẸN DỮ LIỆU

Toàn bộ kết quả trình bày trong chương này được tổng hợp tự động bằng [aggregate_baselines.py](../analysis/aggregate_baselines.py), [error_analysis_rq4.py](../analysis/error_analysis_rq4.py) và [evaluate_explanations_auto.py](../analysis/evaluate_explanations_auto.py) từ các tệp chuẩn `common/io_contract.py` (`predictions.parquet`, `metrics.json`, `cost.json`, `meta.json` và `retrieval_log.jsonl`). Trước khi phân tích, hệ thống đã kiểm toán thành công 5 tiêu chí toàn vẹn:

- **Quy mô thực nghiệm chính thức:** **105 runs chính thức 5 seeds** (`[42, 123, 456, 789, 2024]`) gồm **85 runs baseline** (`LightAD` 35, `LogFormer` 20, `LogRAG` 30) và **20 runs đề xuất `LogRAG-TG`**, cộng thêm **3 runs ablation ND4** trên BGL (`seed=42`) — tổng cộng **216 thư mục `val + test` chính thức** (`0` tệp thiếu, `0` giá trị `NaN`), cùng **2 bộ lưu trữ đối chiếu quy mô LLM** (`runs/archive_gpt41_mini/` và `runs/archive_gpt4o_mini/`) phục vụ phân tích độ nhạy 4 LLM backbones.
- **Nhánh API chính:** Do OpenAI đã chính thức ngừng phục vụ `gpt-3.5-turbo-0125` từ ngày 23/10/2026 (`404 NotFoundError`), nhánh API chính sử dụng bản flagship **`gpt-4.1-2025-04-14`** (`\$2.00 / \$8.00` mỗi 1M tokens) và đối chiếu xuyên quy mô với **`gpt-4.1-mini-2025-04-14`** (`\$0.40 / \$1.60`) và **`gpt-4o-mini-2024-07-18`** (`\$0.15 / \$0.60`).
- **Kiểm toán không rò rỉ dữ liệu (D1 & D7):** Cả 4 tệp kiểm toán (`runs/{lograg,lograg_tg}/*_kb_audit_{hdfs,bgl}.json`) xác nhận **`test_line_id_overlap_with_kb = 0`** và **`leakage_free = true`**:
  - **HDFS_v1:** `kb_val = 17`, `kb_test = 17` templates bình thường (`test_template_coverage_in_kb = 68.0%`).
  - **BGL:** `kb_val = 811`, `kb_test = 1,291` templates bình thường (`test_template_coverage_in_kb = 13.46%` — phơi bày mức *template drift* cực mạnh `86.54%` ở tập `test`).
- **Chất lượng đầu ra LLM:** Tỷ lệ JSON hợp lệ đạt **100.0%** trên toàn bộ runs `gpt-4.1`, `gpt-4.1-mini`, `gpt-4o-mini` và `LogRAG (Mistral-7B 4-bit)`, và **97.8%–100.0%** trên `LogRAG-TG (Mistral-7B 4-bit)`.

---

## 4.2. KẾT QUẢ RQ1: HIỆU NĂNG PHÂN LOẠI TRÊN HDFS_V1 VÀ BGL

### 4.2.1. Hiệu năng trên tập dữ liệu HDFS_v1 (`57,507` test blocks, `2.93%` bất thường)

**Bảng 4.1: Hiệu năng phân loại chính thức 5 seeds trên HDFS_v1 (Nguồn: `thesis/tables/table_rq1_accuracy.md`)**

| Phương pháp | Biến thể | Val $F_1$ | Test Precision | Test Recall | **Test $F_1$ (mean ± std)** | 95% CI | PR-AUC | FPR | Tham chiếu gốc |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| **LightAD** | **`dt` (D2 chính)** | **0.9982** | 0.9994 ± 0.0000 | 0.9999 ± 0.0003 | **0.9996 ± 0.0001** | [0.9995, 0.9997] | **0.9999** | 0.0000 | 0.9990 |
| **LightAD** | `knn` | 0.9976 | 0.9988 ± 0.0000 | 0.9994 ± 0.0000 | **0.9991 ± 0.0000** | [0.9991, 0.9991] | 0.9994 | 0.0000 | 0.9988 |
| **LightAD** | `slfn` | 0.9974 | 0.9940 ± 0.0064 | 0.9974 ± 0.0008 | **0.9957 ± 0.0034** | [0.9926, 0.9977] | 0.9973 | 0.0002 | 0.9962 |
| **LogFormer** | `scratch` | 0.9066 | 0.9904 ± 0.0017 | 0.8303 ± 0.0008 | **0.9033 ± 0.0011** | [0.9025, 0.9041] | 0.9159 | 0.0002 | 0.95* *(0.911 SA)* |
| **LogFormer** | **`adapter` (`BGL→HDFS`)** | 0.9037 | 0.9821 ± 0.0057 | 0.8278 ± 0.0013 | **0.8984 ± 0.0018** | [0.8973, 0.9000] | 0.9128 | 0.0005 | 0.98* |
| **LogRAG** | `gpt` (`gpt-4.1`) | 0.3877 | **1.0000 ± 0.0000** | 0.2221 ± 0.0000 | **0.3635 ± 0.0000** | [0.3635, 0.3635] | 0.7946 *(S1)* | 0.0000 | N/A |
| **LogRAG-TG** | `gpt` (`gpt-4.1`) | 0.3877 | **1.0000 ± 0.0000** | 0.2221 ± 0.0000 | **0.3635 ± 0.0000** | [0.3635, 0.3635] | 0.7946 *(S1)* | 0.0000 | Đề xuất (ND4) |
| **LogRAG-TG** | `mistral` (4-bit) | 0.3877 | **1.0000 ± 0.0000** | 0.2221 ± 0.0000 | **0.3635 ± 0.0000** | [0.3635, 0.3635] | 0.7946 *(S1)* | 0.0000 | Đề xuất (ND4) |
| **LogRAG** | `mistral` (4-bit) | 0.3351 | **1.0000 ± 0.0000** | 0.1971 ± 0.0000 | **0.3294 ± 0.0000** | [0.3294, 0.3294] | 0.7946 *(S1)* | 0.0000 | N/A |
| **LogRAG** | `deepsvdd_only` | 0.1127 | 0.0603 ± 0.0285 | 0.8537 ± 0.0818 | **0.1111 ± 0.0499** | [0.0745, 0.1476] | 0.7946 *(S1)* | 0.5327 | N/A |

*(Ghi chú: `*(S1)*` là PR-AUC của Giai đoạn 1 DeepSVDD theo Quyết định D8; `0.911 SA` là mốc Self-Attention không có Log-Attention trong Table 5 của `LogFormer.pdf`.)*

Trên HDFS_v1 (tập dữ liệu ổn định với đúng `29` templates):
1. **LightAD thống trị tuyệt đối:** Cả 3 bộ phân loại cổ điển đều vượt `0.995` $F_1$ và khớp sát Table 2 của bài báo gốc trong biên độ $\pm 0.0006$ (`dt`: **`0.9996`** vs. `0.9990`; `knn`: `0.9991` vs. `0.9988`; `slfn`: `0.9957` vs. `0.9962`), với trung bình chỉ `1.0` FP và `0.2` FN trên `57,507` blocks ở `dt`.
2. **LogFormer đạt độ ổn định cao và khớp sát Table 5 Self-Attention gốc:** `scratch` đạt `0.9033 ± 0.0011` (chỉ lệch `-0.0077` so với `0.911` trong Table 5 `LogFormer.pdf`), còn `adapter` (`BGL → HDFS`) giữ được **99.5%** hiệu năng của `scratch` (`0.8984`) trong khi chỉ cập nhật **2.87%** tham số (`836,098 / 29,175,298`). Precision rất cao (`0.9821–0.9904`), nhưng Recall dừng ở `~0.83` do cắt cụt `window_size = 20` (chứng minh ở Mục 4.6).
3. **LogRAG & LogRAG-TG đạt Precision hoàn hảo `1.0000` (`0` FP) nhưng bị chặn bởi giới hạn cấu trúc đơn-template:** Nhờ Stage-2 RAG, Precision tăng vọt từ `0.0603` (`deepsvdd_only`) lên **`1.0000`** (`0` FP trên `55,823` normal blocks), giúp `gpt-4.1` và `LogRAG-TG (Mistral)` chạm đúng **trần lý thuyết `R = 0.2221` (`374 / 1,684` blocks, $F_1 = 0.3635$)** — vì `77.8%` block bất thường còn lại chỉ gồm các template bình thường.

### 4.2.2. Hiệu năng trên tập dữ liệu BGL (`22,791` test windows 20s/10s, `6.34%` bất thường, `83.5%` unseen drift)

**Bảng 4.2: Hiệu năng phân loại chính thức 5 seeds trên BGL (Nguồn: `thesis/tables/table_rq1_accuracy.md`)**

| Phương pháp | Biến thể | Val $F_1$ | Test Precision | Test Recall | **Test $F_1$ (mean ± std)** | 95% CI | PR-AUC | FPR | Tham chiếu gốc |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| **LightAD** | **`semantics_match` (D2 chính)** | **0.9939** | 0.9661 ± 0.0000 | 0.9668 ± 0.0000 | **0.9665 ± 0.0000** | [0.9665, 0.9665] | **0.9862** | 0.0023 | 0.9802 |
| **LogRAG-TG** | **`mistral` (4-bit, ND4)** | 0.8286 | **0.9164 ± 0.0000** | **0.9246 ± 0.0000** | **0.9205 ± 0.0000** | [0.9205, 0.9205] | 0.4134 *(S1)* | 0.0057 | Đề xuất (ND4) |
| **LogFormer** | `scratch` | 0.9606 | 0.9369 ± 0.0235 | 0.8344 ± 0.0116 | **0.8825 ± 0.0109** | [0.8742, 0.8909] | 0.9240 | 0.0038 | 0.97* *(0.943 SA)* |
| **LogFormer** | **`adapter` (`HDFS→BGL`)** | 0.8742 | 0.9176 ± 0.0274 | 0.7530 ± 0.0271 | **0.8270 ± 0.0247** | [0.8107, 0.8473] | 0.8739 | 0.0046 | 0.97* |
| **LogRAG** | **`mistral` (4-bit)** | **0.9034** | 0.7403 ± 0.0000 | 0.9343 ± 0.0000 | **0.8260 ± 0.0000** | [0.8260, 0.8260] | 0.4134 *(S1)* | 0.0222 | 0.898 (w=200) / 0.668 (0.5h) |
| **LightAD** | `dt` (Drain count) | 0.7735 | 0.9673 ± 0.0067 | 0.3440 ± 0.0040 | **0.5075 ± 0.0050** | [0.5029, 0.5103] | 0.3744 | 0.0008 | N/A |
| **LightAD** | `slfn` (Drain count) | 0.7735 | 0.9377 ± 0.0046 | 0.3346 ± 0.0139 | **0.4930 ± 0.0147** | [0.4813, 0.5048] | 0.4577 | 0.0015 | N/A |
| **LightAD** | `knn` (Drain count) | 0.6335 | 0.9194 ± 0.0000 | 0.2918 ± 0.0000 | **0.4430 ± 0.0000** | [0.4430, 0.4430] | 0.3720 | 0.0017 | N/A |
| **LogRAG** | `gpt` (`gpt-4.1`) | **0.8688** | 0.2219 ± 0.0000 | 0.9668 ± 0.0000 | **0.3609 ± 0.0000** | [0.3609, 0.3609] | 0.4134 *(S1)* | 0.2297 | 0.798 (w=200) / 0.888 (0.5h) |
| **LogRAG-TG** | `gpt` (`gpt-4.1`, ND4) | 0.7944 | 0.2154 ± 0.0000 | 0.9668 ± 0.0000 | **0.3524 ± 0.0000** | [0.3524, 0.3524] | 0.4134 *(S1)* | 0.2385 | Đề xuất (ND4) |
| **LogRAG** | `deepsvdd_only` | 0.1764 | 0.1027 ± 0.0026 | **1.0000 ± 0.0000** | **0.1862 ± 0.0043** | [0.1829, 0.1892] | 0.4134 *(S1)* | 0.5925 | 0.254 |

![Hình 4.1: So sánh Test F1 chính thức (5 seeds) của 3 Baseline và đề xuất LogRAG-TG trên HDFS_v1 và BGL](figures/fig1_f1_comparison_hdfs_bgl.svg)

Trên BGL (có `83.5%` *unseen template drift*), bức tranh xếp hạng thay đổi rõ rệt:
1. **`LightAD (semantics_match)` có giám sát dẫn đầu tuyệt đối (`0.9665`, PR-AUC `0.9862`)** dù đã bóc hoàn toàn header mức độ `FATAL`/`INFO` và tách thời gian `70/15/15` khắt khe hơn bài báo gốc (`0.9802`). Trái lại, 3 biến thể LightAD dùng Drain count-vector sụp mạnh xuống `0.4430–0.5075` (`Recall` rơi còn `0.29–0.34`).
2. **`LogRAG-TG (Mistral 4-bit)` bán giám sát (0 nhãn bất thường) vươn lên vị trí thứ 2 toàn bảng (`0.9205 ± 0.0000`)**, vượt qua cả **`LogFormer scratch` có giám sát (`0.8825`)** lẫn **`LogFormer adapter` (`0.8270`)** và chỉ kém `LightAD semantics_match` có giám sát `0.0460` $F_1$.
3. **Bằng chứng xác thực từ `Val F1` vs. `Test F1` trên BGL:** Trên tập `val` (`70%–85%`, nằm sát `train` tương tự chia `80/20` của các bài báo gốc), cả ba phương pháp đều khớp rất sát số liệu gốc: `LogFormer scratch` đạt **`0.9606`** (gốc `0.97` / SA `0.943`), `LogRAG Mistral` đạt **`0.9034`** (gốc `0.898`), và `LogRAG GPT-4.1` đạt **`0.8688`** (gốc `0.888` ở `0.5h`, vượt `0.798` ở `w=200`). Tuy nhiên khi trượt sang `test` (`85%–100%`, độ phủ KB chỉ còn `13.46%`), `LogRAG GPT-4.1` rơi xuống **`0.3609`** — khớp chính xác mốc `Prompt2` không retrieval (`0.341`) trong Table II của `LogRAG.pdf`!

### 4.2.3. Kiểm định thống kê (Mann-Whitney U + Holm-Bonferroni + Vargha-Delaney $A_{12}$) và Ablation nền tảng

**Bảng 4.3: Kiểm định thống kê các cặp đối chiếu chính thức (Nguồn: `thesis/tables/table_statistical_tests.md`)**

| Nhóm kiểm định | Dataset | Cấu hình A | Cấu hình B | $F_1(A)$ | $F_1(B)$ | $\Delta F_1$ | $p_{\text{raw}}$ | Holm $\alpha$ | Ý nghĩa | $A_{12}$ | Độ lớn |
|---|---|---|---|---:|---:|---:|---:|---:|:---:|---:|---|
| 4 Baselines chính | HDFS | `lightad:dt` | `logformer:adapter` | 0.9996 | 0.8984 | +0.1013 | 0.0097 | 0.0500 | ✅ | 1.00 | large |
| 4 Baselines chính | HDFS | `lightad:dt` | `lograg:gpt` | 0.9996 | 0.3635 | +0.6362 | 0.0056 | 0.0125 | ✅ | 1.00 | large |
| 4 Baselines chính | HDFS | `logformer:adapter` | `lograg:gpt` | 0.8984 | 0.3635 | +0.5349 | 0.0075 | 0.0250 | ✅ | 1.00 | large |
| 4 Baselines chính | HDFS | `lograg:mistral` | `lograg:gpt` | 0.3294 | 0.3635 | -0.0341 | 0.0040 | 0.0083 | ✅ | 0.00 | large |
| 4 Baselines chính | BGL | `lightad:semantics_match` | `logformer:adapter` | 0.9665 | 0.8270 | +0.1394 | 0.0075 | 0.0250 | ✅ | 1.00 | large |
| 4 Baselines chính | BGL | `lightad:semantics_match` | `lograg:mistral` | 0.9665 | 0.8260 | +0.1404 | 0.0040 | 0.0167 | ✅ | 1.00 | large |
| 4 Baselines chính | BGL | **`logformer:adapter`** | **`lograg:mistral`** | **0.8270** | **0.8260** | **+0.0010** | **0.6558** | **0.0500** | **—** | **0.40** | **small** |
| 4 Baselines chính | BGL | `lograg:mistral` | `lograg:gpt` | 0.8260 | 0.3609 | +0.4651 | 0.0040 | 0.0125 | ✅ | 1.00 | large |
| **ND4 vs Baselines** | **BGL** | **`lograg_tg:mistral`** | **`lograg:mistral`** | **0.9205** | **0.8260** | **+0.0944** | **0.0040** | **0.0100** | **✅** | **1.00** | **large** |
| **ND4 vs Baselines** | **BGL** | **`lograg_tg:mistral`** | **`logformer:scratch`** | **0.9205** | **0.8825** | **+0.0380** | **0.0075** | **0.0250** | **✅** | **1.00** | **large** |
| **ND4 vs Baselines** | **BGL** | **`lograg_tg:mistral`** | **`logformer:adapter`** | **0.9205** | **0.8270** | **+0.0934** | **0.0075** | **0.0500** | **✅** | **1.00** | **large** |
| **ND4 vs Baselines** | **HDFS** | **`lograg_tg:mistral`** | **`lograg:mistral`** | **0.3635** | **0.3294** | **+0.0341** | **0.0040** | **0.0167** | **✅** | **1.00** | **large** |

**Bảng 4.4: Kiểm định 11/11 Ablation nền tảng — tất cả đều có ý nghĩa thống kê sau Holm ($A_{12} = 1.00$, *large*)**

| Nhóm Ablation | Dataset | Cấu hình A | Cấu hình B | $\Delta F_1$ | $p_{\text{raw}}$ | Ý nghĩa |
|---|---|---|---|---:|---:|:---:|
| Tiền xử lý Drain vs Parsing-free | BGL | `lightad:semantics_match` (0.9665) | `lightad:dt` (0.5075) | **+0.4590** | 0.0073 | ✅ |
| Tiền xử lý Drain vs Sentence-BERT | BGL | `logformer:scratch` (0.8825) | `lightad:dt` (0.5075) | **+0.3750** | 0.0119 | ✅ |
| Chuyển giao (`BGL → HDFS`) | HDFS | `logformer:scratch` (0.9033) | `logformer:adapter` (0.8984) | +0.0049 | 0.0119 | ✅ |
| Chuyển giao âm (`HDFS → BGL`) | BGL | `logformer:scratch` (0.8825) | `logformer:adapter` (0.8270) | **+0.0555** | 0.0079 | ✅ |
| Hậu kiểm Stage-2 RAG (Mistral) | BGL | `lograg:mistral` (0.8260) | `lograg:deepsvdd_only` (0.1862) | **+0.6399** | 0.0073 | ✅ |
| Hậu kiểm Stage-2 RAG (GPT-4.1) | BGL | `lograg:gpt` (0.3609) | `lograg:deepsvdd_only` (0.1862) | **+0.1747** | 0.0073 | ✅ |
| Hậu kiểm Stage-2 RAG (GPT-4.1) | HDFS | `lograg:gpt` (0.3635) | `lograg:deepsvdd_only` (0.1111) | **+0.2523** | 0.0067 | ✅ |
| Hậu kiểm Stage-2 RAG (Mistral) | HDFS | `lograg:mistral` (0.3294) | `lograg:deepsvdd_only` (0.1111) | **+0.2182** | 0.0067 | ✅ |

![Hình 4.2: Phân tích Ablation (A) Drain Drift trên BGL, (B) Transfer Learning của LogFormer, và (C) Tiến triển DeepSVDD → LogRAG → LogRAG-TG](figures/fig2_ablation_drift_transfer_rag.svg)

---

## 4.3. KẾT QUẢ RQ2: HIỆU NĂNG TÍNH TOÁN, ĐỘ TRỄ VÀ TÀI NGUYÊN PHẦN CỨNG

**Bảng 4.5: Tổng hợp thời gian, thông lượng, độ trễ và tài nguyên phần cứng (5 seeds — Nguồn: `thesis/tables/table_rq2_rq3_efficiency_cost.md`)**

| Dataset | Method | Variant | Test $F_1$ | Train (s) | Infer (s) | Throughput (u/s) | Latency mean (ms) | Peak VRAM (MB) | Peak RAM (MB) | API Calls (val+test) | API Cost (USD) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **HDFS** | lightad | `dt` | 0.9996 | **1.17** | 0.58 | 99,721.9 | **0.30** | **0.0** | **1,023.7** | 0 | \$0.0000 |
| **HDFS** | lightad | `knn` | 0.9991 | 5.60 | 0.60 | 96,677.1 | 1.69 | 0.0 | 1,113.0 | 0 | \$0.0000 |
| **HDFS** | lightad | `slfn` | 0.9957 | 23.31 | 0.58 | 99,760.3 | 0.37 | 0.0 | 1,024.7 | 0 | \$0.0000 |
| **HDFS** | logformer | `scratch` | 0.9033 | 2,247.63 | 6.04 | 9,527.9 | 1.99 | 1,409.6 | 3,055.3 | 0 | \$0.0000 |
| **HDFS** | logformer | `adapter` | 0.8984 | 1,851.84 | 6.57 | 8,754.6 | 2.81 | 1,514.4 | 3,154.0 | 0 | \$0.0000 |
| **HDFS** | lograg | `gpt` (`gpt-4.1`) | 0.3635 | 269.78 | 0.22 | 257,208.4 | — *(cache)* | 894.6 | 2,396.4 | 21 | \$0.0281 |
| **HDFS** | lograg_tg | `gpt` (`gpt-4.1`) | 0.3635 | 272.72 | 1.47 | 76,209.0 | 284.20 | 765.8 | 2,530.6 | 24 | \$0.0342 |
| **HDFS** | lograg_tg | `mistral` | 0.3635 | 267.27 | 7.78 | 76,178.5 | 2,392.72 | 2,520.4 | 2,989.8 | 24 | \$0.0000 |
| **HDFS** | lograg | `mistral` | 0.3294 | 275.22 | 0.26 | 223,519.0 | — *(cache)* | 2,649.7 | 2,802.1 | 21 | \$0.0000 |
| **BGL** | lightad | **`semantics_match`** | **0.9665** | **0.04** | **0.24** | **96,384.6** | **0.03** | **0.0** | **1,260.7** | 0 | **\$0.0000** |
| **BGL** | lograg_tg | **`mistral`** | **0.9205** | 93.25 | 702.15 | 687.5 | 8,545.64 | **2,258.4** | 3,445.8 | 547 | **\$0.0000** |
| **BGL** | logformer | `scratch` | 0.8825 | 163.14 | 2.34 | 9,753.6 | 1.95 | 1,414.1 | 2,659.1 | 0 | \$0.0000 |
| **BGL** | logformer | `adapter` | 0.8270 | 1,859.16 | 2.56 | 8,909.1 | 2.82 | 1,413.3 | 3,146.4 | 0 | \$0.0000 |
| **BGL** | lograg | `mistral` | 0.8260 | 97.01 | 586.77 | 2,254.4 | 2,081.96 | 2,425.6 | 3,238.1 | 476 | \$0.0000 |
| **BGL** | lightad | `dt` | 0.5075 | 7.13 | 7.31 | 3,117.0 | 0.31 | 0.0 | 1,606.7 | 0 | \$0.0000 |
| **BGL** | lograg | `gpt` (`gpt-4.1`) | 0.3609 | 95.05 | 88.81 | 2,743.9 | 295.56 | 569.7 | 2,739.5 | 476 | \$0.7390 |
| **BGL** | lograg_tg | `gpt` (`gpt-4.1`) | 0.3524 | 96.64 | 111.33 | 990.8 | 1,042.01 | 442.4 | 2,973.2 | 530 | \$0.8487 |

**Ba phát hiện chính cho RQ2:**
1. **Chênh lệch tốc độ hàng nghìn lần giữa 3 thế hệ:** `LightAD` chạy thuần CPU (`0 MB VRAM`, `1.0–1.3 GB RAM`) đạt độ trễ đơn mẫu **`0.03–0.30 ms`** và thông lượng **~100,000 đơn vị/giây** (`semantics_match` vector hóa CSR huấn luyện trong `0.044s` — nhanh hơn ~93× so với mã nguồn gốc). `LogFormer` đạt độ trễ **`1.95–2.82 ms`** với **`1.41–1.51 GB VRAM`** (và `adapter` rút ngắn `-17.6%` thời gian huấn luyện trên HDFS so với `scratch`: `1,852s` vs. `2,248s`).
2. **Hiệu quả nén bộ nhớ 4-bit NF4 trên LLM cục bộ:** `Mistral-7B-Instruct-v0.2` lượng tử hóa 4-bit kết hợp bảng cache embedding chỉ tiêu thụ đỉnh **`2.26–2.65 GB VRAM`** (chạy thoải mái trên 1× GPU phổ thông T4 16 GB).
3. **Đánh đổi độ trễ ở tầng LLM:** Mỗi template mới chưa có trong cache cần `~0.30–1.04 s` (API `gpt-4.1`) hoặc `~2.08–8.55 s` (`Mistral-7B 4-bit` local), nhưng nhờ cơ chế **gọi 1 lần mỗi template duy nhất + disk cache**, các hạt giống sau và các dòng lặp lại xử lý ở tốc độ hàng nghìn cửa sổ/giây.

---

## 4.4. KẾT QUẢ RQ3: CHI PHÍ API THỰC TẾ, BIÊN PARETO VÀ ĐỘ NHẠY XUYÊN 4 LLM BACKBONE

### 4.4.1. Chi phí API thực tế và biên đánh đổi Pareto

Nhờ thiết kế hậu kiểm theo từng `EventTemplate` duy nhất và dùng chung disk cache qua 5 seeds, tổng số lời gọi API cho toàn bộ 20 runs `val + test` (HDFS + BGL) chỉ là **`497` calls** (baseline `LogRAG`) và **`554` calls** (`LogRAG-TG` chính):
- **Baseline `LogRAG (gpt-4.1-2025-04-14)`:** tổng chi phí **`\$0.7671`** (`\$0.7390` BGL + `\$0.0281` HDFS).
- **Đề xuất `LogRAG-TG (gpt-4.1-2025-04-14)`:** tổng chi phí chính **`\$0.8829`** (`\$0.8487` BGL + `\$0.0342` HDFS), cộng `\$1.2734` cho 3 nhánh ablation trên BGL.
- **Nhánh cục bộ (`LightAD`, `LogFormer`, `LogRAG/LogRAG-TG Mistral-7B 4-bit`):** **`\$0.0000`** chi phí API.

![Hình 4.3: Biên Pareto trên BGL (Test F1 vs. Thời gian suy luận và Peak GPU VRAM)](figures/fig3_pareto_f1_vs_latency_vram.svg)

Hình 4.3 minh họa **biên Pareto** trên BGL:
- **Trong chế độ có giám sát:** `LightAD (semantics_match)` nằm ở góc tối ưu tuyệt đối (F1 cao nhất `0.9665`, suy luận nhanh nhất `0.24s`, `0 MB VRAM`, `\$0`).
- **Trong chế độ bán giám sát (viền đen đậm — 0 nhãn bất thường):** **`LogRAG-TG (Mistral-7B 4-bit)` thống trị hoàn toàn biên Pareto** (`F1 = 0.9205`, `2.26 GB VRAM`, `\$0 API`), vượt xa cả `LogRAG` gốc lẫn `LogRAG-TG (GPT-4.1)` (`0.3524`).

### 4.4.2. Phân tích độ nhạy xuyên 4 quy mô và thế hệ LLM Backbone

**Bảng 4.6: Đối chiếu độ nhạy xuyên 4 LLM Backbones trên cùng pipeline & KB sạch rò rỉ (5 seeds — Nguồn: `thesis/tables/table_llm_scale_sensitivity.md`)**

| Dataset | Method | LLM Backbone | Đơn giá (1M in/out) | Val $F_1$ | Test P | Test R | **Test $F_1$ (mean ± std)** | Valid JSON | Tổng chi phí (val+test) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| **BGL** | `lograg` | **`Mistral-7B-Instruct-v0.2 (4-bit)`** | `\$0.00` | **0.9034** | 0.7403 | 0.9343 | **0.8260 ± 0.0000** | 100.0% | **\$0.0000** |
| **BGL** | `lograg` | `gpt-4.1-2025-04-14` (full) | `\$2.00 / \$8.00` | **0.8688** | 0.2219 | 0.9668 | **0.3609 ± 0.0000** | 100.0% | \$0.7390 |
| **BGL** | `lograg` | `gpt-4o-mini-2024-07-18` *(lưu trữ)* | `\$0.15 / \$0.60` | 0.7522 | 0.2114 | 0.9668 | **0.3469 ± 0.0097** | 100.0% | \$0.0530 |
| **BGL** | `lograg` | `gpt-4.1-mini-2025-04-14` *(lưu trữ)* | `\$0.40 / \$1.60` | 0.7432 | 0.1969 | 0.9654 | **0.3270 ± 0.0003** | 100.0% | \$0.1441 |
| **BGL** | **`lograg_tg`** | **`Mistral-7B-Instruct-v0.2 (4-bit)`** | `\$0.00` | 0.8286 | **0.9164** | **0.9246** | **0.9205 ± 0.0000** | 97.8% | **\$0.0000** |
| **BGL** | `lograg_tg` | `gpt-4.1-2025-04-14` (full) | `\$2.00 / \$8.00` | 0.7944 | 0.2154 | 0.9668 | **0.3524 ± 0.0000** | 100.0% | \$0.8487 |
| **BGL** | `lograg_tg` | `gpt-4.1-mini-2025-04-14` *(lưu trữ)* | `\$0.40 / \$1.60` | **0.8272** | 0.1954 | 0.9654 | **0.3250 ± 0.0003** | 100.0% | \$0.1646 |
| **BGL** | `lograg_tg` | `gpt-4o-mini-2024-07-18` *(Hard v1)* | `\$0.15 / \$0.60` | 0.5388 | 0.1324 | 0.9793 | **0.2332 ± 0.0042** | 100.0% | \$0.0625 |
| **HDFS** | `lograg` | `gpt-4.1-2025-04-14` (full) | `\$2.00 / \$8.00` | 0.3877 | **1.0000** | 0.2221 | **0.3635 ± 0.0000** | 100.0% | \$0.0281 |
| **HDFS** | `lograg` | `gpt-4o-mini-2024-07-18` *(lưu trữ)* | `\$0.15 / \$0.60` | 0.3877 | **1.0000** | 0.2221 | **0.3635 ± 0.0000** | 100.0% | \$0.0020 |
| **HDFS** | `lograg` | `Mistral-7B-Instruct-v0.2 (4-bit)` | `\$0.00` | 0.3351 | **1.0000** | 0.1971 | **0.3294 ± 0.0000** | 100.0% | \$0.0000 |
| **HDFS** | `lograg` | `gpt-4.1-mini-2025-04-14` *(lưu trữ)* | `\$0.40 / \$1.60` | 0.3216 | 0.8058 | 0.3392 | **0.3020 ± 0.1375** | 100.0% | \$0.0054 |
| **HDFS** | **`lograg_tg`** | `gpt-4.1-mini-2025-04-14` *(lưu trữ)* | `\$0.40 / \$1.60` | **0.5655** | 0.8254 | **0.4240** | **0.5602 ± 0.0000** | 100.0% | \$0.0065 |
| **HDFS** | **`lograg_tg`** | **`Mistral-7B-Instruct-v0.2 (4-bit)`** | `\$0.00` | 0.3877 | **1.0000** | 0.2221 | **0.3635 ± 0.0000** | 100.0% | **\$0.0000** |
| **HDFS** | **`lograg_tg`** | `gpt-4.1-2025-04-14` (full) | `\$2.00 / \$8.00` | 0.3877 | **1.0000** | 0.2221 | **0.3635 ± 0.0000** | 100.0% | \$0.0342 |

**Kết luận thực nghiệm từ Bảng 4.6:** Nâng cấp quy mô OpenAI từ `mini` (`\$0.15–\$0.40`) lên bản **flagship `gpt-4.1` (`\$2.00/\$8.00`, đắt gấp 5×–13×)** giúp tăng mạnh **`BGL Val F1` từ `0.7432 → 0.8688`** (`+0.1256`) và xóa hoàn toàn phương sai trên HDFS (`0.3635 ± 0.0000`, `0` FP), nhưng **không giải quyết được cú sụp trên `BGL Test` (`0.3609`)** do thiên lệch quá bảo thủ khi retrieval rỗng vẫn tồn tại xuyên cả 3 quy mô OpenAI (`93.4%–100.0%`). Trong khi đó, **`Mistral-7B 4-bit` cục bộ (\$0 API)** ổn định vượt trội trên `BGL Test`.

---

## 4.5. KẾT QUẢ ND4: ĐÁNH GIÁ CẢI TIẾN ĐỀ XUẤT `LOGRAG-TG` VÀ ABLATION

### 4.5.1. So sánh có kiểm soát tuyệt đối `LogRAG-TG` vs. `LogRAG` gốc & Chỉ số truy xuất D10

**Bảng 4.7: Hiệu năng `LogRAG-TG` (ND4) đối chiếu Baseline `LogRAG` và các chỉ số D10 (Nguồn: `thesis/tables/table_nd4_lograg_tg.md`)**

| Dataset | Variant (Seeds) | Base Val → TG Val | Base Test → **TG Test $F_1$** | **$\Delta$ Test $F_1$** | Test P / R | Giảm KB | Empty % | CtxRel@5 | DiagP@5 (TG/Flat) | VRAM (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **BGL** | **`mistral` (5)** | 0.9034 → 0.8286 | 0.8260 → **0.9205 ± 0.0000** | **+0.0944** ✅ | **0.9164 / 0.9246** | **85.3%** | **6.8%** *(↓66%)* | **0.8986** | 0.907 / 0.918 | **2,258** |
| **BGL** | **`gpt` (`gpt-4.1`, 5)** | 0.8688 → 0.7944 | 0.3609 → **0.3524 ± 0.0000** | -0.0086 | 0.2154 / 0.9668 | **84.7%** | **6.8%** *(↓66%)* | **0.8747** | 0.908 / 0.918 | **442** |
| **HDFS** | **`mistral` (5)** | 0.3351 → 0.3877 | 0.3294 → **0.3635 ± 0.0000** | **+0.0341** ✅ | **1.0000 / 0.2221** | **48.5%** | **0.0%** | **1.0000** | 0.545 / 0.745 | **2,520** |
| **HDFS** | **`gpt` (`gpt-4.1`, 5)** | 0.3877 → 0.3877 | 0.3635 → **0.3635 ± 0.0000** | +0.0000 | **1.0000 / 0.2221** | **45.4%** | **0.0%** | **0.9772** | 0.545 / 0.745 | **766** |

### 4.5.2. Nghiên cứu Ablation ND4: Hard PPMI vs. Hybrid Soft PPMI vs. CondProb (BGL, `seed=42`)

**Bảng 4.8: So sánh các thiết kế lọc ứng viên ND4 trên BGL (`gpt-4.1-2025-04-14`, `seed=42`)**

| Biến thể Ablation | Cơ chế lọc ứng viên | $\lambda_{\text{PPMI}}$ | BGL Val $F_1$ | BGL Test $F_1$ | Phục hồi vs. Hard PPMI | Giảm KB | Empty % | CtxRel@5 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| *Baseline LogRAG* | Flat cosine (`> 0.80`) | — | 0.8688 | 0.3609 | — | 0.0% | 20.1% | — |
| `gpt_hard_ppmi` (v1) | Hard PPMI only (`hybrid=None`) | 0.25 | 0.5730 | 0.2387 | *(mốc v1)* | 85.5% | 6.6% | 0.9009 |
| `gpt_ppmi_lam0_hybrid` | Hybrid Soft PPMI (`≥ 0.85`) | 0.00 | 0.7678 | 0.3481 | +0.1948 Val / +0.1094 Test | 85.0% | 9.0% | 0.8529 |
| `gpt_condprob_hybrid` | Hybrid Soft CondProb (`≥ 0.85`) | 0.25 | 0.7678 | 0.3517 | +0.1948 Val / +0.1130 Test | 85.6% | 6.6% | 0.8793 |
| **`gpt` (`Hybrid Soft PPMI` v2)** | **Hybrid Soft PPMI (`≥ 0.85`)** | **0.25** | **0.7944** | **0.3524** | **+0.2214 Val / +0.1137 Test** | **84.7%** | **6.8%** | **0.8747** |

![Hình 4.4: Kết quả đề xuất ND4 (LogRAG-TG) đối chiếu Baseline và Ablation Hard vs. Hybrid Soft PPMI trên BGL](figures/fig4_nd4_lograg_tg_comparison.svg)

**Tổng kết 3 bằng chứng chính của ND4 (`experiments/nd4_ablation.md`):**
1. **Đột phá trên `Mistral-7B 4-bit` (`$0 API`):** Trên BGL, `LogRAG-TG` tăng **`+0.0944` $F_1$** (`0.8260 → 0.9205`, $p=0.0040, A_{12}=1.00$), vượt `LogFormer scratch` có giám sát (`0.8825`) thêm `+0.0380` $F_1$ ($p=0.0075$), vượt flagship `gpt-4.1` (`0.3609`) tới `+0.5596` $F_1$, và vượt mọi mốc BGL trong bài báo `LogRAG.pdf` (`0.898` / `0.888`); trên HDFS tăng **`+0.0341` $F_1$** lên đúng trần `0.3635` ($p=0.0040$).
2. **Đạt vượt mức toàn bộ chỉ tiêu D10:** Cắt giảm **84.7%–85.3%** không gian tìm kiếm KB trên BGL (vượt xa ngưỡng `> 50%`), giảm **66%** tỷ lệ truy xuất rỗng (`20.1% → 6.8%`), đạt `Contextual Relevance@5 = 0.875–0.899` trên BGL (`0.977–1.000` trên HDFS) và giảm peak VRAM Mistral từ `2,426 → 2,258 MB`.
3. **Tính nhất quán của `Hybrid Soft PPMI` (`v2`) qua các thế hệ LLM:** Trên cả `gpt-4.1` (Bảng 4.8) lẫn `gpt-4.1-mini` lưu trữ (`Val 0.5373 → 0.8272`, `Test 0.2304 → 0.3250`), việc hợp nhất tập đồng xuất hiện PPMI với các bản sao ngữ nghĩa $\ge 0.85$ đều phục hồi **`+0.22` đến `+0.29` Val $F_1$** và **`+0.09` đến `+0.11` Test $F_1$** so với Hard PPMI đơn thuần, đồng thời đứng đầu mọi biến thể ablation (`PPMI λ=0.25 > CondProb > PPMI λ=0.0 >> Hard PPMI`).

---

## 4.6. KẾT QUẢ RQ4: PHÂN TÍCH LỖI CÓ CẤU TRÚC VÀ ĐÁNH GIÁ KHẢ NĂNG GIẢI THÍCH TỰ ĐỘNG

### 4.6.1. RQ4(a) — Phân rã định lượng lỗi FP/FN theo 6 mã nguyên nhân (`E1–E6`)

**Bảng 4.9: Phân rã định lượng lỗi FP/FN trên tập `test` (`seed=42`, Nguồn: `thesis/tables/table_rq4_error_taxonomy.md`)**

| Dataset | Mô hình | TP | FP | FN | FP unseen (`E1`) | FN unseen (`E1`) | FN toàn normal (`E2`) | FN dài >20 (`E3`) | Empty Ret (`E5`) | Empty→Anom (`E6`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **HDFS** | LightAD (`dt`) | 1,684 | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | — | — |
| **HDFS** | LogFormer (`scratch`) | 1,399 | 11 | 285 | 0.0% | 0.0% | 99.3% | **99.6%** | — | — |
| **HDFS** | LogFormer (`adapter`) | 1,393 | 26 | 291 | 0.0% | 0.0% | 99.3% | **99.3%** | — | — |
| **HDFS** | LogRAG (`Mistral`) | 332 | 0 | 1,352 | 0.0% | 0.0% | 96.9% | 49.1% | 17.6% | 100.0% |
| **HDFS** | LogRAG (`GPT-4.1`) | 374 | 0 | 1,310 | 0.0% | 0.0% | **100.0%** | 48.2% | 17.6% | 100.0% |
| **HDFS** | LogRAG-TG (`Mistral`/`GPT-4.1`) | 374 | 0 | 1,310 | 0.0% | 0.0% | **100.0%** | 48.2% | **0.0%** | 0.0% |
| **BGL** | LightAD (`semantics_match`) | 1,398 | 49 | 48 | 100.0% | 70.8% | 29.2% | 56.2% | — | — |
| **BGL** | LightAD (`Drain dt`) | 500 | 11 | 946 | 45.5% | **96.8%** | 2.0% | 84.9% | — | — |
| **BGL** | LogFormer (`scratch`) | 1,210 | 128 | 236 | 75.8% | 91.5% | 6.8% | 84.7% | — | — |
| **BGL** | LogFormer (`adapter`) | 1,086 | 118 | 360 | 86.4% | 90.6% | 6.9% | 82.5% | — | — |
| **BGL** | LogRAG (`Mistral`) | 1,351 | 474 | 95 | 100.0% | 45.3% | 47.4% | 64.2% | 20.1% | 59.2% |
| **BGL** | LogRAG (`GPT-4.1`) | 1,398 | 4,903 | 48 | 97.6% | 8.3% | 93.8% | 72.9% | 20.1% | **93.4%** |
| **BGL** | LogRAG-TG (`Mistral`) | 1,337 | **122** | 109 | 92.6% | 48.6% | 21.1% | 63.3% | **6.6%** | 96.0% |
| **BGL** | LogRAG-TG (`GPT-4.1`) | 1,398 | 5,091 | 48 | 97.7% | 8.3% | 93.8% | 72.9% | **6.6%** | **100.0%** |

Bảng 4.9 định lượng chính xác 3 nguyên nhân gốc lớn nhất của toàn bộ benchmark (kèm 8 case studies nguyên văn chi tiết tại [`analysis/rq4_error_report.md`](../analysis/rq4_error_report.md)):
1. **Cắt cụt chuỗi (`E3`) giải thích `99.6%` FN của LogFormer trên HDFS:** `284 / 285` block bị `LogFormer scratch` bỏ sót (ví dụ `blk_8289670816529110089`, dài `29` sự kiện) có độ dài $> 20$, trong đó sự kiện lỗi `<*>Got exception while serving<*>to<*>` xuất hiện ngay ở vị trí thứ 21 bị cắt mất.
2. **Trôi dạt template (`E1`) giải thích `96.8%` FN của LightAD Drain trên BGL:** `916 / 946` cửa sổ bị `LightAD dt` bỏ sót (như `win_id = 4878`: `idoproxy communication failure: socket closed`) chứa Drain template mới chưa từng xuất hiện trong `train`, trong khi `semantics_match` bắt chính xác nhờ so khớp tập từ Jaccard.
3. **Bất thường chuỗi (`E2`) giải thích `100.0%` FN của `LogRAG-TG` trên HDFS**, trong khi **Retrieval rỗng (`E5`) + Quá bảo thủ / Cứng nhắc (`E6`)** gây ra `4,821 / 4,903` FP riêng biệt của `GPT-4.1` trên BGL (điển hình: `134,852` dòng `<*> microseconds spent in the rbs signal handler...` và `10,435` dòng `<*> ddr error(s) detected and corrected ... over <*> seconds`). Ngược lại, trên `Mistral`, `LogRAG-TG` giảm FP từ `474 → 122` cửa sổ (`-74.3%`) nhờ `unseen_ctx_ppmi` cứu template FP số 1 (`22,173` dòng `Kernel detected <*> integer alignment exceptions...`).

### 4.6.2. RQ4(b) — Đánh giá tự động & khách quan chất lượng lời giải thích LLM (`2,342` lời giải thích)

Nhằm tránh hoàn toàn thiên vị xác nhận từ chính tác giả (*author confirmation bias*), luận văn đánh giá tự động **100% lời giải thích** trên toàn bộ tập `test` (`seed=42`, tổng `2,342` lời giải thích duy nhất) bằng 5 nhóm chỉ số kiểm chứng được tại [`analysis/evaluate_explanations_auto.py`](../analysis/evaluate_explanations_auto.py):

**Bảng 4.10: Đánh giá tự động & khách quan chất lượng lời giải thích LLM (Nguồn: `thesis/tables/table_rq4_explainability_auto.md`)**

| Dataset | Method | LLM Backbone | N tpls | Valid JSON | Mâu thuẫn KB rỗng | Mâu thuẫn nhãn | Cắt cụt JSON | **Query Grounding** | Trích $\ge 2$ từ khóa | KB Ref % | **Hedge bảo thủ %** | Số từ TB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **BGL** | `lograg` | `Mistral-7B 4-bit` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | 0.695 | 73.6% | 97.7% | **0.5%** | 36.4 |
| **BGL** | **`lograg_tg`** | **`Mistral-7B 4-bit`** | 379 | 97.9% | 0.0% | 0.0% | 2.1% | **0.752** | **78.1%** | 97.2% | **0.8%** | 40.2 |
| **BGL** | `lograg` | `gpt-4.1-2025-04-14` | 379 | 100.0% | 0.0% | 0.0% | 0.0% | 0.956 | 99.5% | 100.0% | 17.9% | 70.7 |
| **BGL** | **`lograg_tg`** | **`gpt-4.1-2025-04-14`** | 379 | 100.0% | 0.0% | 0.0% | 0.0% | **0.970** | **99.7%** | 100.0% | **6.3%** | 70.1 |
| **BGL** | `lograg` | `gpt-4.1-mini` *(arch)* | 379 | 100.0% | 0.0% | 0.0% | 0.0% | 0.896 | 94.5% | 100.0% | 20.1% | 68.1 |
| **BGL** | `lograg` | `gpt-4o-mini` *(arch)* | 379 | 100.0% | 0.0% | 0.5% | 0.0% | 0.939 | 98.4% | 100.0% | 9.2% | 65.4 |
| **HDFS** | `lograg` | `Mistral-7B 4-bit` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | 0.409 | 41.2% | 100.0% | 5.9% | 30.0 |
| **HDFS** | **`lograg_tg`** | **`Mistral-7B 4-bit`** | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **0.529** | **52.9%** | 100.0% | **0.0%** | 33.8 |
| **HDFS** | `lograg` | `gpt-4.1-2025-04-14` | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **1.000** | **100.0%** | 100.0% | 17.6% | 57.2 |
| **HDFS** | **`lograg_tg`** | **`gpt-4.1-2025-04-14`** | 17 | 100.0% | 0.0% | 0.0% | 0.0% | **1.000** | **100.0%** | 100.0% | **0.0%** | 57.5 |

**Bảng 4.11: Độ nhạy phản thực khi `LogRAG-TG` thay đổi ngữ cảnh KB so với `LogRAG` gốc**

| Cặp đối chiếu (`LogRAG → LogRAG-TG`) | N chung | Đổi ngữ cảnh KB | Đổi lý do khi đổi KB | Sửa FP→TN (tpl / dòng) | Sửa FN→TP (tpl / dòng) | Lỗi mới TN→FP (tpl / dòng) | Bỏ sót mới TP→FN (tpl / dòng) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BGL · Mistral-7B 4-bit** | 379 | 86.8% | **83.6%** | **2** (**23,145**) | 2 (40) | 50 (1,084) | 2 (5,122) |
| **BGL · `gpt-4.1`** | 379 | 67.8% | **98.4%** | **2** (**14,544**) | 0 (0) | 5 (113,079) | 0 (0) |
| **HDFS · Mistral-7B 4-bit** | 17 | 100.0% | **76.5%** | 0 (0) | **1** (**126**) | 0 (0) | 2 (21) |
| **HDFS · `gpt-4.1`** | 17 | 100.0% | **94.1%** | 0 (0) | 0 (0) | 0 (0) | 0 (0) |

**Bốn kết quả định lượng nổi bật từ Bảng 4.10 & 4.11:**
1. **Không phát hiện ảo giác mâu thuẫn trên toàn bộ 8 cấu hình chính:** **0.0%** mâu thuẫn KB rỗng và **0.0%** mâu thuẫn cực tính nhãn–lý do; `KB Ref %` đạt `97.2%–100.0%`. Lỗi kiểm chứng duy nhất là `2.1%` (`8/379`) cắt cụt JSON ở `LogRAG-TG (Mistral)` trên BGL do giới hạn `max_tokens = 256` trên template dài.
2. **`LogRAG-TG` tăng nhất quán độ bám sát bằng chứng (`Query Grounding`) trên mọi cấu hình:** BGL Mistral `0.695 → 0.752`, HDFS Mistral `0.409 → 0.529`, BGL `gpt-4.1` `0.956 → 0.970` (`99.7%` trích $\ge 2$ từ khóa kỹ thuật).
3. **`LogRAG-TG` cắt giảm mạnh tỷ lệ lý do né tránh bảo thủ (*Conservative Hedging*):** Từ `17.9% → 6.3%` (giảm gần 3 lần) trên BGL `gpt-4.1`, và về **`0.0%`** trên cả 2 backbone ở HDFS — đồng thời giải thích định lượng vì sao `Mistral-7B` (`0.5%` hedging) không bị sụp Precision như các model OpenAI (`9.2%–20.1%` hedging).
4. **Tính trung thực phản thực cao:** Khi `LogRAG-TG` thay đổi ngữ cảnh KB, **`83.6%–98.4%`** lời giải thích trên BGL thay đổi tương ứng theo bằng chứng mới; đặc biệt trên `Mistral`, `LogRAG-TG` sửa ròng hơn `22,000` dòng FP, tạo nên cú nhảy `+0.0944` $F_1$ (`0.8260 → 0.9205`).

---

## 4.7. TÓM TẮT KẾT QUẢ CHƯƠNG 4

- **RQ1 (Độ chính xác):** Trên tập dữ liệu ổn định có nhãn (**HDFS**), `LightAD (dt)` dẫn đầu tuyệt đối (`0.9996`, PR-AUC `0.9999`), vượt `LogFormer` (`0.8984–0.9033`) và `LogRAG` (`0.3294–0.3635`). Dưới *drift* mạnh (**BGL**), `LightAD (semantics_match)` dẫn đầu nhánh có giám sát (`0.9665`, hơn Drain `dt` `+0.4590` $F_1$), còn đề xuất **`LogRAG-TG (Mistral 4-bit)`** dẫn đầu nhánh bán giám sát với **`0.9205 ± 0.0000`**, vượt cả `LogFormer scratch` có giám sát (`0.8825`).
- **RQ2 & RQ3 (Hiệu năng & Chi phí):** `LightAD` nhanh nhất (`0.03–0.30 ms`, CPU, `\$0`); `LogFormer` gọn GPU (`1.4–1.5 GB VRAM`, `~2–3 ms`); ở nhánh LLM, **`LogRAG-TG (Mistral 4-bit)`** đạt vị thế tối ưu biên Pareto bán giám sát (`2.26 GB VRAM`, `\$0 API`), vượt xa cả 3 tầng API thương mại OpenAI (`gpt-4o-mini` `\$0.055`, `gpt-4.1-mini` `\$0.150`, flagship `gpt-4.1` `\$0.767–\$0.883`).
- **ND4 (`LogRAG-TG`):** Giảm **85.3%** không gian KB và **66%** retrieval rỗng trên BGL, tăng **`+0.0944` $F_1$** trên BGL và **`+0.0341` $F_1$** trên HDFS cho `Mistral-7B 4-bit` ($p=0.0040, A_{12}=1.00$), đồng thời `Hybrid Soft PPMI` phục hồi `+0.11` đến `+0.29` $F_1$ so với `Hard PPMI` trên các dòng `gpt-4.1`.
- **RQ4 (Phân tích lỗi & Giải thích):** Cô lập chính xác nguyên nhân gốc (`99.6%` FN LogFormer HDFS do cắt `win=20`, `96.8%` FN LightAD Drain BGL do unseen drift, `100%` FN LogRAG-TG HDFS do bất thường chuỗi) và xác nhận chất lượng giải thích khách quan trên `2,342` mẫu (`0.0%` mâu thuẫn KB/nhãn, `Query Grounding` tăng đều, *conservative hedging* giảm tới 3× nhờ `LogRAG-TG`).

Chương 5 tiếp theo phân tích sâu cơ chế đằng sau các kết quả trên, đối chiếu với văn liệu, đánh giá *Threats to Validity* và đề xuất cây quyết định triển khai cho kỹ sư vận hành.

---

**[END OF CHAPTER 4 DRAFT v1.0 — 100% COMPLETE, 0 TBD]**
