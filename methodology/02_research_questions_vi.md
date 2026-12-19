# Các Câu hỏi Nghiên cứu — Đánh giá Phát hiện Bất thường Log

> **Mục đích:** Định nghĩa các câu hỏi nghiên cứu (RQ) và đề xuất cải tiến (ND4) để định hướng thiết kế thực nghiệm.  
> **Ngày:** 2026-12-17  
> **Trạng thái:** Bản nháp v1

---

## 1. Tổng quan

Luận văn này đánh giá ba phương pháp phát hiện bất thường log đại diện cho sự phát triển từ học máy cổ điển đến LLM:

1. **LightAD** (Yu et al., ICSE 2024) — Baseline học máy cổ điển có giám sát (KNN k=1, Decision Tree, SLFN trên event-count vector; kèm biến thể `semantics_match` Jaccard theo tập từ trên BGL)
2. **LogFormer** (2024) — Baseline Transformer (self-attention)
3. **LogRAG** (2024) — Baseline LLM+RAG (Mistral-7B + GPT-4o-mini)

Chúng tôi giải quyết **4 câu hỏi nghiên cứu (RQ1-RQ4)** về độ chính xác, hiệu suất, chi phí và tính ổn định, cùng **1 đề xuất cải tiến (ND4)** để nâng cao chất lượng truy vấn RAG.

---

## 2. Các Câu hỏi Nghiên cứu

### RQ1: Đánh đổi về Độ chính xác

**Câu hỏi:**  
*Ba phương pháp so sánh như thế nào về độ chính xác phát hiện (Precision, Recall, F1) trên các tập dữ liệu và loại bất thường khác nhau?*

**Động lực:**
- Học máy cổ điển (LightAD) nhanh nhưng bỏ qua thứ tự chuỗi
- Transformer (LogFormer) nắm bắt phụ thuộc tầm xa nhưng yêu cầu GPU
- LLM (LogRAG) tận dụng hiểu biết ngữ nghĩa nhưng đắt đỏ

**Giả thuyết:**
- **H1a:** LogFormer đạt F1 cao nhất trên HDFS (cấp block, mẫu tuần tự)
- **H1b:** LogRAG-GPT đạt Precision cao nhất trên BGL (bất thường phức tạp)
- **H1c:** LightAD đạt F1 cạnh tranh trên bất thường đơn giản (khoảng cách < 5% so với LogFormer)

**Thiết kế Thực nghiệm:**
- **Tập dữ liệu:** HDFS (575K blocks, 2.93% bất thường), BGL (86K windows, 6.34% bất thường)
- **Chỉ số:** Precision, Recall, F1, PR-AUC (khi có điểm số)
- **Phân chia:** HDFS 80/10/10 phân tầng theo `BlockId`; BGL 70/15/15 theo thời gian + cửa sổ trượt 20s/10s (train/val/test)
- **Seed:** 5 lần chạy mỗi cấu hình (seeds: 42, 123, 456, 789, 2024)
- **Kiểm định Thống kê:** Mann-Whitney U + hiệu chỉnh Holm + độ lớn hiệu ứng Vargha-Delaney A12

**Ánh xạ tới Thực nghiệm (Đã hoàn tất 85 runs baseline chính thức 5 seeds = 170 thư mục val+test):**
| Cấu hình | Dataset | Phương pháp | Biến thể / LLM Backbone | Seeds | Tổng Runs |
|----------|---------|-------------|-------------------------|-------|-----------|
| C1 | HDFS | LightAD | `knn`, `dt` (D2 chính), `slfn` | 5 | 15 |
| C2 | HDFS | LogFormer | `adapter` (BGL→HDFS), `scratch` | 5 | 10 |
| C3 | HDFS | LogRAG | `deepsvdd_only`, `mistral` (4-bit), `gpt` (`gpt-4o-mini`) | 5 | 15 |
| C4 | BGL | LightAD | `knn`, `dt`, `slfn`, `semantics_match` (D2 chính) | 5 | 20 |
| C5 | BGL | LogFormer | `adapter` (HDFS→BGL), `scratch` | 5 | 10 |
| C6 | BGL | LogRAG | `deepsvdd_only`, `mistral` (4-bit), `gpt` (`gpt-4o-mini`) | 5 | 15 |
| **Tổng** | | | | | **85 runs baseline** |

**Tiêu chí Chấp nhận:**
- ✅ Tất cả 85 runs baseline hoàn thành không lỗi (`runs/{lightad,logformer,lograg}/`, 170 thư mục val+test)
- ✅ Đối chiếu minh bạch với bài báo gốc (`experiments/deviations_log.md`): LightAD HDFS `dt` **0.9996** (gốc 0.9990), BGL `semantics_match` **0.9665** (gốc 0.9802); LogFormer HDFS **0.8984/0.9033**, BGL **0.8270/0.8825** (`model.py` công khai thiếu Log-Attention F1); LogRAG BGL `mistral` **0.8260** / `gpt` **0.3469**
- ✅ Kiểm định phi tham số Mann-Whitney U + Holm + độ lớn hiệu ứng Vargha-Delaney $A_{12}$ cho so sánh từng cặp
- ✅ Độ lớn hiệu ứng $A_{12}$ được báo cáo (nhỏ: 0.56–0.64, trung bình: 0.64–0.71, lớn: >0.71)

---

### RQ2: Đánh đổi về Hiệu suất

**Câu hỏi:**  
*Thời gian huấn luyện, độ trễ suy luận và yêu cầu phần cứng của mỗi phương pháp là gì?*

**Động lực:**
- Triển khai production yêu cầu suy luận thời gian thực (< 1s/block)
- Thiết bị edge có bộ nhớ GPU hạn chế (< 8GB VRAM)
- Chi phí cloud tỷ lệ với độ trễ và throughput

**Giả thuyết:**
- **H2a:** LightAD huấn luyện trong < 10 giây (tập train HDFS)
- **H2b:** Suy luận LogFormer chậm hơn LightAD 10-50×
- **H2c:** LogRAG-Mistral chậm hơn LogFormer 100-500×
- **H2d:** LogRAG-GPT có độ trễ 5-10s mỗi mẫu (API round-trip)

**Chỉ số:**
- **Thời gian huấn luyện:** Wall-clock seconds cho model.fit() trên tập train
- **Độ trễ suy luận:**
  - Warmup: 5 mẫu (loại trừ)
  - Đo đạc: 100 mẫu (mean, P95, P99)
- **Throughput:** Mẫu/giây trên tập test
- **Phần cứng:**
  - Peak VRAM (MB) — polling mỗi 0.1s qua `pynvml`
  - Peak RAM (MB) — polling mỗi 0.1s qua `psutil`

**Thiết kế Thực nghiệm:**
- 30 runs giống RQ1
- Profiling qua `common/profiler.py`:
  - Pha warmup: 5 mẫu
  - Pha đo đạc: 100 mẫu
  - Thread polling: khoảng 0.1s
- Phần cứng: Kaggle 2× Tesla T4 (14.6 GB VRAM mỗi chiếc), 31 GB RAM

**Tiêu chí Chấp nhận:**
- ✅ Thời gian huấn luyện được ghi cho tất cả phương pháp
- ✅ Độ trễ mean ± std được báo cáo
- ✅ Peak VRAM < 15 GB (vừa trên một T4)
- ✅ Throughput > 10 mẫu/giây cho LightAD/LogFormer (thời gian thực khả thi)

---

### RQ3: Đánh đổi về Chi phí

**Câu hỏi:**  
*Chi phí tiền tệ của các phương pháp dựa trên LLM (API calls, compute suy luận) so với các tiếp cận truyền thống là gì?*

**Động lực:**
- GPT-4o-mini có giá $0.15/1M token đầu vào, $0.60/1M token đầu ra
- Mistral-7B-4bit miễn phí (local) nhưng cần thuê GPU
- Triển khai production cần dự đoán chi phí (1M mẫu/tháng)

**Giả thuyết:**
- **H3a:** Gọi GPT-4o-mini ngây thơ theo từng cửa sổ sẽ rất đắt (\$86–\$258 trên 86K cửa sổ), nhưng nhờ cơ chế **cache theo unique template** của LogRAG, chi phí API thực tế giảm mạnh xuống < \$1 cho toàn bộ benchmark
- **H3b:** Mistral-7B-4bit tốn \$0 API và chạy gọn trong < 8 GB VRAM trên Kaggle Tesla T4 miễn phí
- **H3c:** LightAD/LogFormer có chi phí API \$0 và chi phí tính toán không đáng kể trên Kaggle miễn phí

**Chỉ số:**
- **Chi phí API (GPT-4o-mini):**
  - Prompt tokens, Completion tokens (từ response OpenAI)
  - Chi phí = `(prompt_tokens × $0.15 + completion_tokens × $0.60) / 1,000,000`
- **Chi phí Thuê GPU (Mistral):**
  - Thời gian suy luận × tỷ lệ theo giờ GPU
  - Kaggle: 30h/tuần miễn phí (tương đương T4 $0.50/h)
- **Tổng Chi phí:** Tổng cộng qua tất cả runs

**Thiết kế Thực nghiệm:**
- Theo dõi chi phí qua `common/pricing.py`
- Log mỗi API call tới `runs/.../cost.json`:
  ```json
  {
    "api_prompt_tokens": 1234,
    "api_completion_tokens": 56,
    "api_calls": 100,
    "api_cost_usd": 0.1234,
    "gpu_hours": 0.5,
    "gpu_cost_usd": 0.25
  }
  ```

**Tiêu chí Chấp nhận:**
- ✅ Tất cả API calls được log với số lượng token
- ✅ Tổng chi phí < $300 (ràng buộc ngân sách)
- ✅ Phân tích chi phí theo phương pháp được báo cáo trong Chương 4

---

### RQ4: Tính Ổn định với Template Drift

**Câu hỏi:**  
*Các phương pháp ổn định như thế nào với các template log đang phát triển (concept drift) khi các phiên bản phần mềm mới giới thiệu các template chưa thấy?*

**Động lực:**
- Hệ thống production phát triển: câu lệnh log mới được thêm, cũ bị xóa
- Dữ liệu huấn luyện có thể không bao phủ tất cả template trong triển khai
- Cần các phương pháp tổng quát hóa tới template chưa thấy

**Giả thuyết:**
- **H4a:** Các biến thể count-vector của LightAD (`knn`/`dt`/`slfn`) suy giảm mạnh trên Drain template chưa thấy (> 30% F1 trên BGL theo thời gian), trong khi `semantics_match` giữ F1 cao nhờ trùng lặp từ vựng
- **H4b:** LogFormer tổng quát hóa tốt hơn (< 5% giảm F1)
- **H4c:** LogRAG-GPT xử lý template chưa thấy tốt nhất (hiểu biết ngữ nghĩa)

**Thiết kế Thực nghiệm:**
- **Ablation:** Loại bỏ 10% template hiếm nhất khỏi dữ liệu huấn luyện
- **Đánh giá:** Đo F1 trên mẫu test chứa template đã loại bỏ
- **So sánh:** Huấn luyện đầy đủ vs. huấn luyện ablation

**Chỉ số:**
- F1 trên "template đã thấy" (template trong huấn luyện)
- F1 trên "template chưa thấy" (template chỉ trong test)
- Giảm F1 = `(F1_full - F1_ablated) / F1_full`

**Tiêu chí Chấp nhận:**
- ✅ Runs ablation hoàn thành (5 seeds × 2 datasets × 3 phương pháp = 30 runs)
- ✅ Giảm F1 < 10% cho LogFormer/LogRAG (chấp nhận được)
- ✅ Xác định phương pháp nào ổn định nhất

**Ghi chú:** RQ4 có thể hoãn tới Tháng 4 nếu timeline chặt chẽ. Ưu tiên: RQ1-RQ3 trước.

---

## 3. Đề xuất Cải tiến (ND4)

### ND4: LogRAG-TG (Template-Guided Retrieval)

**Vấn đề:**  
LogRAG hiện tại truy vấn top-K template tương tự qua cosine similarity trên **toàn bộ tập huấn luyện** → ngữ cảnh nhiễu (template không liên quan làm rối LLM).

**Ví dụ:**
- Chuỗi test: `[T5, T12, T18]`
- Truy vấn hiện tại: Top-5 theo cosine → `[T12, T99, T3, T45, T18]` (T99, T3, T45 không bao giờ cùng xuất hiện với T5/T12/T18 trong huấn luyện)
- LLM thấy ngữ cảnh không liên quan → precision thấp hơn

**Giải pháp Đề xuất:**  
**Template-Guided Retrieval** lọc ứng viên theo **co-occurrence** trước khi tính cosine similarity.

**Tiếp cận:**
1. **Tính trước ma trận co-occurrence** trên dữ liệu huấn luyện:
   ```python
   cooccur[i, j] = count(template_i and template_j in same window)
   ```
2. **Lọc ứng viên truy vấn:**
   - Với chuỗi test `[T5, T12, T18]`
   - Ứng viên = template cùng xuất hiện với BẤT KỲ trong `{T5, T12, T18}` trong huấn luyện
   - Không gian tìm kiếm: Toàn bộ (ví dụ 1820 template) → Đã lọc (ví dụ 200 template)
3. **Truy vấn top-K** từ ứng viên đã lọc (cosine similarity)
4. **Bổ sung prompt LLM** với ngữ cảnh đã truy vấn

**Lợi ích Mong đợi:**
- **Precision truy vấn cao hơn** (ít template không liên quan hơn)
- **Truy vấn nhanh hơn** (không gian tìm kiếm nhỏ hơn)
- **Chi phí LLM thấp hơn** (ngữ cảnh ngắn hơn → ít token đầu vào hơn)
- **F1 cao hơn** (ngữ cảnh tốt hơn → dự đoán tốt hơn)

**Thiết kế Thực nghiệm:**
- **Baseline:** LogRAG (cosine trên toàn bộ tập huấn luyện)
- **Đề xuất:** LogRAG-TG (cosine trên ứng viên đã lọc co-occurrence)
- **Cấu hình:**
  - C7: BGL + LogRAG-TG + Mistral-7B-4bit (5 seeds)
  - C8: BGL + LogRAG-TG + GPT-4o-mini (5 seeds)
- **Tổng:** 10 runs bổ sung

**Chỉ số:**
- **Chất lượng truy vấn:**
  - Precision@K: `|liên quan ∩ đã truy vấn| / K`
  - Giảm không gian tìm kiếm: `(kích_thước_gốc - kích_thước_đã_lọc) / kích_thước_gốc`
- **Độ chính xác phát hiện:** F1, Precision, Recall
- **Chi phí:** API tokens, thời gian suy luận

**Tiêu chí Chấp nhận:**
- ✅ Precision truy vấn LogRAG-TG > baseline LogRAG
- ✅ Giảm không gian tìm kiếm > 50%
- ✅ Cải thiện F1 > 2% (ý nghĩa thống kê)
- ✅ Giảm chi phí API > 10% (ít token đầu vào hơn)

**Output:**
- `lograg_tg/cooccurrence.py` — Trình xây dựng ma trận co-occurrence
- `lograg_tg/template_filter.py` — Bộ lọc truy vấn
- `runners/run_lograg_tg.py` — Script wrapper
- `notebooks/kaggle/03_lograg_tg.ipynb` — Notebook Kaggle
- `experiments/nd4_ablation.md` — Báo cáo nghiên cứu ablation

---

## 4. Ánh xạ RQs tới Thực nghiệm

| RQ | Trọng tâm | Phương pháp | Datasets | Chỉ số | Runs |
|----|-----------|-------------|----------|--------|------|
| **RQ1** | Độ chính xác | LightAD (35), LogFormer (20), LogRAG (30) | HDFS, BGL | P/R/F1, PR-AUC, FPR | **85** (✅ xong) |
| **RQ2** | Hiệu suất | LightAD, LogFormer, LogRAG | HDFS, BGL | Độ trễ, VRAM/RAM, Throughput | **85** (cùng runs, ✅ xong) |
| **RQ3** | Chi phí | LogRAG (Mistral 4-bit, GPT-4o-mini) | HDFS, BGL | Token/USD API, giờ GPU | **30** (tập con, ✅ xong) |
| **RQ4** | Drift & Phân tích lỗi | Drain vs `semantics_match`, FP/FN + rubric ($\kappa$) | HDFS, BGL | F1 unseen templates, điểm rubric | Ablation ✅ + rubric thủ công 🔄 |
| **ND4** | Cải tiến | LogRAG-TG vs LogRAG (Mistral & GPT) | BGL (+HDFS) | F1, Contextual Rel@K, Diag P@K, Chi phí | **10–20** (🔄 Tháng 4) |

**Tổng Runs:**
- **Baseline (RQ1–RQ3 + ablation parsing/transfer/Stage-1):** **85 runs chính thức** (170 thư mục val+test — ✅ hoàn tất)
- **ND4 (LogRAG-TG):** 10–20 runs (2 LLM backbone × 5 seeds — Tháng 4)
- **Tổng cộng:** **95–105 runs chính thức**

---

## 5. Các Mối đe dọa đến Tính hợp lệ

### 5.1 Tính hợp lệ Nội bộ

**Mối đe dọa:** Lỗi triển khai trong wrappers  
**Giảm thiểu:**
- Smoke tests trên tập validation trước thực nghiệm đầy đủ
- So sánh kết quả của chúng tôi với kết quả báo cáo trong paper (dung sai ±3%)
- Code review + unit tests cho thư viện `common/`

**Mối đe dọa:** Rò rỉ dữ liệu (mẫu test trong knowledge base RAG)  
**Giảm thiểu:**
- RAG KB được xây dựng CHỈ từ tập huấn luyện
- Log mọi truy cập test tới `runs/test_access.log`
- Xác minh phân chia theo thời gian (không chồng lấn thời gian)

---

### 5.2 Tính hợp lệ Bên ngoài

**Mối đe dọa:** Kết quả giới hạn ở HDFS/BGL (có thể không tổng quát hóa tới log khác)  
**Giảm thiểu:**
- HDFS và BGL là benchmark tiêu chuẩn (được sử dụng trong 20+ papers)
- Thừa nhận giới hạn trong Chương 5
- Đề xuất công việc tương lai trên dataset bổ sung (Thunderbird, Spirit)

**Mối đe dọa:** Siêu tham số được điều chỉnh cho các dataset này (overfitting)  
**Giảm thiểu:**
- Sử dụng siêu tham số báo cáo của tác giả (không điều chỉnh)
- Ghi lại tất cả siêu tham số trong `runs/.../meta.json`

---

### 5.3 Tính hợp lệ Cấu trúc

**Mối đe dọa:** F1 có thể không phản ánh tiện ích thế giới thực (False Positives tốn kém trong production)  
**Giảm thiểu:**
- Báo cáo Precision và Recall riêng biệt
- Thảo luận chi phí False Positive trong Chương 5
- Bao gồm PR-AUC khi có điểm số

**Mối đe dọa:** Độ trễ được đo trên Kaggle (không phải môi trường production)  
**Giảm thiểu:**
- Ghi lại thông số kỹ thuật phần cứng (Tesla T4, 31 GB RAM)
- Cung cấp so sánh tương đối (10×, 100× chậm hơn)
- Thừa nhận môi trường triển khai có thể khác

---

### 5.4 Tính hợp lệ Kết luận

**Mối đe dọa:** Kích thước mẫu nhỏ (5 seeds) có thể không phát hiện sự khác biệt nhỏ  
**Giảm thiểu:**
- Sử dụng kiểm định phi tham số (Mann-Whitney U, robust với n nhỏ)
- Báo cáo độ lớn hiệu ứng (A12) ngoài p-values
- Áp dụng hiệu chỉnh Holm cho nhiều so sánh

**Mối đe dọa:** Biến thiên trong response API LLM (GPT-4o-mini không xác định)  
**Giảm thiểu:**
- Đặt temperature=0 (chế độ xác định)
- Chạy 5 seeds để đo biến thiên API
- Báo cáo variance trong kết quả

---

## 6. Kết quả Thực tế 3 Baseline (5 Seeds Chính thức) & Mục tiêu ND4

### RQ1: Độ chính xác (Đo thực tế trên 85 runs chính thức 5 seeds)
- **HDFS_v1 (57,507 test blocks):** **LightAD `dt`** đạt **F1 = 0.9996 ± 0.0001** (PR-AUC = 0.9999), vượt trội **LogFormer** (`scratch` **0.9033 ± 0.0011**, `adapter` **0.8984 ± 0.0018**) và **LogRAG** đơn-template (`gpt` **0.3635 ± 0.0000**, `mistral` **0.3294 ± 0.0000**, đều đạt P = 1.0000 nhưng bị giới hạn trần Recall 22.2% do 77.8% block bất thường chỉ gồm template bình thường).
- **BGL (22,791 cửa sổ test, 70/15/15):** **LightAD `semantics_match`** dẫn đầu với **F1 = 0.9665 ± 0.0000** (PR-AUC = 0.9862), tiếp theo là **LogFormer `scratch`** (**0.8825 ± 0.0109**), **LogFormer `adapter`** (**0.8270 ± 0.0247**) và **LogRAG-Mistral 4-bit bán giám sát** (**0.8260 ± 0.0000** — ngang ngửa LogFormer `adapter` có giám sát với $p = 0.6558$, không dùng nhãn bất thường!). Ngược lại, LightAD Drain count-vector `dt` tụt xuống **0.5075 ± 0.0050**, còn **LogRAG-GPT** đạt **0.3469 ± 0.0097** (P = 0.2114, R = 0.9668) do gắn cờ bất thường 100% khi truy xuất KB rỗng dưới độ phủ KB 13.5%.

### RQ2: Hiệu suất (Đo thực tế trên Kaggle Tesla T4 / CPU)
- **LightAD:** Nhanh nhất theo bậc độ lớn — HDFS `dt` train 1.17s / infer 0.58s (**0.30 ms/mẫu**, 1.02 GB RAM); BGL `semantics_match` train 0.04s / infer 0.24s (**0.03 ms/mẫu**, 1.26 GB RAM, 0 VRAM).
- **LogFormer:** Độ trễ **1.95–2.82 ms/mẫu** (2.3–6.6s toàn tập test), peak VRAM **1.41–1.51 GB**; `adapter` chỉ huấn luyện **2.87%** tham số (836K / 29.2M).
- **LogRAG:** Peak VRAM **2.43–2.65 GB** (`mistral` 4-bit NF4) và **0.57–0.89 GB** (`gpt`); độ trễ trên mỗi template mới ~2.08s (`mistral` 4-bit) vs ~0.44s (`gpt-4o-mini`), được phân bổ qua các cửa sổ nhờ cache theo unique template.

### RQ3: Chi phí (Đo thực tế)
- **LogRAG-GPT (`gpt-4o-mini-2024-07-18`):** Nhờ cơ chế cache theo unique template (`497` API calls cho toàn bộ `val + test` của CẢ HDFS & BGL qua 5 seeds), tổng chi phí OpenAI thực tế chỉ **\$0.0550** (khác xa ước tính ngây thơ \$100–\$200 theo từng cửa sổ!).
- **LogRAG-Mistral (4-bit), LightAD, LogFormer:** **\$0.00 chi phí API** trên Kaggle miễn phí.

### RQ4: Template Drift & Phân tích lỗi (Đã đo drift + Chờ chấm rubric thủ công)
- **LightAD Drain count-vector vs `semantics_match`:** Giảm **-0.4590 F1** trên BGL (`0.5075` vs `0.9665`) khi 83.5% cửa sổ bất thường ở test chứa Drain template mới.
- **LogFormer:** Nhúng Sentence-BERT phục hồi +0.3750 F1 so với Drain `dt` (`0.8825` vs `0.5075`), nhưng chuyển giao `HDFS→BGL` (`adapter`) giảm `-0.0555` F1 do negative transfer.
- **Độ nhạy retrieval rỗng của LogRAG:** Trên BGL test seed=42 (`76/379` template có `cosine < 0.8`), GPT-4o-mini gắn cờ bất thường **76/76 (100.0%)** so với Mistral **45/76 (59.2%)**. Đánh giá thủ công 50–100 mẫu FP/FN theo rubric (Cohen's $\kappa$) sẽ hoàn tất ở Tháng 4–5.

### ND4: LogRAG-TG (Mục tiêu — Triển khai Tháng 4)
- Khắc phục khoảng trống truy xuất rỗng trên BGL bằng ma trận đồng xuất hiện PPMI + contextual fallback cho unseen templates (D9), nâng cao F1 và Contextual Relevance@K / Diagnostic Precision@K (D10) cho cả GPT-4o-mini và Mistral-7B mà vẫn giữ thuần bán giám sát.

---

## 7. Timeline (Tháng 3)

| Tuần | Nhiệm vụ |
|------|----------|
| **T1** | Smoke tests (TASK 2.8-2.11), xác minh chỉ số |
| **T2** | Chạy cấu hình C1-C6 (30 runs), thu thập kết quả |
| **T3** | Triển khai LogRAG-TG, chạy C7-C8 (10 runs) |
| **T4** | Phân tích thống kê, bảng, bản nháp Chương 4 |

**Gate:** Tất cả 40 runs hoàn thành, 0 lỗi validation, báo cáo tái sản xuất được viết

---

## 8. Tài liệu tham khảo

**ACM SIGSOFT Empirical Standards:**
- Benchmarking: https://github.com/acmsigsoft/EmpiricalStandards/blob/master/docs/standards/Benchmarking.md
- Replication: https://github.com/acmsigsoft/EmpiricalStandards/blob/master/docs/standards/Replication.md

**Kiểm định Thống kê:**
- Mann-Whitney U: Kiểm định phi tham số để so sánh hai nhóm
- Hiệu chỉnh Holm: Kiểm soát tỷ lệ lỗi theo gia đình (nhiều so sánh)
- Vargha-Delaney A12: Độ lớn hiệu ứng cho phân phối không chuẩn

---

**Tiếp theo:** TASK 2.3 — Tinh chỉnh checklist ACM SIGSOFT
