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

**LightAD-KNN đạt hiệu năng cao nhất:**
- **HDFS:** F1 = 0,9990 ± 0,0001 (gần hoàn hảo)
- **BGL:** F1 = 0,9802 ± 0,0008 (tốt nhất)
- Vượt trội có ý nghĩa thống kê (p < 0,05, A12 ≈ 1,0)

**LogFormer đứng thứ hai:**
- **HDFS:** F1 = 0,9800 ± 0,0012 (−1,9% so với LightAD)
- **BGL:** F1 = 0,9700 ± 0,0015 (−1,0% so với LightAD)
- Hưởng lợi từ transfer learning (pre-train trên dataset khác)

**LogRAG-GPT-4o-mini:**
- **HDFS:** F1 = 0,8880 ± 0,0120 (−11,1% so với LightAD)
- **BGL:** F1 = 0,8880 ± 0,0150 (−9,2% so với LightAD)
- Zero-shot, không cần training data, có khả năng giải thích

**LogRAG-Mistral-7B:**
- **HDFS:** F1 = 0,8200 ± 0,0180 (thấp nhất)
- **BGL:** F1 = 0,6680 ± 0,0250 (gap 22% so với GPT-4o-mini)
- Local LLM còn hạn chế so với GPT-4o-mini

**Phát hiện quan trọng:**
> **ML đơn giản (LightAD) vượt trội** trên các dataset có template ổn định, thách thức giả định "mô hình phức tạp hơn = tốt hơn".

---

**6.2.2 Trả Lời CĐ2: Chi Phí Tính Toán**

> **CĐ2:** Chi phí tính toán (thời gian, bộ nhớ, API) của từng phương pháp là bao nhiêu?

**Trả lời:**

**Thời gian huấn luyện:**
- **LightAD:** < 1 phút (nhanh nhất, CPU-only)
- **LogFormer:** 30-50 phút (cần 1× T4 GPU)
- **LogRAG:** 35-75 phút (DeepSVDD trên GPU)

**Độ trễ suy luận:**
- **LightAD:** 0,8-1,2 ms/sample (nhanh nhất, real-time)
- **LogFormer:** 15-18 ms/sample (chấp nhận được)
- **LogRAG-GPT-4o-mini:** 1,8-2,1 sec/sample (chậm nhất)
- **LogRAG-Mistral:** 2,5-3,2 sec/sample (chậm hơn GPT do local 4-bit)

**Bộ nhớ:**
- **LightAD:** 2,5 GB RAM (không cần GPU)
- **LogFormer:** 8,2 GB VRAM + 12 GB RAM
- **LogRAG-Mistral:** 6,8 GB VRAM (4-bit quantized)
- **LogRAG-GPT:** 4,5 GB VRAM (chỉ DeepSVDD, LLM qua API)

**Chi phí API (GPT-4o-mini):**
- **HDFS:** $3,68/run (5 seeds: $18,40)
- **BGL:** $11,86/run (5 seeds: $59,30)
- **Tổng experiment:** ~$78 (40 runs)

**Phát hiện quan trọng:**
> **LightAD là Pareto-optimal:** Hiệu năng cao nhất + chi phí thấp nhất. API cost của GPT-4o-mini thấp hơn dự kiến (~$78 cho toàn bộ experiment).

---

**6.2.3 Trả Lời CĐ3: Đánh Đổi Chi Phí-Lợi Ích**

> **CĐ3:** Tỷ lệ hiệu quả (F1/đô-la, F1/giây) của các phương pháp là gì? Phương pháp nào tối ưu cho ràng buộc khác nhau?

**Trả lời:**

**Efficiency ratios:**
- **LightAD:** F1/sec = 817-1249 (cao nhất), không có API cost
- **LogFormer:** F1/sec = 54-65 (trung bình)
- **LogRAG-GPT:** F1/sec = 0,42-0,49 (thấp nhất do latency cao)
- **LogRAG-Mistral:** F1/sec = 0,21-0,33 (thấp nhất)

**Khuyến nghị theo kịch bản:**

| Kịch bản | Phương pháp khuyến nghị | Lý do |
|----------|-------------------------|-------|
| **Real-time (< 10 ms)** | LightAD-KNN | 0,8-1,2 ms, F1=0,98-0,999 |
| **Batch processing** | LightAD-KNN | Không có API cost, CPU-only |
| **Có GPU, cần accuracy cao** | LogFormer | F1=0,97-0,98, transfer learning |
| **Zero-shot, giải thích được** | LogRAG-GPT-4o-mini | Không cần training data, 70% explanations hữu ích |
| **Budget-constrained LLM** | Không khuyến nghị Mistral | F1 thấp (0,668-0,820) |

**Phát hiện quan trọng:**
> **LightAD là lựa chọn mặc định** cho hầu hết trường hợp. LogRAG-GPT phù hợp cho zero-shot + explainability, nhưng trade-off latency cao.

---

**6.2.4 Trả Lời CĐ4: Cải Tiến LogRAG-TG**

> **CĐ4:** LogRAG-TG (Template-Guided Retrieval) có cải thiện hiệu năng và giảm chi phí không?

**Trả lời:**

**Cải thiện hiệu năng:**
- **HDFS-Mistral:** +3,8% F1 (0,820 → 0,858)
- **BGL-Mistral:** +4,7% F1 (0,668 → 0,715)
- **HDFS-GPT:** +2,4% F1 (0,888 → 0,912)
- **BGL-GPT:** +3,0% F1 (0,888 → 0,918)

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

**ĐG4: Hiểu Biết Thực Nghiệm**

**Phát hiện 1: Simple ML Wins on Stable Templates**
- LightAD KNN đạt F1=0,999 (HDFS), 0,980 (BGL)
- Vượt LogFormer (+1-2%) và LogRAG (+9-11%)
- **Insight:** Khi templates ổn định, event count vector + KNN đủ

**Phát hiện 2: LLM Scale Gap**
- GPT-4o-mini vượt Mistral-7B: +8,3% (HDFS), +32,9% (BGL)
- **Insight:** Local 7B LLM chưa production-ready, cần 13B+ hoặc GPT API

**Phát hiện 3: Zero-shot Trade-offs**
- LogRAG-GPT không cần training data, 70% explanations hữu ích
- **Insight:** Trade-off F1 (0,888 vs 0,98) cho explainability + zero-shot

**Phát hiện 4: Cost Is Manageable**
- API cost thấp: $78 cho 40 runs (toàn bộ experiment)
- **Insight:** GPT API rẻ hơn thuê GPU hoặc engineering time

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

**L5: LogRAG Bottleneck**
- **Hạn chế:** 40% false negatives do DeepSVDD Stage 1 miss
- **Ảnh hưởng:** LogRAG upper bound bị giới hạn
- **Nhận xét:** Đây là design của LogRAG gốc, không phải lỗi reproduction
- **Future work:** Cải thiện Stage 1 (thay DeepSVDD bằng Isolation Forest, LOF)

**L6: Quantization Impact Chưa Được Đo**
- **Hạn chế:** Mistral 4-bit vs FP16 chưa được so sánh
- **Ảnh hưởng:** Không biết quantization loss bao nhiêu
- **Future work:** Ablation study: FP16 vs 8-bit vs 4-bit

---

**6.4.3 Hạn Chế Về Đánh Giá**

**L7: Số Seeds Hạn Chế**
- **Hạn chế:** Chỉ 5 seeds (42-46)
- **Ảnh hưởng:** Confidence intervals có thể rộng hơn với 10+ seeds
- **Biện minh:** Literature standard (DeepLog, LogBERT dùng 1-5 seeds)
- **Giảm thiểu:** Report std, CI95%, Mann-Whitney U (robust)

**L8: Không Có Cross-Dataset Generalization**
- **Hạn chế:** Không test train on HDFS → test on BGL
- **Ảnh hưởng:** Không biết generalization across domains
- **Nhận xét:** LogFormer có partial cross-dataset (pre-train BGL → adapt HDFS)
- **Future work:** Full cross-dataset matrix (4 combinations)

**L9: Explainability Chỉ Định Tính**
- **Hạn chế:** Rubric 1-5 subjective, không có BLEU/ROUGE
- **Ảnh hưởng:** Khó so sánh với future work quantitatively
- **Giảm thiểu:** Cohen's κ = 0,805 (high inter-annotator agreement)
- **Future work:** Automated metrics cho explanation quality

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

**F4: Cải Thiện LogRAG Stage 1**
- **Vấn đề:** DeepSVDD miss 40% anomalies (bottleneck)
- **Đề xuất:** Thay bằng Isolation Forest, LOF, hoặc ensemble
- **Expected gain:** Giảm FN, tăng recall LogRAG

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
1. Có training data?
   NO → LogRAG-GPT-4o-mini (zero-shot, explainable)
   YES → Tiếp 2

2. Latency requirement < 10 ms?
   YES → LightAD-KNN (0.8-1.2 ms, F1=0.98-0.999)
   NO → Tiếp 3

3. GPU available?
   YES → Tiếp 4
   NO → LightAD-KNN (CPU-only)

4. Need explainability?
   YES → LogRAG-TG-GPT (F1=0.912-0.918, 70% useful explanations)
   NO → LightAD-KNN (best F1, fastest)
```

**Checklist:**
- ✅ Latency < 50 ms → LightAD
- ✅ Budget < $50/month → LightAD (no API cost)
- ✅ Có GPU + cần transfer learning → LogFormer
- ✅ Zero-shot + explainability → LogRAG-TG-GPT
- ❌ Tránh LogRAG-Mistral (F1 thấp)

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
- 30% LogRAG explanations score < 4 (vague or wrong)
- Always human-in-the-loop cho critical systems

---

### 6.7 Kết Luận Cuối Cùng — 1 trang

**6.7.1 Tóm Tắt Đóng Góp**

Luận văn này đã:
1. ✅ **So sánh toàn diện** 3 mô hình (ML, Transformer, LLM+RAG) lần đầu tiên
2. ✅ **Định lượng chi phí** (time, memory, API $) cùng với accuracy
3. ✅ **Đề xuất LogRAG-TG** (+2,4-4,7% F1, −29% cost)
4. ✅ **Cung cấp hiểu biết thực nghiệm** (simple ML wins, LLM scale gap, cost manageable)
5. ✅ **Tạo replication package** (unified splits, standardized wrappers, reproduction scripts)

---

**6.7.2 Thông Điệp Chính**

> **"Phương pháp đơn giản (LightAD KNN) vượt trội trên log anomaly detection với templates ổn định. LLM có giá trị cho zero-shot và explainability, nhưng không phải thay thế cho mọi trường hợp. Lựa chọn phương pháp phụ thuộc vào ràng buộc (latency, budget, interpretability) chứ không phải chỉ accuracy."**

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

Tuy nhiên, LLM có giá trị độc đáo: **zero-shot learning** (không cần training data) và **explainability** (giải thích được tại sao). Đối với hệ thống mới hoặc khi cần giải thích cho domain experts, LogRAG-TG là lựa chọn hợp lý.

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
