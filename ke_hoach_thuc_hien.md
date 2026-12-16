# KẾ HOẠCH THỰC HIỆN LUẬN VĂN THẠC SĨ (CHI TIẾT 6 THÁNG)

> **📌 Lưu ý quan trọng:**  
> - File này là **overview** cho con người đọc và theo dõi tiến độ tổng thể  
> - Để agents/AI assistants thực hiện: xem [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md)  
> - File agent-executable có: input/output rõ ràng, code mẫu, acceptance criteria, verification steps

---

## TỔNG QUAN

```mermaid
gantt
    title Kế hoạch 6 tháng — Luận văn LogAD Benchmark (3 phương pháp × 2 datasets)
    dateFormat  YYYY-MM
    axisFormat  %b

    section Giai đoạn 1
    Tổng quan tài liệu + Thu thập dữ liệu    :g1, 2027-01, 1M

    section Giai đoạn 2
    Taxonomy + Môi trường thực nghiệm         :g2, after g1, 1M

    section Giai đoạn 3
    Tái lập + Mở rộng baselines              :g3, after g2, 1M

    section Giai đoạn 4
    Benchmark chính (RQ1 + RQ2 + RQ3)        :g4, after g3, 1M

    section Giai đoạn 5
    Phân tích sâu (RQ4)                      :g5, after g4, 1M

    section Giai đoạn 6
    Viết + Hoàn thiện                         :g6, after g5, 1M
```

**Kế hoạch chi tiết thực hiện đề cương:**
- 3 phương pháp đại diện (LightAD, LogFormer, LogRAG với Mistral-7B-Instruct-v0.2 và GPT-4o-mini)
- 2 datasets chuẩn (HDFS_v1, BGL)
- 4 Research Questions (RQ1-RQ4)
- Phần cứng: Kaggle Notebooks (2× NVIDIA Tesla T4, 4-core CPU, 29GB RAM, 20GB disk, 12h session)
- Xử lý bất định: 5 seeds (42-46), Mann-Whitney U test
- 6 tháng thực hiện (01/2027 - 06/2027)

---

## GIAI ĐOẠN 1: TỔNG QUAN TÀI LIỆU VÀ THU THẬP DỮ LIỆU (Tháng 1)

_Tương ứng với T1 trong đề cương: ND1 — Dữ liệu log và phân tích log_

### Tuần 1-2: Nghiên cứu tài liệu chuyên sâu

| # | Task | Output |
|---|---|---|
| 1.1 | Đọc kỹ 3 bài báo gốc (LightAD, LogFormer, LogRAG) | Bảng tóm tắt cho mỗi bài: kiến trúc, data, metric, kết quả, hạn chế |
| 1.2 | Đọc ≥30 bài báo liên quan (DeepLog, LogAnomaly, LogRobust, LogBERT, CoLog, Logs2Graph, SemPCA, PLELog, etc.) | Bảng tổng hợp ≥30 bài báo |
| 1.3 | Nghiên cứu về bản chất dữ liệu log: semi-structured, non-stationary, high-velocity | Tổng hợp đặc điểm dữ liệu log |
| 1.4 | Nghiên cứu ACM SIGSOFT Empirical Standards | Checklist cho thiết kế thực nghiệm |

### Tuần 3: Thu thập dữ liệu và xây dựng pipeline

| # | Task | Output |
|---|---|---|
| 1.5 | Tải datasets từ LogHub: HDFS_v1 (575K blocks), BGL (4.7M dòng) | Raw data files |
| 1.6 | Xây dựng pipeline log parsing bằng Drain (depth=4, similarity=0.5) làm baseline chung | Drain parser hoàn chỉnh cho unified splits |
| 1.7 | Phân tích thống kê mô tả: số lượng sự kiện, tỷ lệ bất thường (~2.93% HDFS_v1), phân phối template | Bảng phân tích đặc điểm 2 datasets |
| 1.8 | So sánh đặc điểm HDFS_v1 (fault injection, block-based, stratified split 80/10/10) vs. BGL (natural errors, time-based, chronological split 70/15/15) | Comparative analysis với giao thức chia dữ liệu |

### Tuần 4: Xác định RQ và viết Chương 1-2 (nháp)

| # | Task | Output |
|---|---|---|
| 1.9 | Hoàn thiện 4 RQ: RQ1 (hiệu quả), RQ2 (chi phí), RQ3 (trade-off), RQ4 (phân tích lỗi) | RQ document được duyệt |
| 1.10 | Viết bản nháp Chương 1 (Giới thiệu) | ~15-20 trang |
| 1.11 | Viết bản nháp Chương 2 (Cơ sở lý thuyết — Phần dữ liệu log) | ~10-12 trang |
| 1.12 | Trình người hướng dẫn duyệt RQ + pipeline | Feedback → điều chỉnh |

> **Deliverable (T1):** Bảng tổng hợp ≥30 bài báo; Bảng phân tích đặc điểm 2 dataset; Pipeline tiền xử lý log hoàn chỉnh; Bản nháp Chương 1–2

---

## GIAI ĐOẠN 2: HỆ THỐNG HÓA PHÁT HIỆN BẤT THƯỜNG VÀ THIẾT LẬP MÔI TRƯỜNG (Tháng 2)

_Tương ứng với T2 trong đề cương: ND2 — Phát hiện bất thường trên dữ liệu log_

### Tuần 1-2: Hệ thống hóa khung khái niệm

| # | Task | Output |
|---|---|---|
| 2.1 | Định nghĩa chính xác "bất thường" (anomaly vs. fault vs. failure) | Khung định nghĩa |
| 2.2 | Phân loại 3 dạng bất thường: point, collective, contextual | Bảng phân loại |
| 2.3 | Hệ thống hóa các hướng tiếp cận: supervised, semi-supervised, unsupervised | Taxonomy approaches |
| 2.4 | Xây dựng taxonomy các họ kỹ thuật: ML cổ điển, Deep Learning, LLM-RAG | Bảng taxonomy anomaly detection |
| 2.5 | Viết phần Chương 2 (tiếp) — Phát hiện bất thường | ~10-12 trang |

### Tuần 3: Cài đặt môi trường thực nghiệm

| # | Task | Output |
|---|---|---|
| 2.6 | Tạo virtual environment chung (Python 3.10, Ubuntu 22.04) | env config |
| 2.7 | Cài đặt dependencies: PyTorch 2.1, transformers 4.36, scikit-learn 1.4, bitsandbytes | `requirements.txt` |
| 2.8 | Thiết lập Kaggle Notebooks (2× Tesla T4, Python 3.10, PyTorch 2.1, CUDA 11.8) | Kaggle environment ready |
| 2.9 | Setup Mistral-7B-Instruct-v0.2 (4-bit quantized, ~4.5GB VRAM) + OpenAI API key (GPT-4o-mini) | LLM ready |
| 2.10 | Test môi trường với dummy runs (5 seeds: 42-46) | Verification report |

### Tuần 4: Viết Chương 3 (bản nháp)

| # | Task | Output |
|---|---|---|
| 2.11 | Viết Chương 3 (Phương pháp nghiên cứu): pipeline, giao thức thực nghiệm, RQ | ~15-20 trang |
| 2.12 | Mô tả chi tiết quy trình thực nghiệm end-to-end (5 bước) | Methodology document |
| 2.13 | Mô tả kiểm soát công bằng: phần cứng, seed, hyperparameters | Experimental protocol |
| 2.14 | Trình người hướng dẫn duyệt Chương 2 (hoàn chỉnh) + Chương 3 (nháp) | Feedback → điều chỉnh |

> **Deliverable (T2):** Bảng taxonomy anomaly detection; Khung khái niệm hoàn chỉnh; Môi trường thực nghiệm sẵn sàng; Bản nháp Chương 3

---

## GIAI ĐOẠN 3: TÁI LẬP BASELINES VÀ MỞ RỘNG PIPELINE (Tháng 3)

_Tương ứng với T3 trong đề cương: ND3 (a) — Tái lập và mở rộng_

### Tuần 1: Tái lập baseline 1-2

| # | Task | Output | Rủi ro |
|---|---|---|---|
| 3.1 | **LightAD:** Fix hardcoded paths; chạy với Drain baseline + hỗ trợ tối ưu riêng feature engineering; chạy 5 seeds | Kết quả trên HDFS_v1, BGL (5 runs) | Thấp — code đơn giản |
| 3.2 | **LogFormer:** Drain parsing baseline + tối ưu riêng (similarity threshold, embedding); train với 5 seeds | Pre-train + adapter tune results (5 runs) | Trung bình — cần GPU |
| 3.3 | Xây dựng unified splits: HDFS_v1 (80/10/10 stratified by Block ID, seed=42); BGL (70/15/15 chronological) | `split_data.py` + hdfs_split.npz, bgl_split.npz |

### Tuần 2: Tái lập baseline 3

| # | Task | Output | Rủi ro |
|---|---|---|---|
| 3.4 | **LogRAG:** Setup Mistral-7B-Instruct-v0.2 (4-bit local); xây dựng KB chỉ từ train+val; config retrieval metadata (cosine similarity, số retrieved samples) | DeepSVDD + RAG results trên BGL + HDFS_v1 | Cao — GPU, KB construction |
| 3.5 | Kiểm soát rò rỉ dữ liệu: KB không chứa test set, ghi metadata retrieval | Reproduction report + data leak control |  |
| 3.6 | Xây dựng evaluation scripts thống nhất (P/R/F1/PR-AUC/FPR) chạy 5 seeds | `evaluate.py` |

> [!WARNING]
> **Dự phòng:** Nếu LogRAG không thể tái lập sau 1.5 tuần, giảm xuống 2 phương pháp và báo cáo lý do.

### Tuần 3: Mở rộng và ablation study

| # | Task | Chi tiết kỹ thuật | Output |
|---|---|---|---|
| 3.7 | **Ablation study:** So sánh Drain baseline vs. tối ưu riêng mỗi phương pháp | Chạy cả 2 cấu hình (baseline + optimized) | Ablation study report |
| 3.8 | Validation kết quả baseline vs. optimized | Kiểm tra độ lợi từ tối ưu riêng; định lượng improvement | Validation report |

### Tuần 4: Validation chạy sơ bộ

| # | Task | Output |
|---|---|---|
| 3.9 | Chạy **tất cả 3 phương pháp** trên **tất cả 2 datasets** với **5 seeds** | 3×2×5 = 30 runs |
| 3.10 | Kiểm tra sanity: kết quả có hợp lý? Có bug? mean±std | Bug report + fixes |
| 3.11 | Đối chiếu kết quả với bài báo gốc | Comparison report |
| 3.12 | Document code changes + ablation results + RAG metadata | Technical documentation |

> **Deliverable (T3):** Unified splits (hdfs_split.npz, bgl_split.npz); 3 baselines + Mistral-7B 4-bit; Tối ưu riêng preprocessing; RAG KB (train+val) + metadata; 6×5 seeds chạy thông; Reproduction Report + Ablation study

---

## GIAI ĐOẠN 4: CHẠY BENCHMARK CHÍNH (RQ1 + RQ2 + RQ3) (Tháng 4)

_Tương ứng với T4 trong đề cương: ND3 (b) — Benchmark hiệu quả và chi phí_

### Tuần 1-2: RQ1 — Hiệu quả phát hiện

| # | Task | Output |
|---|---|---|
| 4.1 | Chạy chính thức 3 phương pháp × 2 datasets × nhiều lần (seed cố định) | Raw results |
| 4.2 | Tính **Precision, Recall, F1-score, PR-AUC, FPR** cho mỗi run | Metrics tables |
| 4.3 | Tính trung bình ± std | Summary tables |
| 4.4 | Tạo bảng benchmark chéo (3 × 2 × metrics) | **Bảng RQ1 chính** |

### Tuần 3: RQ2 — Chi phí tính toán (với xử lý bất định)

| # | Task | Output |
|---|---|---|
| 4.5 | Đo **thời gian huấn luyện** (wall-clock time, mean±std qua 5 runs) | Training time table |
| 4.6 | Đo **độ trễ suy luận** (warmup 10 samples + đo 100 samples, 95th percentile, ms) | Inference latency table |
| 4.7 | Đo **throughput** (samples/second) | Throughput table |
| 4.8 | Đo **bộ nhớ đỉnh** GPU (VRAM) + RAM (nvidia-smi polling 0.1s / psutil) | Memory table |
| 4.9 | Kiểm định **Mann-Whitney U test** (α=0.05) cho sự khác biệt có ý nghĩa | Statistical test results |

### Tuần 4: RQ3 — Đánh đổi hiệu năng-chi phí + visualizations

| # | Task | Output |
|---|---|---|
| 4.10 | Phân tích **Pareto trade-off** giữa ML cổ điển, Transformer, LLM-RAG | Analysis report |
| 4.11 | Tạo biểu đồ **F1 vs. Latency** (scatter plot với error bars) | Figure |
| 4.12 | Tạo biểu đồ **F1 vs. Memory** (scatter plot với error bars) | Figure |
| 4.13 | Tính **efficiency ratio** (F1/latency, F1/memory) với CI 95% | Efficiency metrics |
| 4.14 | Tạo radar chart / bar chart so sánh 3 phương pháp | Figure |
| 4.15 | Phân tích sơ bộ kết quả RQ1-RQ3 | Analysis draft |

> **Deliverable (T4):** Bảng benchmark RQ1 (P/R/F1/PR-AUC/FPR, mean±std); RQ2 chi phí (độ trễ 95th, RAM/VRAM); Kiểm định Mann-Whitney U; Efficiency ratio; Biểu đồ Pareto trade-off

---

## GIAI ĐOẠN 5: PHÂN TÍCH SÂU (RQ4) VÀ ĐỀ XUẤT CẢI TIẾN (Tháng 5)

_Tương ứng với T5 trong đề cương: ND3 (c) — Phân tích lỗi và khả năng giải thích + ND4 — Đề xuất cải tiến LogRAG-TG_

### Tuần 1-2: Thiết kế, cài đặt và thử nghiệm LogRAG-TG

| # | Task | Output |
|---|---|---|
| 5.1 | Phân tích điểm yếu LogRAG từ kết quả benchmark (retrieval noise, API cost) | Analysis report |
| 5.2 | Thiết kế template co-occurrence matrix từ training data | Co-occurrence matrix (scipy.sparse) |
| 5.3 | Cài đặt template-aware filtering cho LogRAG pipeline | Modified LogRAG code |
| 5.4 | Chạy thử nghiệm LogRAG-TG trên HDFS_v1 và BGL với 2 LLM (Mistral, GPT-4o-mini) | Experiment results |
| 5.5 | Đo metrics: F1, precision@K, latency, API cost | Metrics table |
| 5.6 | Ablation study: pure semantic vs. pure template vs. hybrid | Ablation results |
| 5.7 | Statistical test (Mann-Whitney U) cho F1 difference | Statistical significance |

### Tuần 2.5-3: RQ4 (a) — Phân tích lỗi có cấu trúc

| # | Task | Output |
|---|---|---|
| 5.8 | Trích xuất 50-100 FP + 50-100 FN từ mỗi phương pháp × dataset | FP/FN samples (3×2 = 6 sets) |
| 5.9 | Phân loại thủ công theo taxonomy: unseen template, chuỗi ngắn, nhiễu, class imbalance, parsing errors | Error classification |
| 5.10 | Tổng hợp tỷ lệ từng nhóm lỗi | Error distribution table |
| 5.11 | Viết case study minh họa (2-3 ví dụ cụ thể cho mỗi phương pháp) | Case studies |

### Tuần 3: RQ4 (b) — Khả năng giải thích

| # | Task | Output |
|---|---|---|
| 5.12 | **LightAD:** Thu thập feature importance (SLFN/DT), nearest neighbor analysis (KNN) | Explainability examples |
| 5.13 | **LogFormer:** Visualization attention weights | Attention maps |
| 5.14 | **LogRAG:** Thu thập LLM reasoning output | LLM reasoning examples |
| 5.15 | So sánh chất lượng giải thích: **actionability, clarity, correctness** | Explainability comparison |

### Tuần 4: Kiểm tra độ tin cậy + viết Chương 4-5

| # | Task | Output |
|---|---|---|
| 5.16 | Kiểm tra statistical significance (Wilcoxon / paired t-test nếu applicable) | Statistical tests |
| 5.17 | Xây dựng cẩm nang khuyến nghị triển khai (cây quyết định) | Decision tree / Guidelines |
| 5.18 | Viết Chương 4 (Kết quả thực nghiệm) bản nháp | ~15-20 trang |
| 5.19 | Viết Chương 5 (Thảo luận) bản nháp | ~10-15 trang |
| 5.20 | Trình người hướng dẫn duyệt Chương 4-5 | Feedback → điều chỉnh |

> **Deliverable (T5):** LogRAG-TG proof-of-concept với kết quả thử nghiệm (F1, latency, cost comparison) và ablation study; RQ4 phân loại lỗi FP/FN có cấu trúc (50–100 mẫu); So sánh khả năng giải thích; Case study; Cây quyết định khuyến nghị; Bản nháp Chương 4–5

---

## GIAI ĐOẠN 6: VIẾT VÀ HOÀN THIỆN (Tháng 6)

_Tương ứng với T6 trong đề cương: Hoàn thiện toàn văn luận văn_

### Tuần 1-2: Viết và hoàn thiện các chương

| # | Task | Output |
|---|---|---|
| 6.1 | Hoàn thiện Chương 1: Giới thiệu (dựa trên kết quả thực tế) | Final Chapter 1 |
| 6.2 | Hoàn thiện Chương 2: Cơ sở lý thuyết | Final Chapter 2 |
| 6.3 | Hoàn thiện Chương 3: Phương pháp nghiên cứu | Final Chapter 3 |
| 6.4 | Hoàn thiện Chương 4: Kết quả thực nghiệm | Final Chapter 4 |
| 6.5 | Hoàn thiện Chương 5: Thảo luận | Final Chapter 5 |
| 6.6 | Viết Chương 6: Kết luận và Hướng phát triển | Final Chapter 6 |

### Tuần 3: Rà soát và đóng gói

| # | Task | Output |
|---|---|---|
| 6.7 | Rà soát toàn bộ luận văn: logic, nhất quán, chính tả | Revised draft |
| 6.8 | Hoàn thiện tất cả hình vẽ, bảng biểu, phụ lục | Final figures/tables/appendices |
| 6.9 | Viết tài liệu tham khảo (bibliography) đầy đủ | Bibliography |
| 6.10 | Đóng gói mã nguồn thực nghiệm và tài liệu hướng dẫn tái lập | Reproducibility package |
| 6.11 | Chuẩn bị repository công khai: code + data + scripts + documentation | Public repository |
| 6.12 | Gửi cho người hướng dẫn review | Feedback → revisions |

### Tuần 4: Chuẩn bị bảo vệ

| # | Task | Output |
|---|---|---|
| 6.13 | Sửa theo feedback người hướng dẫn | Final thesis |
| 6.14 | Tạo slide bảo vệ (30-40 slides) | Presentation |
| 6.15 | Luyện trình bày (15-20 phút) | Practice |
| 6.16 | Chuẩn bị câu hỏi phản biện dự kiến | Q&A preparation |

> **Deliverable (T6):** Luận văn hoàn chỉnh; Repository mã nguồn mở; Slide và báo cáo bảo vệ

---

## TỔNG HỢP RISKS & MITIGATIONS

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Mistral-7B 4-bit không fit vào VRAM 24GB | Thấp | Cao | Giảm batch size, dùng gradient checkpointing; hoặc dùng API GPT-4 với budget limit |
| RAG knowledge base construction quá chậm | Trung bình | Trung bình | Sampling train+val nếu cần; vectorize embeddings parallel |
| Rò rỉ dữ liệu không phát hiện được | Thấp | Cao | Kiểm tra kỹ KB chỉ từ train+val; log tất cả retrieved samples; manual audit |
| GPU không đủ cho LogFormer training | Thấp | Trung bình | Dùng Google Colab Pro hoặc cloud GPU; giảm batch_size |
| Kết quả 5 seeds có variance cao | Trung bình | Trung bình | Chạy thêm seeds (10 seeds); báo cáo CI 95%; dùng Mann-Whitney U robust test |
| Dataset HDFS_v1 575K blocks quá lớn | Thấp | Thấp | Pipeline đã tối ưu; sampling có kiểm soát nếu cần; báo cáo rõ |
| Thời gian viết không đủ | Thấp | Trung bình | Viết song song với thực nghiệm (nháp Chương 1-3 sớm) |
| Ablation study cho thấy tối ưu riêng không có lợi | Trung bình | Thấp | Vẫn báo cáo kết quả trung thực; đây là finding hợp lệ |

---

## CHECKLIST TỔNG THỂ

Theo đề cương T1-T6:

- [ ] **Tháng 1 (T1):** Bảng tổng hợp ≥30 bài báo; Bảng phân tích đặc điểm 2 datasets (HDFS_v1, BGL); Pipeline tiền xử lý log hoàn chỉnh (Drain baseline); Bản nháp Chương 1-2
- [ ] **Tháng 2 (T2):** Bảng taxonomy anomaly detection; Khung khái niệm hoàn chỉnh; Môi trường thực nghiệm sẵn sàng (GPU RTX 3090, Mistral-7B 4-bit); Bản nháp Chương 3
- [ ] **Tháng 3 (T3):** Unified splits (hdfs_split.npz, bgl_split.npz); 3 baselines + Mistral-7B 4-bit; Tối ưu riêng preprocessing; RAG KB (train+val) + metadata; 6×5 seeds chạy thông; Reproduction Report + Ablation study
- [ ] **Tháng 4 (T4):** Bảng benchmark RQ1 (P/R/F1/PR-AUC/FPR, mean±std); RQ2 chi phí (độ trễ 95th, RAM/VRAM); Kiểm định Mann-Whitney U; Efficiency ratio; Biểu đồ Pareto trade-off
- [ ] **Tháng 5 (T5):** LogRAG-TG thiết kế + cài đặt + thử nghiệm (F1, latency, cost); RQ4 phân loại lỗi FP/FN có cấu trúc; So sánh khả năng giải thích; Case study; Cây quyết định khuyến nghị; Bản nháp Chương 4-5
- [ ] **Tháng 6 (T6):** Luận văn hoàn chỉnh; Repository mã nguồn mở (reproducibility package); Slide và báo cáo bảo vệ

---

## MAPPING VỚI ĐỀ CƯƠNG

| Tháng | Nội dung đề cương | Giai đoạn chi tiết | Deliverable chính |
|:---:|---|---|---|
| **T1** | **ND1:** Dữ liệu log và phân tích log | Giai đoạn 1 (4 tuần) | Bảng ≥30 bài báo; Pipeline; Chương 1-2 nháp |
| **T2** | **ND2:** Phát hiện bất thường + Môi trường | Giai đoạn 2 (4 tuần) | Taxonomy; Môi trường; Chương 3 nháp |
| **T3** | **ND3 (a):** Tái lập baselines + Mở rộng | Giai đoạn 3 (4 tuần) | 3×2 cấu hình; Reproduction Report |
| **T4** | **ND3 (b):** Benchmark RQ1, RQ2, RQ3 | Giai đoạn 4 (4 tuần) | Bảng benchmark; Biểu đồ trade-off |
| **T5** | **ND3 (c):** Phân tích lỗi RQ4 + **ND4:** LogRAG-TG | Giai đoạn 5 (4 tuần) | LogRAG-TG PoC; Phân tích FP/FN; Explainability; Chương 4-5 |
| **T6** | Hoàn thiện toàn văn | Giai đoạn 6 (4 tuần) | Luận văn; Repository; Slide bảo vệ |

**Research Questions (theo đề cương):**
- **RQ1:** Hiệu quả phát hiện (Precision, Recall, F1-score, PR-AUC, FPR)
- **RQ2:** Chi phí tính toán (thời gian huấn luyện, độ trễ suy luận, bộ nhớ đỉnh)
- **RQ3:** Đánh đổi hiệu năng-chi phí (Pareto trade-off: F1 vs. Latency, F1 vs. Memory)
- **RQ4:** Phân tích lỗi và khả năng giải thích (FP/FN taxonomy, explainability comparison)
