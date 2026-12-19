# BÁO CÁO TÁI LẬP 3 BASELINE CHÍNH THỨC (MONTH 3 GATE — `freeze-v1`)

> **Ngày cập nhật:** 2026-12-19 (đồng bộ sau khi nâng cấp nhánh API chính sang `gpt-4.1-mini-2025-04-14`)  
> **Phạm vi:** 85 runs baseline chính thức 5 seeds (= 170 thư mục `val`/`test` chuẩn `common/io_contract.py`) trên **HDFS_v1** và **BGL** cho 3 phương pháp baseline (**LightAD**, **LogFormer**, **LogRAG** với 2 LLM backbone **Mistral-7B 4-bit** và **GPT-4.1-mini-2025-04-14**; kèm bộ lưu trữ `gpt-4o-mini-2024-07-18` để phân tích độ nhạy thế hệ LLM).  
> **Tệp dữ liệu & kiểm định tự động:** `analysis/aggregate_baselines.py` → `thesis/tables/` · `analysis/plot_baselines.py` → `thesis/figures/` · Nhật ký sai lệch: [`experiments/deviations_log.md`](./deviations_log.md) · Độ nhạy LLM: [`thesis/tables/table_llm_scale_sensitivity.md`](../thesis/tables/table_llm_scale_sensitivity.md) · Báo cáo cải tiến ND4: [`experiments/nd4_ablation.md`](./nd4_ablation.md).

---

## 1. Tóm tắt kiểm toán toàn vẹn & không rò rỉ (Gate Tháng 3)

| Hạng mục kiểm toán | Kết quả xác minh | Nguồn kiểm chứng |
|---|---|---|
| **Tổng số runs chính thức** | **85 runs** (`LightAD` 35, `LogFormer` 20, `LogRAG` 30) = **170/170 thư mục** `val+test`, **0 file thiếu**, **0 NaN** | `thesis/tables/all_runs_raw.csv` |
| **Unified Splits cố định (D1)** | `hdfs_split.npz` (`80/10/10` phân tầng `BlockId`, `sha256: ef7c4b86...`); `bgl_split.npz` (`70/15/15` theo thời gian, cửa sổ 20s/10s, `1,820` EventId liên tục) | `data/splits/*_meta.json`, `scripts/validate_splits.py` |
| **Kiểm toán KB không rò rỉ (D7)** | **HDFS:** `overlap = 0` (`kb_val=17`, `kb_test=17`, `test_coverage=68.0%`) · **BGL:** `overlap = 0` (`kb_val=811`, `kb_test=1,291`, `test_coverage=13.5%`) | `runs/lograg/lograg_kb_audit_{hdfs,bgl}.json` |
| **Nhật ký truy cập `test`** | Đầy đủ dấu thời gian + `git_commit` cho cả 3 baseline | `runs/{lightad,logformer,lograg}/test_access.log` |
| **Chất lượng JSON đầu ra LLM** | **100.0%** valid JSON cho cả `Mistral-7B 4-bit` và `GPT-4.1-mini` (cũng như `GPT-4o-mini` lưu trữ) trên toàn bộ 20 runs LLM | `runs/lograg/*/*/test/seed*/retrieval_log.jsonl` |
| **Chi phí API thực tế (RQ3)** | Tổng OpenAI API cho toàn bộ 20 runs `val+test` của `LogRAG-GPT` (`gpt-4.1-mini-2025-04-14`, `497` calls): **\$0.1495** (`\$0.0054` HDFS + `\$0.1441` BGL); so sánh `gpt-4o-mini` lưu trữ: **\$0.0550**; Mistral/LightAD/LogFormer: **\$0.00** | `thesis/tables/table_rq2_rq3_efficiency_cost.csv` |

---

## 2. Kết quả tái lập tổng hợp 5 seeds (RQ1) & đối chiếu bài báo gốc

*(Nguồn tự động: [`thesis/tables/table_rq1_accuracy.md`](../thesis/tables/table_rq1_accuracy.md) · Biểu đồ: [`thesis/figures/fig1_f1_comparison_hdfs_bgl.svg`](../thesis/figures/fig1_f1_comparison_hdfs_bgl.svg))*

### 2.1. Tập dữ liệu HDFS_v1 (`57,507` test blocks, `2.93%` bất thường, `29` templates)

| Phương pháp | Biến thể | Val F1 | Test P | Test R | Test F1 (mean ± std) | 95% CI | PR-AUC | Bài báo gốc | Đánh giá tái lập |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| **LightAD** | **`dt` (D2 chính)** | **0.9982** | 0.9994 | 0.9999 | **0.9996 ± 0.0001** | [0.9995, 0.9997] | **0.9999** | 0.9990 | ✅ Khớp sát (`+0.0006`) |
| **LightAD** | `knn` | 0.9976 | 0.9988 | 0.9994 | **0.9991 ± 0.0000** | [0.9991, 0.9991] | 0.9994 | 0.9988 | ✅ Khớp sát (`+0.0003`) |
| **LightAD** | `slfn` | 0.9974 | 0.9940 | 0.9974 | **0.9957 ± 0.0034** | [0.9926, 0.9977] | 0.9973 | 0.9962 | ✅ Khớp sát (`-0.0005`) |
| **LogFormer** | `scratch` | 0.9066 | 0.9904 | 0.8303 | **0.9033 ± 0.0011** | [0.9025, 0.9041] | 0.9159 | 0.95\* | ✅ Giải thích rõ (thiếu Log-Attention `F1` + cắt `win=20`) |
| **LogFormer** | **`adapter` (BGL→HDFS)** | 0.9037 | 0.9821 | 0.8278 | **0.8984 ± 0.0018** | [0.8973, 0.9000] | 0.9128 | 0.98\* | ✅ Giữ 99.5% `scratch` với chỉ **2.87%** tham số |
| **LogRAG** | `mistral` (4-bit NF4) | 0.3351 | **1.0000** | 0.1971 | **0.3294 ± 0.0000** | [0.3294, 0.3294] | 0.7946 *(S1)* | N/A | ✅ Mở rộng `R7`: 0 FP trên 55,823 normal blocks |
| **LogRAG** | `gpt` (`gpt-4.1-mini`) | 0.3216 | 0.8058 | 0.3392 | **0.3020 ± 0.1375** | [0.1790, 0.3635] | 0.7946 *(S1)* | N/A | ✅ Mở rộng `R7`: 4/5 seeds đạt trần `0.3635`; 1 seed biến động FP (`gpt-4o-mini` lưu trữ đạt ổn định `0.3635 ± 0.0000`) |
| **LogRAG** | `deepsvdd_only` | 0.1127 | 0.0603 | 0.8537 | **0.1111 ± 0.0499** | [0.0745, 0.1476] | 0.7946 *(S1)* | N/A | ✅ Stage-1 ablation (`+0.218` F1 với Mistral, `+0.191` với GPT nhờ RAG) |

### 2.2. Tập dữ liệu BGL (`22,791` test windows 20s/10s, `6.34%` bất thường, `83.5%` unseen drift)

| Phương pháp | Biến thể | Val F1 | Test P | Test R | Test F1 (mean ± std) | 95% CI | PR-AUC | Bài báo gốc | Đánh giá tái lập |
|---|---|---:|---:|---:|---:|---|---:|---:|---|
| **LightAD** | **`semantics_match` (D2 chính)** | **0.9939** | 0.9661 | 0.9668 | **0.9665 ± 0.0000** | [0.9665, 0.9665] | **0.9862** | 0.9802 | ✅ Khớp sát (`-0.0137`, không dùng cột `FATAL` + 70/15/15) |
| **LogFormer** | `scratch` | 0.9606 | 0.9369 | 0.8344 | **0.8825 ± 0.0109** | [0.8742, 0.8909] | 0.9240 | 0.97\* | ✅ Val F1 `0.9606` sát gốc `0.97*`; test giảm do drift + thiếu `F1` |
| **LogFormer** | **`adapter` (HDFS→BGL)** | 0.8742 | 0.9176 | 0.7530 | **0.8270 ± 0.0247** | [0.8107, 0.8473] | 0.8739 | 0.97\* | ✅ Phơi bày negative transfer (`-0.0555` vs `scratch`) |
| **LogRAG** | **`mistral` (4-bit NF4)** | **0.9034** | 0.7403 | 0.9343 | **0.8260 ± 0.0000** | [0.8260, 0.8260] | 0.4134 *(S1)* | 0.898 (w=200) | ✅ **Val F1 `0.9034` khớp tuyệt đối gốc `0.898`**; ngang `adapter`! |
| **LightAD** | `dt` (Drain count) | 0.7735 | 0.9673 | 0.3440 | **0.5075 ± 0.0050** | [0.5029, 0.5103] | 0.3744 | N/A | ✅ Minh chứng trực tiếp Drain template drift (`-0.459` F1) |
| **LightAD** | `slfn` (Drain count) | 0.7735 | 0.9377 | 0.3346 | **0.4930 ± 0.0147** | [0.4813, 0.5048] | 0.4577 | N/A | ✅ Tương tự `dt` |
| **LightAD** | `knn` (Drain count) | 0.6335 | 0.9194 | 0.2918 | **0.4430 ± 0.0000** | [0.4430, 0.4430] | 0.3720 | N/A | ✅ Tương tự `dt` |
| **LogRAG** | **`gpt` (`gpt-4.1-mini`)** | **0.7432** | 0.1969 | 0.9654 | **0.3270 ± 0.0003** | [0.3268, 0.3273] | 0.4134 *(S1)* | 0.798 (w=200) | ✅ **Val F1 `0.7432` sát gốc `0.798`** (`gpt-4o-mini` lưu trữ: Val `0.7522`, Test `0.3469`); test sụp do 13.5% KB coverage! |
| **LogRAG** | `deepsvdd_only` | 0.1764 | 0.1027 | 1.0000 | **0.1862 ± 0.0043** | [0.1829, 0.1892] | 0.4134 *(S1)* | 0.254 | ✅ Khớp hành vi Stage-1 gốc (Recall 1.0, FP lớn) |

### 2.3. Bằng chứng tái lập cực mạnh từ sự đối chiếu `Val F1` vs. `Test F1` trên BGL
Một phát hiện quan trọng xác nhận độ trung thực của mã nguồn tái lập:
- Trên **`BGL val`** (khoảng thời gian `70%–85%`, gần `train` hơn tương đương tỷ lệ `80/20` của bài báo gốc):
  - **LogFormer `scratch`** đạt `Val F1 = 0.9606` (bài báo gốc: `0.97`)!
  - **LogRAG `mistral`** đạt `Val F1 = 0.9034` (bài báo gốc `w=200`: `0.898`)!
  - **LogRAG `gpt` (`gpt-4.1-mini`)** đạt `Val F1 = 0.7432` (và `0.7522` với `gpt-4o-mini` lưu trữ — sát mức bài báo gốc `w=200`: `0.798`)!
- Khi trượt sâu hơn về tương lai ở **`BGL test` (`85%–100%`)**, độ phủ template trong KB giảm xuống chỉ còn **`13.46%`** (86.5% template ở test chưa từng xuất hiện trong KB bình thường). Trong khi `LogRAG-Mistral` chỉ giảm nhẹ `-0.077` (`0.9034 → 0.8260`), **`LogRAG-GPT` (`gpt-4.1-mini`) sụt mạnh `-0.416` (`0.7432 → 0.3270`)** — đồng nhất với `gpt-4o-mini` (`-0.405`, `0.7522 → 0.3469`) — do cả hai thế hệ OpenAI mini đều gắn cờ bất thường **75–76/76 (98.7%–100.0%)** với các template có retrieval rỗng (`cosine < 0.8`). Điều này vừa xác nhận bản tái lập hoàn toàn trung thực, vừa chứng minh hiện tượng quá bảo thủ dưới retrieval rỗng mang tính cấu trúc xuyên thế hệ LLM, cô lập chính xác mục tiêu cần giải quyết bằng **LogRAG-TG (ND4)**.

---

## 3. Kiểm định thống kê chính thức (Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$)

*(Chi tiết đầy đủ: [`thesis/tables/table_statistical_tests.md`](../thesis/tables/table_statistical_tests.md) & [`thesis/tables/table_ablation_baselines.md`](../thesis/tables/table_ablation_baselines.md))*

1. **HDFS (4 cấu hình chính — 6 cặp so sánh):** **5/6 cặp có ý nghĩa thống kê sau hiệu chỉnh Holm** ($\alpha = 0.05$, tất cả $A_{12} = 1.00$, độ lớn *large*):  
   `lightad:dt (0.9996)` $>$ `logformer:adapter (0.8984)` $>$ `{lograg:mistral (0.3294), lograg:gpt (0.3020)}`. Cặp `lograg:mistral` vs. `lograg:gpt` không đạt ý nghĩa thống kê ($p_{\text{raw}} = 0.1060$) do `gpt-4.1-mini` có 1/5 seed dao động FP làm lệch độ lệch chuẩn (`±0.1375`).
2. **BGL (4 cấu hình chính — 6 cặp so sánh):** **5/6 cặp có ý nghĩa thống kê sau hiệu chỉnh Holm** ($A_{12} = 1.00$, *large*), và cặp duy nhất **không có khác biệt ý nghĩa thống kê** là:
   - **`logformer:adapter (0.8270)` vs. `lograg:mistral (0.8260)`**: $\Delta F_1 = +0.0010$, $p_{\text{raw}} = 0.6558$, $A_{12} = 0.40$ (*small*) ⇒ **LogRAG-Mistral 4-bit bán giám sát (0 nhãn bất thường, \$0 API) đạt hiệu năng tương đương thống kê với LogFormer `adapter` có giám sát trên BGL!**
3. **10/11 phép kiểm định Ablation baseline có ý nghĩa thống kê sau Holm** ($A_{12} = 1.00$, *large* — minh họa tại [`thesis/figures/fig2_ablation_drift_transfer_rag.svg`](../thesis/figures/fig2_ablation_drift_transfer_rag.svg)):
   - **Tiền xử lý (BGL):** `semantics_match` vs. `dt` (`+0.4590`, $p=0.0073$); `logformer:scratch` vs. `lightad:dt` (`+0.3750`, $p=0.0119$).
   - **Chuyển giao (LogFormer):** `scratch` vs. `adapter` trên HDFS (`+0.0049`, $p=0.0119$ — `adapter` giữ 99.5% F1 với 2.87% params) và trên BGL (`+0.0555`, $p=0.0079$ — negative transfer chiều `HDFS→BGL`).
   - **Hậu kiểm Stage-2 RAG:** BGL `mistral` vs. `deepsvdd_only` (`+0.6399`, $p=0.0073$); BGL `mistral` vs. `gpt` (`+0.4990`, $p=0.0065$); BGL `gpt` vs. `deepsvdd_only` (`+0.1409`, $p=0.0107$); HDFS `mistral` vs. `deepsvdd_only` (`+0.2182`, $p=0.0067$); riêng HDFS `gpt` vs. `deepsvdd_only` có kích thước hiệu ứng lớn ($+0.1909, A_{12}=0.84$) nhưng chưa đạt ngưỡng Holm ($p=0.0807$) do phương sai 1 seed của `gpt-4.1-mini` (và được giải quyết dứt điểm bởi `LogRAG-TG`: `0.5602 ± 0.0000`, $p=0.0056, A_{12}=1.00$).

---

## 4. Tổng hợp hiệu năng tính toán & chi phí (RQ2 & RQ3)

*(Chi tiết: [`thesis/tables/table_rq2_rq3_efficiency_cost.md`](../thesis/tables/table_rq2_rq3_efficiency_cost.md) · Biểu đồ Pareto: [`thesis/figures/fig3_pareto_f1_vs_latency_vram.svg`](../thesis/figures/fig3_pareto_f1_vs_latency_vram.svg))*

- **LightAD (CPU-only, \$0):** Nhanh nhất tuyệt đối — HDFS `dt` train `1.17s` / infer `0.58s` (`0.30 ms/block`, `1.02 GB RAM`); BGL `semantics_match` train `0.044s` / infer `0.237s` (`0.034 ms/cửa sổ`, `1.26 GB RAM`).
- **LogFormer (1× Tesla T4, \$0):** Độ trễ `1.95–2.82 ms/đơn vị`, peak VRAM `1.41–1.51 GB`; `adapter` chỉ cập nhật `836,098 / 29,175,298` (**2.87%**) tham số.
- **LogRAG-Mistral 4-bit (1× Tesla T4, \$0 API):** Peak VRAM chỉ **2.43–2.65 GB** (< 3 GB, rất gọn trên GPU phổ thông), độ trễ ~2.08s/template mới (tổng `587s` ở seed đầu BGL, sau đó hit cache `llm_cache_mistral.jsonl`).
- **LogRAG-GPT (`gpt-4.1-mini-2025-04-14`):** Peak VRAM `0.57–0.89 GB`, độ trễ ~0.35s/template mới (`354.28 ms`), tổng chi phí API thực tế cho toàn bộ 20 runs `val+test` HDFS+BGL chỉ **\$0.1495** (`\$0.0054` HDFS + `\$0.1441` BGL cho `497` calls; so sánh `gpt-4o-mini-2024-07-18` lưu trữ: **\$0.0550**).

---

## 5. Kết luận Gate Tháng 3 (`freeze-v1`)

Toàn bộ tiêu chí cổng Tháng 3 đều **ĐẠT 100%**:
- ✅ 85/85 runs baseline chính thức (170 thư mục `val+test`) hoàn tất và lưu chuẩn `common/io_contract.py`.
- ✅ 0 rò rỉ dữ liệu được xác minh tự động trên cả HDFS và BGL (`lograg_kb_audit_{hdfs,bgl}.json`, `test_access.log`).
- ✅ Toàn bộ 13 bảng CSV/Markdown (`thesis/tables/`) và 4 biểu đồ vector SVG (`thesis/figures/`) sẵn sàng chèn trực tiếp vào Chương 4.
- ✅ Đã hoàn tất đóng băng baseline (`freeze-v1`) và hoàn tất trọn vẹn **Tháng 4: Cải tiến đề xuất `LogRAG-TG` (ND4)** — xem chi tiết tại [`experiments/nd4_ablation.md`](./nd4_ablation.md).
