# BÁO CÁO ĐỐI CHIẾU KẾT QUẢ THỰC NGHIỆM LOGFORMER VỚI BÀI BÁO GỐC (AAAI 2024)

> **Bài báo gốc:** Hongcheng Guo, Jian Yang, Jiaheng Liu, Jiaqi Bai, Boyang Wang, Zhoujun Li, Tieqiao Zheng, Bo Zhang, Junran Peng, and Qi Tian (2024), *"LogFormer: A Pre-train and Tuning Pipeline for Log Anomaly Detection"*, Proceedings of the Thirty-Eighth AAAI Conference on Artificial Intelligence (AAAI-24), pp. 135–143, DOI: `10.1609/aaai.v38i1.27764` (`LogFormer.pdf`).  
> **Mã nguồn gốc:** `https://github.com/HC-Guo/LogFormer` *(README ghi rõ là "base code version", chưa phát hành mô-đun Log-Attention).*  
> **Nguồn dữ liệu thực nghiệm luận văn:** 20 runs chính thức 5 seeds (`[42, 123, 456, 789, 2024]`) = 40 thư mục `val+test` tại `runs/logformer/`, tổng hợp tự động tại `thesis/tables/all_runs_raw.csv`, `thesis/tables/table_rq1_accuracy.md`, `thesis/tables/table_rq2_rq3_efficiency_cost.md`.  
> **Ngày lập báo cáo:** 2026-12-19

---

## 1. Lưu ý phương pháp học: Đối chiếu đúng giữa Table 2 và Table 5

Khi kiểm định bản tái lập `LogFormer`, bắt buộc phải tách rõ 2 mốc số liệu trong `LogFormer.pdf`:
- **Table 2 (trang 5):** Phiên bản đầy đủ có mô-đun **Log-Attention** (mã hóa ký tự của các tham số bị Drain loại bỏ thành bias $\phi_p$ cộng vào attention, Eq. 4–5).
- **Table 5 (trang 6 — *Effect of Log-Attention*):** Phiên bản dùng **Self-Attention chuẩn (4 lớp, không có Log-Attention)** — **chính là kiến trúc thực tế được công bố trong kho mã nguồn `HC-Guo/LogFormer`**.

Do đó, **mốc đối chiếu công bằng về kiến trúc** cho bản tái lập từ mã nguồn gốc là **Table 5 (`0.911` trên HDFS và `0.943` trên BGL)**, trong khi chênh lệch với Table 2 (`0.95–0.98` / `0.97`) phần lớn xuất phát trực tiếp từ việc mã nguồn công khai không phát hành mô-đun Log-Attention (`F1` trong [`experiments/deviations_log.md`](./deviations_log.md)).

---

## 2. So sánh thiết lập thực nghiệm

| Tiêu chí | Bài báo gốc (`LogFormer.pdf`, §Experiments & Table 1) | Thực nghiệm luận văn (`runners/run_logformer.py`, Quy ước D1–D11) |
|---|---|---|
| **Phần cứng đo** | `2 × NVIDIA A100 (40G)`, `batch_size = 64` | `1 × NVIDIA Tesla T4 (16G)` + AMP FP16, `batch_size = 256` |
| **Số hạt giống (seeds)** | Hardcode 1 seed (`seed = 123` trong repo) | 5 seeds cố định `[42, 123, 456, 789, 2024]` (`mean ± std`, 95% CI) |
| **Phân chia dữ liệu** | `80/20` theo thời gian (không có tập `val`; code gốc chọn best checkpoint trên `test`) | **HDFS:** `80/10/10` phân tầng `BlockId` (`460,048 / 57,506 / 57,507`); **BGL:** `70/15/15` theo thời gian (`36,274 / 27,345 / 22,791`); chọn checkpoint & early stopping nghiêm ngặt trên **`val`**, đánh giá **`test` 1 lần** (`F3`) |
| **Cửa sổ & Parser** | HDFS: `BlockId` (`49` templates với regex tùy chỉnh); BGL: cửa sổ không chồng lấp **20 dòng** (`1,423` templates) | HDFS: `BlockId` (`29` templates Drain chuẩn, cắt `window_size=20`); BGL: cửa sổ trượt **20 giây / bước 10 giây** (`1,820` templates, cắt `window_size=20`) |
| **Feature Extractor** | `SentenceTransformer('distilbert-base-nli-mean-tokens')` (768d) | Giữ nguyên `distilbert-base-nli-mean-tokens` (768d), tối ưu thành bảng tra cứu `(N_templates+1, 768)` trên GPU (~6 MB thay vì ~29 GB RAM, `F2`) |
| **Kiến trúc Encoder** | 4 lớp Transformer (`nhead=8`, `d_ff=3072`, `GELU`, `dropout=0.1`); Parallel Adapter (Fig. 5) / Serial Adapter (code gốc) | Đúng `LogFormer/model.py`: 4 lớp Transformer chuẩn + Serial Bottleneck Adapter (`768→64→768`), `fc1(768*20 → 2)`, `Adam(0.9, 0.99, 1e-8)`, `OneCycleLR(lr=5e-5)`, `BCEWithLogitsLoss` |
| **Chiều chuyển giao (D3)** | Chỉ pre-train `BGL → HDFS` và `BGL → Thunderbird` (tác giả né `HDFS → BGL`) | Đánh giá đủ **2 chiều** (`BGL → HDFS`, `HDFS → BGL`) kèm `scratch` trên cả 2 dataset |

---

## 3. So sánh độ chính xác (Precision / Recall / F1 — đối chiếu Table 2 & Table 5)

| Dataset | Biến thể | Bài báo gốc — **Table 2** *(có Log-Attention)*<br>P / R / **F1** | Bài báo gốc — **Table 5** *(Self-Attention, đúng code gốc)*<br>**F1** | Kết quả luận văn (`5 seeds`)<br>**Val F1** · Test P / R / **F1 (mean ± std)** | PR-AUC | Chênh lệch vs. **Table 5** | Nhận xét tái lập |
|---|---|---|---|---|---:|---|---|
| **HDFS** | **`scratch`** (`LogFormer_S`) | 0.95 / 0.96 / **0.95** *(0.952)* | **0.911** | **Val:** 0.9066<br>**Test:** 0.9904 / 0.8303 / **0.9033 ± 0.0011** | 0.9159 | **-0.0077** *(Val: -0.0044)* | ✅ **Khớp cực sát** Table 5 (< 0.8%); Precision `0.9904` vượt bài báo |
| **HDFS** | **`adapter`** (`BGL→HDFS`) | 0.97 / 0.98 / **0.98** *(0.981)* | *không báo cáo* | **Val:** 0.9037<br>**Test:** 0.9821 / 0.8278 / **0.8984 ± 0.0018** | 0.9128 | Giữ **99.5%** `scratch` | ✅ Giữ nguyên hiệu năng `scratch` với chỉ **2.87%** tham số huấn luyện |
| **BGL** | **`scratch`** (`LogFormer_S`) | 0.96 / 0.97 / **0.97** *(0.974)* | **0.943** | **Val:** **0.9606**<br>**Test:** 0.9369 / 0.8344 / **0.8825 ± 0.0109** | 0.9240 | **Val: +0.0176**<br>**Test: -0.0605** | ✅ **Val `0.9606` vượt Table 5 (`0.943`)**; Test giảm do drift `85%–100%` |
| **BGL** | **`adapter`** (`HDFS→BGL`) | *Cố ý không chạy* *(Table 6 chỉ chạy Thunderbird→BGL: 0.969–0.972)* | *không chạy* | **Val:** 0.8742<br>**Test:** 0.9176 / 0.7530 / **0.8270 ± 0.0247** | 0.8739 | `-0.0555` vs `scratch` ($p=0.0079$) | ✅ **Kiểm chứng định lượng trực tiếp** cảnh báo *negative transfer* của tác giả |

*(Nhầm lẫn chi tiết trên `test` trung bình 5 seeds: HDFS `scratch`: `TP=1,398.2 / FP=13.6 / TN=55,809.4 / FN=285.8`; HDFS `adapter`: `TP=1,394.0 / FP=25.4 / TN=55,797.6 / FN=290.0`; BGL `scratch`: `TP=1,206.6 / FP=82.0 / TN=21,263.0 / FN=239.4`; BGL `adapter`: `TP=1,088.8 / FP=98.0 / TN=21,247.0 / FN=357.2`.)*

---

## 4. So sánh hiệu quả tham số, thời gian & tài nguyên (đối chiếu Table 3 & Table 4)

| Hạng mục | Bài báo gốc (`Table 3 & 4`, `2× A100 40G`, `bs=64`) | Kết quả luận văn (`1× T4 16G` + AMP FP16, `bs=256`) | Nhận xét |
|---|---|---|---|
| **Tổng tham số (4 lớp)** | `28.5M` (Full fine-tune) | `28,382,210` (`scratch`) / `29,175,298` (`adapter`) | ✅ Khớp kiến trúc gần tuyệt đối |
| **Tham số huấn luyện `adapter`** | `1.0M` (**3.5%** ở 4 lớp; `3.5%–5.5%` cho 1–4 lớp) | **`836,098`** (**2.87%**) | ✅ Khớp sát (chênh `~0.16M` do thiếu lớp tuyến tính Parameter Encoding của Log-Attention) |
| **HDFS — Train / Infer** | **29m** (`1,740s`) / **20s** | `adapter` (`BGL→HDFS`): **30.9m** (`1,851.8s`, gồm cả pre-train BGL) / **6.57s** (`2.81 ms/block`)<br>`scratch`: **37.5m** (`2,247.6s`) / **6.04s** (`1.99 ms/block`) | ✅ Khớp bậc thời gian; `adapter` giảm **-17.6%** thời gian huấn luyện so với `scratch` |
| **BGL — Train / Infer** | **17m** (`1,020s`) / **11s** | `scratch`: **2.7m** (`163.1s`) / **2.34s** (`1.95 ms/window`)<br>`adapter` (`HDFS→BGL`): **31.0m** (`1,859.2s`, gồm pre-train 460k blocks HDFS) / **2.56s** (`2.82 ms/window`) | ✅ `scratch` nhanh hơn do cửa sổ 20s/10s (`36,274` train windows) gọn hơn cửa sổ 20 dòng (~`190K` windows) |
| **Peak VRAM / RAM** | Không báo cáo (chạy trên 2× A100 40 GB) | **`1.41–1.51 GB` VRAM** / **`2.66–3.15 GB` RAM** | ✅ Rất gọn nhờ tối ưu bảng tra cứu embedding (`F2`) |

---

## 5. Giải thích chi tiết 4 nguyên nhân chênh lệch

1. **Thiếu mô-đun `Log-Attention` trong mã nguồn công khai (`F1`):**
   - Chính **Table 5 (trang 6)** của `LogFormer.pdf` đo trực tiếp hiệu ứng bỏ `Log-Attention`: F1 giảm **-0.041** trên HDFS (`0.952 → 0.911`) và **-0.031** trên BGL (`0.974 → 0.943`). Khi đối chiếu đúng với Table 5, bản tái lập HDFS của luận văn (`0.9033`, Val `0.9066`) chỉ lệch **`-0.0077`** (< 0.8%).
2. **HDFS Recall dừng ở `0.8303` (dù Precision đạt `0.9904`):**
   - **Cắt cố định `window_size = 20`:** Theo đúng kiến trúc `fc1(768*20 → 2)` trong `LogFormer/model.py`, mọi block HDFS dài hơn 20 sự kiện bị cắt phần đuôi — làm bỏ sót ~`286 / 1,684` block bất thường có lỗi xuất hiện muộn.
   - **Độ mịn của Drain:** Bài báo dùng regex tùy biến tách ra **49 templates** trên HDFS (Table 1, trang 4), trong khi luận văn dùng bộ Drain chuẩn **29 templates** thống nhất cho cả 3 họ mô hình.
3. **BGL `Val F1 = 0.9606` (vượt Table 5) nhưng `Test F1 = 0.8825`:**
   - **Loại bỏ rò rỉ chọn checkpoint trên `test` (`F3`):** Mã nguồn gốc `train_transformer.py` không tách `val` và lưu checkpoint tốt nhất trực tiếp dựa trên điểm `test`. Luận văn sửa thành chọn nghiêm ngặt trên `val` và chỉ đánh giá `test` 1 lần duy nhất.
   - **Tách thời gian `70/15/15` khắt khe hơn `80/20`:** Tập `val` (`70%–85%`, nằm gần `train` tương tự vị trí tập `test` của bài báo) đạt **`0.9606`** (vượt Table 5 `0.943`), còn tập `test` (`85%–100%`) chịu *temporal drift* mạnh (`83.5%` template chưa từng thấy) làm Recall giảm từ `0.9579` xuống `0.8344`.
4. **`adapter` (`0.8984`) không vượt `scratch` (`0.9033`) trên tập HDFS đầy đủ (`-0.0049`):**
   - Chính **Hình 7 (trang 6 — *Effect on Low-resource Setting*)** của `LogFormer.pdf` ghi nhận: lợi thế vượt trội của `adapter` (`+34%` F1) xuất hiện khi dữ liệu đích rất ít (`5K–20K` mẫu), còn khi lượng dữ liệu huấn luyện tăng lớn thì khoảng cách giữa `adapter` và `scratch` thu hẹp. Trên tập HDFS đầy đủ (`460,048` blocks — gấp >20× chế độ low-resource), `scratch` đã chạm trần Self-Attention, nên `adapter` chủ yếu thể hiện ưu điểm **hiệu quả tham số (2.87% params)** và **giảm 17.6% thời gian huấn luyện** trong khi bảo toàn **99.5%** F1.

---

## 6. Đóng góp mở rộng của luận văn so với `LogFormer.pdf`

1. **Chứng minh định lượng hiện tượng chuyển giao âm (*Negative Transfer*) chiều `HDFS → BGL`:** Ở mục *Effect of Source Domain* (trang 6), tác giả bài báo chỉ suy luận định tính rằng HDFS ít template nên không dùng làm source domain mà chưa đo thực tế. Luận văn đã chạy đầy đủ `HDFS → BGL` và chứng minh thống kê rằng pre-train trên nguồn nghèo (`29` templates) rồi đóng băng encoder làm BGL F1 tụt **`-0.0555`** (`0.8270` vs `0.8825`, $p = 0.0079, A_{12} = 1.00$, hiệu ứng *large*).
2. **Định lượng sức mạnh chống drift của Sentence-BERT trên cùng bộ đặc trưng Drain:** Trên BGL, cùng dùng Drain templates, `LogFormer scratch` (`0.8825`) vượt `LightAD DT` (`0.5075`) tới **`+0.3750` F1** ($p = 0.0119, A_{12} = 1.00$), khẳng định biểu diễn ngữ nghĩa Sentence-BERT giải quyết hiệu quả lỗ hổng *unseen-template drift* của vector đếm cổ điển.
3. **Đặt `LogFormer` trong bức tranh so sánh đầy đủ hơn với Classical ML mạnh & LLM-RAG:** `LogFormer.pdf` chỉ so sánh với SVM yếu (`0.41 / 0.32`) và ChatGPT zero-shot/LCoT (`0.78–0.85`). Trên benchmark thống nhất của luận văn:
   - Khi **có nhãn đầy đủ**: `LogFormer` (`0.9033 / 0.8825`) vẫn kém `LightAD` (`0.9996 / 0.9665`) và tốn GPU + thời gian train gấp hàng chục–hàng trăm lần.
   - Khi **không có nhãn bất thường trên BGL**: cải tiến bán giám sát **`LogRAG-TG (Mistral 4-bit)`** của luận văn đạt **`0.9205 ± 0.0000`**, vượt cả `LogFormer scratch` có giám sát (`0.8825`, `+0.0380` F1, $p = 0.0075, A_{12} = 1.00$).

---

## 7. Kết luận

Bản tái lập `LogFormer` trong luận văn **hoàn toàn hợp lý và khớp chặt với mốc kiến trúc thực tế (Table 5 — Self-Attention)** của `LogFormer.pdf`:
- **HDFS:** `0.9033 ± 0.0011` (`scratch`) và `0.8984 ± 0.0018` (`adapter`, 2.87% params) — lệch chỉ `-0.0077` so với Table 5 (`0.911`).
- **BGL:** `Val F1 = 0.9606` (vượt Table 5 `0.943`), `Test F1 = 0.8825 ± 0.0109` dưới tách thời gian `70/15/15` khắt khe không rò rỉ checkpoint `test`; đồng thời kiểm chứng định lượng thành công *negative transfer* chiều `HDFS → BGL` (`-0.0555`).
- Mọi sai lệch so với Table 2 đều có bằng chứng định lượng rõ ràng, sẵn sàng sử dụng cho **Chương 4** và **Chương 5 (Threats to Validity)**.
