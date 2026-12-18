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

**Ánh xạ tới Thực nghiệm:**
| Cấu hình | Dataset | Phương pháp | LLM Backbone | Seeds | Tổng Runs |
|----------|---------|-------------|--------------|-------|-----------|
| C1 | HDFS | LightAD | - | 5 | 5 |
| C2 | HDFS | LogFormer | - | 5 | 5 |
| C3 | BGL | LightAD | - | 5 | 5 |
| C4 | BGL | LogFormer | - | 5 | 5 |
| C5 | BGL | LogRAG | Mistral-7B-4bit | 5 | 5 |
| C6 | BGL | LogRAG | GPT-4o-mini | 5 | 5 |
| **Tổng** | | | | | **30 runs** |

**Tiêu chí Chấp nhận:**
- ✅ Tất cả 30 runs hoàn thành không lỗi
- ✅ F1 trên tập test HDFS khớp với giá trị báo cáo ±3% (LightAD DT/KNN/SLFN: 0.999/0.999/0.996; LogFormer: 0.979) và trên BGL (`semantics_match` báo cáo: 0.9802)
- ✅ Ý nghĩa thống kê (p < 0.05) cho so sánh từng cặp
- ✅ Độ lớn hiệu ứng A12 được báo cáo (nhỏ: 0.56-0.64, trung bình: 0.64-0.71, lớn: >0.71)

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
- **H3a:** LogRAG-GPT có giá $0.001-0.003/mẫu (tập test BGL ~86K mẫu → tổng $86-258)
- **H3b:** Mistral-7B-4bit có giá $0 API nhưng ~$0.0001/mẫu cho thuê GPU (Kaggle free tier)
- **H3c:** LightAD/LogFormer có chi phí không đáng kể (< $1 cho toàn bộ thực nghiệm)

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
| **RQ1** | Độ chính xác | LightAD, LogFormer, LogRAG | HDFS, BGL | P/R/F1, PR-AUC | 30 |
| **RQ2** | Hiệu suất | LightAD, LogFormer, LogRAG | HDFS, BGL | Độ trễ, VRAM, Throughput | 30 |
| **RQ3** | Chi phí | LogRAG (Mistral, GPT) | BGL | Chi phí API, giờ GPU | 10 |
| **RQ4** | Tính ổn định | LightAD, LogFormer, LogRAG | HDFS, BGL | F1 trên template chưa thấy | 30 (tùy chọn) |
| **ND4** | Cải tiến | LogRAG-TG vs LogRAG | BGL | F1, P@K truy vấn, Chi phí | 10 |

**Tổng Runs:**
- **Core (RQ1-RQ3):** 30 runs (3 phương pháp × 2 datasets × 5 seeds)
- **ND4:** 10 runs (LogRAG-TG × 2 LLMs × 5 seeds)
- **RQ4 (tùy chọn):** 30 runs (ablation)
- **Tổng lớn:** 40 runs (tối thiểu), 70 runs (với RQ4)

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

## 6. Kết quả Mong đợi

### RQ1: Độ chính xác
- **LogFormer** đạt F1 cao nhất trên HDFS (0.975-0.985)
- **LogRAG-GPT** đạt Precision cao nhất trên BGL (0.90-0.95)
- **LightAD** đạt F1 rất cao trên HDFS (~0.998–0.999) và BGL với `semantics_match` (~0.96–0.97), nhưng biến thể count-vector Drain suy giảm mạnh trên BGL (~0.51) do template drift

### RQ2: Hiệu suất
- **LightAD** nhanh nhất (< 1s suy luận cho 86K mẫu)
- **LogFormer** chậm hơn 10-50× (yêu cầu GPU)
- **LogRAG-Mistral** chậm hơn 100-500× (4-bit vẫn chậm)
- **LogRAG-GPT** có độ trễ 5-10s/mẫu (nút cổ chai API)

### RQ3: Chi phí
- **LogRAG-GPT** có giá $100-200 cho tập test BGL (86K mẫu)
- **Mistral-7B-4bit** miễn phí trên Kaggle (nhưng thuê GPU ~$50 tương đương)
- **LightAD/LogFormer** có giá < $5 tổng

### RQ4: Tính ổn định
- **LightAD** (count-vector) giảm >30% trên Drain template chưa thấy (trong khi `semantics_match` theo tập từ giữ vững F1 nhờ trùng lặp từ vựng)
- **LogFormer** giảm 3-7%
- **LogRAG-GPT** giảm < 3% (hiểu biết ngữ nghĩa giúp)

### ND4: LogRAG-TG
- **Precision truy vấn** cải thiện 10-20%
- **Không gian tìm kiếm** giảm 50-80%
- **F1** cải thiện 2-5% (ý nghĩa thống kê)
- **Chi phí API** giảm 10-15%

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
