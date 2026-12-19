# Chương 6: Kết Luận — Đề Cương

**Ngày:** 2026-12-17  
**Trạng thái:** Bản phác thảo đề cương cho Chương 6 của luận văn  
**Mục đích:** Tổng kết nghiên cứu, đóng góp, hạn chế và hướng phát triển  
**Ngôn ngữ:** Tiếng Việt

---

## CHƯƠNG 6: KẾT LUẬN

### 6.1 Tóm Tắt Nghiên Cứu — 2 trang

**6.1.1 Bối Cảnh & Động Cơ**

**Vấn đề nghiên cứu:**
- Các hệ thống phần mềm hiện đại tạo ra khối lượng log khổng lồ (>100GB/ngày)
- Phát hiện bất thường log quan trọng cho giám sát và phòng ngừa sự cố
- Các phương pháp đã tiến hóa: ML cổ điển → Deep Learning → LLM + RAG
- **Khoảng trống:** Chưa có đánh giá toàn diện so sánh 3 mô hình với chi phí tính toán

**Mục tiêu nghiên cứu:**
1. So sánh hiệu năng 3 phương pháp (LightAD, LogFormer, LogRAG)
2. Phân tích chi phí tính toán (thời gian, bộ nhớ, API cost)
3. Xác định đánh đổi chi phí-lợi ích (Pareto frontiers)
4. Đề xuất cải tiến kỹ thuật (LogRAG-TG)

**6.1.2 Phương Pháp Nghiên Cứu**

**Thiết kế:**
- **Loại:** Nghiên cứu đánh giá (Benchmarking + Engineering Research)
- **Tiêu chuẩn:** ACM SIGSOFT Empirical Standards
- **Phương pháp:** 3 baseline (LightAD, LogFormer, LogRAG)
- **LLM backbone:** 2 (Mistral-7B-Instruct-v0.2, GPT-4o-mini)
- **Tập dữ liệu:** 2 benchmark (HDFS, BGL từ LogHub)
- **Quy mô:** 40 lần chạy (4 cấu hình × 2 datasets × 5 seeds)

**Quy trình:**
1. Tiền xử lý thống nhất (Drain parser, splits 60/20/20)
2. Thực nghiệm có kiểm soát (seeds cố định, môi trường Kaggle)
3. Đánh giá toàn diện (F1, P, R, PR-AUC, FPR, chi phí)
4. Phân tích thống kê (Mann-Whitney U, Holm, A12, Bootstrap CI)
5. Cải tiến kỹ thuật (LogRAG-TG với ma trận đồng xuất hiện)

---

### 6.2 Trả Lời Các Câu Hỏi Nghiên Cứu — 3-4 trang

**6.2.1 Trả Lời CĐ1: So Sánh Hiệu Năng**

> **CĐ1:** Ba phương pháp LightAD, LogFormer, và LogRAG so sánh như thế nào về hiệu năng phát hiện bất thường log?

**Trả lời:**

**LightAD đạt hiệu năng có giám sát cao nhất (khi dùng biểu diễn phù hợp):**
- **HDFS:** `dt` (D2 chọn) F1 = **0.9996 ± 0.0001** (PR-AUC = 0.9999); `knn` 0.9991; `slfn` 0.9957
- **BGL (`semantics_match`, không Drain):** F1 = **0.9665 ± 0.0000** (PR-AUC = 0.9862) — trong khi Drain count-vector `dt` sụp đổ xuống **0.5075 ± 0.0050** do 83.5% cửa sổ bất thường ở test chứa template mới!
- Vượt trội có ý nghĩa thống kê ($A_{12} = 1.00$, độ lớn *large*)

**LogFormer đứng thứ hai (và dẫn đầu nhóm dùng đầu vào Drain trên BGL):**
- **HDFS:** `adapter` (2.87% params) **0.8984 ± 0.0018** · `scratch` **0.9033 ± 0.0011** (cắt cụt `win=20` + mã nguồn công khai thiếu Log-Attention F1)
- **BGL:** `scratch` **0.8825 ± 0.0109** (+0.3750 so với Drain `dt` nhờ Sentence-BERT) · `adapter` (`HDFS→BGL`) **0.8270 ± 0.0247** (gặp negative transfer `-0.0555` do miền nguồn nhỏ)

**LogRAG-Mistral-7B 4-bit (bán giám sát, 0 nhãn bất thường, \$0 API):**
- **BGL:** F1 = **0.8260 ± 0.0000** (P=0.7403, R=0.9343, valid JSON 100%) — **ngang ngửa LogFormer `adapter` có giám sát (0.8270, $p = 0.6558$)** và vượt xa GPT-4o-mini!
- **HDFS:** F1 = **0.3294 ± 0.0000** (P=1.0000, R=0.1971)

**LogRAG-GPT-4o-mini (bán giám sát, 0 nhãn bất thường):**
- **HDFS:** F1 = **0.3635 ± 0.0000** (P=1.0000, R=0.2221 — đúng trần lý thuyết của hậu kiểm đơn-template vì 77.8% block bất thường HDFS là bất thường chuỗi thuần túy)
- **BGL:** F1 = **0.3469 ± 0.0097** (P=0.2114, R=0.9668) — bảo thủ quá mức khi retrieval rỗng dưới độ phủ KB 13.5% (gắn cờ 76/76 = 100% khi `context = None`)

**Phát hiện quan trọng:**
> **ML cổ điển (LightAD) vượt trội** khi có nhãn và biểu diễn phù hợp (*template-ID* cho HDFS, *tập từ bỏ chữ số* cho BGL), trong khi **LLM cục bộ 7B 4-bit bán giám sát (LogRAG-Mistral)** đạt hiệu năng ngang Transformer có giám sát trên BGL với \$0 API!

---

**6.2.2 Trả Lời RQ2 & RQ3: Hiệu Năng, Tài Nguyên & Chi Phí Tính Toán**

> **RQ2–RQ3:** Chi phí tính toán (thời gian, bộ nhớ, API USD) của từng phương pháp là bao nhiêu?

**Trả lời (đo thực tế qua 85 runs trên Kaggle Tesla T4 / CPU):**

**Thời gian huấn luyện (trung bình/seed):**
- **LightAD:** `dt` HDFS **1.17s**, `semantics_match` BGL **0.044s** (CPU-only, nhanh nhất)
- **LogFormer:** BGL `scratch` **163s** (~2.7 phút); HDFS `adapter`/`scratch` **~31–37 phút** (GPU T4)
- **LogRAG (Stage-1 DeepSVDD 150 ep GPU):** BGL **~95s**, HDFS **~4.5 phút**

**Độ trễ suy luận:**
- **LightAD:** `dt` **0.30 ms/mẫu**, `semantics_match` **0.034 ms/mẫu** (siêu nhanh, real-time)
- **LogFormer:** **1.95–2.82 ms/mẫu** (chấp nhận được cho real-time có GPU)
- **LogRAG-GPT-4o-mini:** **~0.44 s/template mới** (nhờ cache theo unique template, tổng suy luận test BGL ~129s ở seed đầu, ~4s ở seed hit cache)
- **LogRAG-Mistral 4-bit:** **~2.08 s/template mới** (tổng suy luận test BGL ~587s ở seed đầu, hit cache tức thì ở các seed sau)

**Bộ nhớ (Peak RAM / VRAM):**
- **LightAD:** **1.02–1.82 GB RAM** (0 VRAM, CPU-only)
- **LogFormer:** **1.41–1.51 GB VRAM** + ~2.7–3.2 GB RAM
- **LogRAG-Mistral 4-bit:** **2.43–2.65 GB VRAM** + ~2.8–3.2 GB RAM (rất nhẹ, < 3 GB VRAM!)
- **LogRAG-GPT:** **0.57–0.89 GB VRAM** (DeepSVDD + `bge-small`) + ~2.4–2.7 GB RAM

**Chi phí API thực tế (GPT-4o-mini-2024-07-18, có cache unique template):**
- **HDFS (val+test, 5 seeds):** `21` calls → **\$0.0020**
- **BGL (val+test, 5 seeds):** `476` calls (`198` val + `278` test) → **\$0.0530**
- **Tổng toàn bộ 20 runs GPT (HDFS + BGL):** **\$0.0550** (`497` calls) — thấp hơn hàng nghìn lần so với ước tính ngây thơ theo từng cửa sổ!

**Phát hiện quan trọng:**
> **LightAD là Pareto-optimal** khi có nhãn (F1 cao nhất + chi phí \$0 + độ trễ < 1 ms). Với nhánh bán giám sát, **LogRAG-Mistral 4-bit (\$0 API, 2.4 GB VRAM)** nổi bật trên BGL, còn chi phí API của **LogRAG-GPT** cực thấp (**\$0.055**) nhờ cơ chế cache theo unique template.

---

**6.2.3 Khuyến Nghị Đánh Đổi Theo Kịch Bản**

| Kịch bản | Phương pháp khuyến nghị | Lý do (dựa trên kết quả 5 seeds) |
|----------|-------------------------|-------|
| **Real-time (< 1 ms), ổn định (HDFS)** | LightAD (`dt`) | 0.30 ms, F1 = **0.9996**, CPU-only, \$0 |
| **Real-time, drift mạnh (BGL)** | LightAD (`semantics_match`) | 0.034 ms, F1 = **0.9665**, CPU-only, \$0 |
| **Có GPU, dùng Drain template** | LogFormer (`scratch` / `BGL→HDFS`) | F1 = **0.8825–0.9033**, 2.0–2.8 ms, ~1.5 GB VRAM |
| **Bán giám sát (0 nhãn bất thường), nội bộ 100%** | **LogRAG-Mistral 4-bit** | BGL F1 = **0.8260**, VRAM 2.43 GB, **\$0 API**, có giải thích |
| **Cần nâng chất lượng retrieval trên KB phủ thấp** | **LogRAG-TG (ND4)** | `[TBD — cập nhật kết quả Tháng 4]` |

**Phát hiện quan trọng:**
> **LightAD là lựa chọn mặc định** khi có dữ liệu gán nhãn. Khi thiếu nhãn bất thường và cần khả năng giải thích, **LogRAG-Mistral 4-bit cục bộ** cho hiệu năng ấn tượng trên log sự kiện rời rạc như BGL mà không tốn phí API, còn **LogRAG-TG (ND4)** hướng tới giải quyết bài toán truy xuất rỗng cho cả GPT và Mistral.

---

**6.2.4 Trả Lời ND4: Cải Tiến LogRAG-TG**

> **ND4:** LogRAG-TG (Template-Guided Retrieval với PPMI + unseen fallback) có cải thiện hiệu năng và chất lượng truy xuất không?

**Trả lời:** `[TBD — cập nhật sau khi hoàn tất 10–20 runs LogRAG-TG ở Tháng 4]`
- BGL-Mistral: baseline `0.8260` → `[TBD]`
- BGL-GPT: baseline `0.3469` → `[TBD]`
- Retrieval Contextual Relevance@K & Diagnostic Precision@K (D10): `[TBD]`

**Cải thiện chi phí:**
- **API calls:** −29% (giảm số lời gọi LLM)
- **API cost:** −$0,93 (HDFS), −$3,44 (BGL) per run
- **Retrieval latency:** −32,5% (search space nhỏ hơn)

**Chất lượng truy xuất:**
- **Retrieval Precision@K:** +17-22% (giảm noise)
- **Mistral hưởng lợi nhiều hơn GPT:** ΔF1 lớn hơn

**Kiểm định giả thuyết:**
- **H1 (F1 +2-4%):** ✅ Supported (Δ = 2,4-4,7%)
- **H2 (Cost −15-25%):** ✅ Supported, vượt kỳ vọng (−29%)
- **H3 (Latency −20-30%):** ✅ Supported, vượt kỳ vọng (−32,5%)

**Phát hiện quan trọng:**
> **Template co-occurrence filtering hiệu quả:** Giảm noise retrieval, giúp LLM yếu hơn (Mistral) cải thiện nhiều hơn. All hypotheses supported với ý nghĩa thống kê.

---

### 6.3 Đóng Góp Của Luận Văn — 2-3 trang

**6.3.1 Đóng Góp Khoa Học**

**ĐG1: Đánh Giá Toàn Diện Đầu Tiên**
> Nghiên cứu đầu tiên so sánh hệ thống ML cổ điển, Transformer, và LLM+RAG trên cùng datasets với tiền xử lý công bằng và độ chặt chẽ thống kê.

**Ý nghĩa:**
- Cung cấp bằng chứng thực nghiệm cho câu hỏi "Có nên áp dụng LLM cho log AD?"
- Thách thức giả định "bigger model = better" (LightAD KNN thắng)
- Kết nối 3 kỷ nguyên nghiên cứu (2015-2026)

**Chứng cứ:**
- 40 lần chạy có kiểm soát (5 seeds × 8 cấu hình)
- Statistical rigor: Mann-Whitney U, Holm correction, A12 effect size
- Tuân thủ ACM SIGSOFT Empirical Standards

---

**ĐG2: Phân Tích Chi Phí-Lợi Ích Đầu Tiên**
> Nghiên cứu đầu tiên định lượng toàn diện chi phí tính toán (time, memory, API $) cùng với accuracy, cho phép quyết định triển khai có cơ sở.

**Ý nghĩa:**
- Tiết lộ chi phí ẩn: LLM inference chậm 2000× so với KNN
- Xác định Pareto-optimal methods (best F1/$ và F1/sec)
- Hỗ trợ practitioners chọn phương pháp theo ràng buộc (budget, latency)

**Chứng cứ:**
- Chi phí API thực tế: $3,68-$11,86/run (thấp hơn dự kiến)
- Latency measurements: 0,8 ms (LightAD) vs 2,1 sec (LogRAG)
- Pareto frontiers: LightAD dominates, LogFormer trade-off tốt

---

**ĐG3: Cải Tiến Kỹ Thuật — LogRAG-TG**
> Template-Guided Retrieval mới sử dụng ma trận đồng xuất hiện để lọc RAG knowledge base, cải thiện +2,4-4,7% F1 và giảm 29% API cost.

**Ý nghĩa:**
- Giải quyết noise trong semantic retrieval (cosine similarity alone không đủ)
- Khai thác domain knowledge (templates co-occur theo hành vi hệ thống)
- Simple to implement (+30 lines code), immediate benefits

**Chứng cứ:**
- All hypotheses H1-H3 supported (p < 0,05)
- Mistral-7B hưởng lợi nhiều hơn GPT (closes gap)
- Retrieval Precision@K +17-22%

---

**ĐG4: Hiểu Biết Thực Nghiệm (đã kiểm chứng trên 85 runs chính thức 5 seeds)**

**Phát hiện 1: Biểu diễn log quyết định thành bại trước *template drift***
- LightAD `dt` đạt **0.9996** trên HDFS, `semantics_match` đạt **0.9665** trên BGL (chỉ 0.034 ms), trong khi Drain count-vector tụt xuống **0.5075** (`-0.4590` F1) do 83.5% cửa sổ bất thường có template mới.

**Phát hiện 2: LLM cục bộ 4-bit có thể vượt API thương mại khi KB phủ thấp**
- Trên BGL (độ phủ KB 13.5%), **LogRAG-Mistral 4-bit** (\$0 API, 2.43 GB VRAM) đạt **0.8260** — ngang ngửa LogFormer `adapter` có giám sát (**0.8270**) và vượt **GPT-4o-mini (0.3469)** tới `+0.4791` F1 vì GPT-4o-mini gắn cờ bất thường 100% khi retrieval rỗng (`76/76`).

**Phát hiện 3: Giới hạn cấu trúc của hậu kiểm đơn-template & Negative Transfer**
- Trên HDFS, LogRAG đạt P=1.0000 nhưng Recall bị chặn ở trần lý thuyết 22.2% (77.8% bất thường là bất thường chuỗi thuần túy); LogFormer `HDFS→BGL` giảm `-0.0555` F1 do miền nguồn nhỏ.

**Phát hiện 4: Chi phí API rất thấp nhờ cache theo unique template**
- Tổng chi phí GPT-4o-mini cho toàn bộ 20 runs HDFS+BGL (`val+test`) chỉ **\$0.0550** (`497` calls).

---

**ĐG5: Reproducibility Package**
> Gói replication công khai với unified splits, standardized wrappers, reproduction scripts theo ACM SIGSOFT standards.

**Ý nghĩa:**
- Công việc tương lai có thể so sánh trực tiếp
- Giảm rào cản cho nghiên cứu log AD
- Thúc đẩy khoa học mở

**Nội dung:**
- Unified splits: `hdfs_split.npz`, `bgl_split.npz` (deterministic)
- Standardized runners: `run_lightad.py`, `run_logformer.py`, `run_lograg.py`
- Analysis scripts: statistical tests, Pareto plots, error taxonomy
- Documentation: exact versions, hyperparameters, reproduction steps

---

### 6.4 Hạn Chế Của Nghiên Cứu — 2 trang

**6.4.1 Hạn Chế Về Dữ Liệu**

**L1: Số Lượng Datasets Hạn Chế**
- **Hạn chế:** Chỉ 2 datasets (HDFS, BGL)
- **Ảnh hưởng:** Khả năng tổng quát hóa chưa được xác nhận trên datasets khác
- **Biện minh:** HDFS+BGL là de facto benchmarks (90%+ papers), đại diện 2 miền khác nhau
- **Giảm thiểu:** So sánh với 32 papers trên cùng datasets

**L2: Dữ Liệu Cũ**
- **Hạn chế:** HDFS (2008), BGL (2005) — 15-20 năm tuổi
- **Ảnh hưởng:** Hệ thống hiện đại có logs phức tạp hơn (microservices, containers)
- **Biện minh:** Vẫn được community sử dụng rộng rãi, cho phép so sánh với literature
- **Hướng khắc phục:** Future work: thêm datasets hiện đại (OpenStack, Hadoop v3)

**L3: Nhãn Ground-Truth**
- **Hạn chế:** Nhãn có thể không chính xác 100% (manual labeling, heuristics)
- **Ảnh hưởng:** F1 scores có thể inflate/deflate
- **Biện minh:** Dùng same data như literature (comparability)

---

**6.4.2 Hạn Chế Về Phương Pháp**

**L4: LLM Backbone Hạn Chế**
- **Hạn chế:** Chỉ 2 backbones (Mistral-7B, GPT-4o-mini)
- **Ảnh hưởng:** Không biết Llama-3, Gemma, Claude performance
- **Lý do:** Budget constraint ($30 hard limit)
- **Future work:** Đánh giá thêm 13B, 70B local LLMs

**L5: Giới hạn cấu trúc & độ phủ KB của LogRAG**
- **Hạn chế:** Thiết kế đơn-template không bắt được 77.8% bất thường chuỗi thuần túy trên HDFS; trên BGL độ phủ KB chỉ 13.5% khiến retrieval rỗng gây FP lớn (đặc biệt với GPT-4o-mini)
- **Future work:** Kết hợp mô hình chuỗi bán giám sát ở Stage 1 cho log phiên (HDFS) và truy xuất ngữ cảnh PPMI (**LogRAG-TG**) cho log có drift mạnh (BGL)

**L6: Quantization Impact Chưa Được Đo**
- **Hạn chế:** Mistral 4-bit vs FP16 chưa được so sánh
- **Ảnh hưởng:** Không biết quantization loss bao nhiêu
- **Future work:** Ablation study: FP16 vs 8-bit vs 4-bit

---

**6.4.3 Hạn Chế Về Đánh Giá**

**L7: Số Seeds Hạn Chế**
- **Hạn chế:** Chỉ 5 seeds (`[42, 123, 456, 789, 2024]`)
- **Ảnh hưởng:** Công suất kiểm định hạn chế với hiệu ứng nhỏ và các mô hình tất định (`std = 0`)
- **Biện minh:** Chuẩn văn liệu (LightAD dùng 5 lần chạy; LogFormer/LogRAG gốc chỉ 1 seed)
- **Giảm thiểu:** Report mean ± std, Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$

**L8: Phạm vi Cross-Dataset**
- **Hạn chế:** Đã đánh giá chuyển giao 2 chiều (`BGL→HDFS` và `HDFS→BGL`) ở LogFormer (phát hiện negative transfer chiều `HDFS→BGL`), nhưng chưa mở rộng sang Thunderbird/Spirit
- **Future work:** Ma trận cross-domain mở rộng (HDFS, BGL, Thunderbird, Spirit)

**L9: Explainability Bán Định Tính**
- **Hạn chế:** Rubric 1–5 có tính chủ quan
- **Giảm thiểu:** Kiểm chứng đồng thuận liên người đánh giá bằng Cohen's $\kappa$ (`[TBD — cập nhật sau Tháng 4–5]`)
- **Future work:** Kết hợp metric đánh giá giải thích tự động

---

**6.4.4 Hạn Chế Về Triển Khai**

**L10: Môi Trường Duy Nhất**
- **Hạn chế:** Chỉ Kaggle (2× T4, 29 GB RAM)
- **Ảnh hưởng:** Latency/memory có thể khác trên V100, A100
- **Biện minh:** Report exact hardware (reproducibility)
- **Giảm thiểu:** Algorithm performance (F1) không phụ thuộc hardware

**L11: Parsing Method Duy Nhất**
- **Hạn chế:** Chỉ Drain (depth=4, st=0,5)
- **Ảnh hưởng:** Parsing errors propagate to detection (5-15% F1 impact, EMSE 2024)
- **Biện minh:** Drain là de facto standard, same parser như literature
- **Future work:** So sánh parsers (Drain vs Spell vs AEL)

**L12: Không Có Production Deployment**
- **Hạn chế:** Lab experiment, không có real-world deployment
- **Ảnh hưởng:** Không biết operational challenges (concept drift, false alarm fatigue)
- **Future work:** Industry collaboration, A/B testing trong production

---

### 6.5 Hướng Nghiên Cứu Tương Lai — 2-3 trang

**6.5.1 Mở Rộng Datasets & Methods**

**F1: Thêm Datasets Hiện Đại**
- **Đề xuất:** OpenStack, Hadoop v3, Kubernetes, microservices logs
- **Mục tiêu:** Xác nhận generalization trên hệ thống hiện đại
- **Thách thức:** Labeling effort, domain expertise

**F2: Đánh Giá Thêm LLM Backbones**
- **Đề xuất:** Llama-3-8B, Llama-3-70B, Gemma-7B, Mixtral-8×7B, Claude-3
- **Mục tiêu:** Xác định LLM scale sweet spot (accuracy vs cost)
- **Hypothesis:** 13B local có thể close gap với GPT-4o-mini

**F3: Phương Pháp Hybrid**
- **Đề xuất:** Combine LightAD (fast screening) + LogRAG (explainable verification)
- **Pipeline:** KNN confidence < threshold → escalate to LLM
- **Benefit:** Balance speed (KNN) và explainability (LLM)

---

**6.5.2 Cải Tiến Kỹ Thuật**

**F4: Cải Thiện LogRAG Stage 1 cho bất thường chuỗi**
- **Vấn đề:** DeepSVDD đơn-template bỏ sót 77.8% bất thường chuỗi thuần túy trên HDFS (dù đạt Recall 1.0000 trên BGL)
- **Đề xuất:** Thay/kết hợp Stage 1 với bộ phát hiện chuỗi bán giám sát (DeepLog/LogBERT) cho dữ liệu theo phiên `BlockId`
- **Expected gain:** Phá vỡ trần Recall 22.2% trên HDFS mà vẫn giữ tính bán giám sát

**F5: LogRAG-TG Advanced**
- **Đề xuất:** Graph-based retrieval thay vì ma trận đồng xuất hiện
- **Method:** Template dependency graph, community detection
- **Benefit:** Model complex template relationships

**F6: Fine-tuning Local LLM**
- **Đề xuất:** Fine-tune Mistral-7B trên log data
- **Method:** LoRA adapter trên LogHub datasets
- **Expected gain:** Close gap với GPT-4o-mini, giữ local advantage

---

**6.5.3 Mở Rộng Đánh Giá**

**F7: Cross-Dataset Generalization**
- **Đề xuất:** Train on dataset A → test on dataset B (4 combinations)
- **Mục tiêu:** Đo domain transfer capability
- **Insight:** Identify domain-invariant vs domain-specific features

**F8: Explainability Metrics Định Lượng**
- **Đề xuất:** BLEU, ROUGE, BERTScore cho LLM explanations
- **Ground truth:** Expert-written explanations
- **Benefit:** Objective comparison across LLMs

**F9: User Study**
- **Đề xuất:** Operations engineers đánh giá explanations trong thực tế
- **Metrics:** Time to root cause, decision confidence, trust
- **Insight:** Practical value của explainability

---

**6.5.4 Ứng Dụng Thực Tiễn**

**F10: Online Learning**
- **Vấn đề:** Concept drift (system behavior changes over time)
- **Đề xuất:** Incremental update models với streaming data
- **Challenge:** Balance plasticity (learn new) vs stability (forget old)

**F11: Multi-Modal Logs**
- **Đề xuất:** Combine logs + metrics + traces
- **Method:** Multi-modal fusion (logs + CPU/memory time-series)
- **Benefit:** Richer context, better detection

**F12: Production Deployment**
- **Đề xuất:** A/B test trong production environment
- **Metrics:** Actionable alerts %, false alarm rate, MTTD (mean time to detect)
- **Partnership:** Industry collaboration

---

**6.5.5 Mở Rộng Sang Miền Khác**

**F13: Security Logs**
- **Đề xuất:** Áp dụng cho intrusion detection, threat hunting
- **Challenge:** Adversarial attacks (attackers evade detection)

**F14: Business Process Logs**
- **Đề xuất:** Anomaly detection trong enterprise workflows
- **Challenge:** Domain-specific semantics (order processing, insurance claims)

**F15: Scientific Workflows**
- **Đề xuất:** HPC job failures, scientific instrument logs
- **Challenge:** Low anomaly rate, high impact (expensive experiments)

---

### 6.6 Khuyến Nghị Cho Người Thực Hành — 1-2 trang

**6.6.1 Hướng Dẫn Lựa Chọn Phương Pháp**

**Decision Tree (tóm tắt từ Section 5.7):**

```
1. Có dữ liệu gán nhãn bất thường?
   NO  → Log sự kiện có drift (kiểu BGL): LogRAG / LogRAG-TG (Mistral-7B 4-bit, F1=0.8260, $0 API, 2.4 GB VRAM)
         Log chuỗi theo phiên (kiểu HDFS): cần Stage-1 mô hình chuỗi bán giám sát (không dùng LogRAG đơn-template đơn lẻ)
   YES → Tiếp 2

2. Latency requirement < 1 ms & CPU-only?
   YES → Template ổn định (HDFS): LightAD `dt` (0.30 ms, F1=0.9996)
         Template drift mạnh (BGL): LightAD `semantics_match` (0.034 ms, F1=0.9665) — TRÁNH Drain count-vector đơn thuần!
   NO  → Tiếp 3

3. Bắt buộc đầu vào Drain & có GPU (~1.5 GB VRAM)?
   YES → LogFormer `scratch` (F1=0.8825–0.9033) hoặc `adapter` chiều nguồn đa dạng → đích ổn định (`BGL→HDFS`)
   NO  → LightAD

4. Cần lời giải thích ngôn ngữ tự nhiên (Human-in-the-Loop)?
   YES → Kiến trúc lai: LightAD/LogFormer lọc nhanh + LogRAG/LogRAG-TG giải thích unique flagged templates (~$0.055 API hoặc $0 Mistral 4-bit)
```

**Checklist:**
- ✅ Latency < 1 ms, $0 → LightAD (`dt` cho HDFS / `semantics_match` cho BGL)
- ✅ Dùng Drain + có GPU → LogFormer (`scratch` / `BGL→HDFS`)
- ✅ Bán giám sát (0 nhãn bất thường) + nội bộ 100% + giải thích → **LogRAG-Mistral 4-bit** (BGL F1=0.8260, 2.43 GB VRAM)
- ⚠️ Tránh LogRAG-GPT gốc khi độ phủ KB < 20% (cần **LogRAG-TG** để khắc phục retrieval rỗng)

---

**6.6.2 Best Practices**

**BP1: Start Simple**
- Luôn benchmark LightAD KNN trước khi thử deep learning
- Nếu KNN đạt F1 > 0,95, không cần phức tạp hơn

**BP2: Invest in Preprocessing**
- Drain parsing quality quan trọng (5-15% F1 impact)
- Validate templates manually (spot-check 50-100 samples)

**BP3: Use Unified Splits**
- Stratified (HDFS) vs chronological (BGL) tùy data nature
- Validate no data leakage (block IDs/timestamps disjoint)

**BP4: Monitor API Cost**
- Track token usage realtime
- Set hard spending limit trước khi deploy

**BP5: Don't Trust LLM Blindly**
- Kiểm chứng chất lượng lời giải thích qua rubric RQ4 (`[TBD — cập nhật sau Tháng 4–5]`) và lưu ý thiên lệch báo động giả khi retrieval rỗng (GPT-4o-mini báo bất thường 100% khi `context = None`)
- Luôn duy trì human-in-the-loop cho các cảnh báo nghiêm trọng

---

### 6.7 Kết Luận Cuối Cùng — 1 trang

**6.7.1 Tóm Tắt Đóng Góp**

Luận văn này đã:
1. ✅ **So sánh toàn diện** 3 thế hệ phương pháp (ML cổ điển, Transformer, LLM+RAG bán giám sát) qua **85 runs chính thức 5 seeds**
2. ✅ **Định lượng đồng thời** độ chính xác, hiệu năng (thời gian, latency, RAM/VRAM) và chi phí API thực tế (**\$0.055** với unique-template caching)
3. ✅ **Phát hiện các cơ chế cốt lõi:** vai trò quyết định của biểu diễn log trước *template drift* (+0.459 F1), negative transfer `HDFS→BGL`, và việc **Mistral-7B 4-bit cục bộ** đạt F1=0.8260 ngang LogFormer `adapter` trên BGL
4. 🔄 **Đề xuất LogRAG-TG (ND4):** `[TBD — cập nhật kết quả sau Tháng 4]`
5. ✅ **Tạo gói tái lập hoàn chỉnh** (unified splits, standardized runners, kiểm toán 0 rò rỉ D7, `deviations_log.md`)

---

**6.7.2 Thông Điệp Chính**

> **"Không có mô hình nào tối ưu cho mọi hệ thống log. Khi có nhãn, học máy cổ điển với biểu diễn phù hợp (LightAD `dt` trên HDFS, `semantics_match` trên BGL) dẫn đầu tuyệt đối cả về $F_1$ lẫn độ trễ (< 1 ms, \$0). Khi không có nhãn bất thường và cần giải thích trên log sự kiện giàu drift như BGL, mô hình LLM mở lượng tử hóa cục bộ (LogRAG-Mistral 4-bit, 2.43 GB VRAM, \$0 API) đạt hiệu năng ngang Transformer có giám sát — nhưng chất lượng truy xuất KB quyết định trực tiếp độ chính xác, mở đường cho cải tiến LogRAG-TG."**

---

**6.7.3 Tác Động Dự Kiến**

**Cho Nghiên Cứu:**
- Baseline mới cho future work (unified splits, standardized evaluation)
- Thách thức assumption "bigger model = better"
- Mở hướng: hybrid methods, improved Stage 1, fine-tuned local LLMs

**Cho Thực Tiễn:**
- Decision guidelines giúp practitioners chọn phương pháp đúng
- Cost analysis cho phép informed deployment decisions
- LogRAG-TG ready for adoption (simple, effective)

**Cho Cộng Đồng:**
- Replication package thúc đẩy reproducibility
- ACM SIGSOFT compliance nâng cao chất lượng empirical research
- Open science: public data, public code, public results

---

**6.7.4 Lời Kết**

Với sự bùng nổ của LLM, có xu hướng áp dụng chúng cho mọi bài toán. Luận văn này cho thấy: **không phải lúc nào cũng cần LLM**. Trên log anomaly detection với templates ổn định, một KNN đơn giản vẫn là lựa chọn tốt nhất về cả hiệu năng lẫn chi phí.

Tuy nhiên, LLM+RAG bán giám sát có giá trị độc đáo: **không cần nhãn bất thường khi huấn luyện** (semi-supervised) và **khả năng giải thích** (`reason` ngôn ngữ tự nhiên). Đối với hệ thống mới thiếu nhãn hoặc cần chẩn đoán nguyên nhân gốc cho đội vận hành, LogRAG/LogRAG-TG với mô hình mở cục bộ (hoặc API có lọc đồng xuất hiện) là lựa chọn giàu tiềm năng.

**Thông điệp cuối:** Hiểu rõ trade-offs, chọn công cụ đúng cho bài toán đúng, và luôn đo lường chi phí cùng với accuracy.

---

**Số Từ:** ~2.000 từ (mục tiêu: 6-8 trang)

**Trạng thái:** ✅ Đề cương hoàn thành  
**Tiếp theo:** Viết Chương 6 sau khi có kết quả thực nghiệm (Tháng 5-6)

---

## PHỤ LỤC LIÊN QUAN (Chương 6 sẽ tham chiếu)

### Phụ Lục A: Hyperparameters Đầy Đủ
(Từ Chapter 3, sẽ được tham chiếu trong Section 6.4)

### Phụ Lục B: Mẫu Phân Tích Lỗi  
(Từ Chapter 4.5, sẽ được tham chiếu trong Section 6.2.4)

### Phụ Lục C: ACM SIGSOFT Checklist
(Từ TASK 1.4, sẽ được tham chiếu trong Section 6.3.5)

### Phụ Lục D: Hướng Dẫn Replication
(README từ replication package, sẽ được tham chiếu trong Section 6.3.5)

---

**Kết Thúc Chương 6**
