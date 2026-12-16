# KẾ HOẠCH THỰC HIỆN LUẬN VĂN THẠC SĨ (CHI TIẾT 6 THÁNG)

> **📌 Vai trò file:** bản theo dõi tiến độ cho học viên và GVHD (mức tuần).
> - Nguồn chân lý: [`S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`](./S01.QuiTrinh.Mẫu%202_De%20cuong%20LVThS.md). File này **không thêm/bớt** nội dung so với đề cương, chỉ chia nhỏ và sắp xếp lại cho khả thi.
> - Chi tiết kỹ thuật (đường dẫn, data contract, code, tiêu chí nghiệm thu): [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md). Mã task (1.1, 3.4…) giống nhau ở cả hai file.
> - Lịch sử thay đổi: [`CHANGELOG_ke_hoach.md`](./CHANGELOG_ke_hoach.md).
>
> **Cập nhật:** 2026-12-16 (bản v2, đã rà soát với mã nguồn LightAD / LogFormer / LogRAG trong repo).

---

## TỔNG QUAN

```mermaid
gantt
    title Kế hoạch 6 tháng — LogAD Benchmark (3 phương pháp × 2 dataset) + LogRAG-TG
    dateFormat  YYYY-MM-DD
    axisFormat  %m/%Y

    section ND1 — Dữ liệu log
    Tổng quan TL + dữ liệu + Drain         :nd1, 2027-01-04, 4w
    section ND2 — Phát hiện bất thường
    Taxonomy + môi trường + smoke test      :nd2, after nd1, 4w
    section ND3 — Benchmark
    (a) Splits + tái lập 3 baseline         :nd3a, after nd2, 4w
    (b) Benchmark RQ1–RQ3                   :nd3b, after nd3a, 4w
    (c) RQ4 + cẩm nang                      :nd3c, after nd3b, 4w
    section ND4 — LogRAG-TG
    Chuẩn bị (phân tích + co-occurrence)    :nd4p, 2027-04-19, 1w
    Cài đặt + thử nghiệm + ablation         :nd4, after nd3b, 3w
    section Viết
    Nháp Ch.1–3                             :w1, 2027-01-25, 6w
    Nháp Ch.4–5                             :w2, 2027-05-17, 2w
    Hoàn thiện + bảo vệ                     :w3, 2027-05-31, 4w
```

**Phạm vi cố định (theo đề cương):**
- 3 phương pháp: LightAD (ML cổ điển), LogFormer (Transformer), LogRAG (LLM + RAG) với 2 backbone: **Mistral-7B-Instruct-v0.2** (4-bit, local) và **GPT-4o-mini** (OpenAI API).
- 2 dataset LogHub: **HDFS_v1** (575.061 block, 2,93% bất thường) và **BGL** (4.747.963 dòng, 7,34% dòng bất thường).
- Chia dữ liệu: HDFS_v1 80/10/10 stratified theo Block ID (seed 42); BGL 70/15/15 theo thời gian, cửa sổ trượt 20s / bước 10s.
- 4 RQ: RQ1 hiệu quả · RQ2 chi phí (gồm chi phí API) · RQ3 đánh đổi (Pareto + efficiency ratio) · RQ4 lỗi FP/FN + khả năng giải thích.
- Xử lý bất định: 5 seeds (**42, 43, 44, 45, 46**), mean ± std, CI 95%, **Mann-Whitney U** (α = 0,05).
- Phần cứng: Kaggle Notebooks — 2× Tesla T4 (16 GB/GPU), 4 vCPU, 29 GB RAM, 20 GB `/kaggle/working`, phiên tối đa 12 giờ.
- Thời gian: 01/2027 – 06/2027.

**Số cấu hình benchmark chính:** mỗi dataset có 4 cấu hình (LightAD, LogFormer, LogRAG-Mistral, LogRAG-GPT-4o-mini) → 8 cấu hình × 5 seeds = **40 lần chạy** chính thức. Ablation tiền xử lý và LogRAG-TG được tính riêng.

---

## NGUYÊN TẮC THỰC HIỆN (đã tối ưu)

1. **Giảm rủi ro từ sớm:** chạy smoke test cả 3 repo trên dữ liệu mẫu có sẵn ngay ở T2 (LightAD có HDFS 100k, LogRAG có `bgl-example`), không đợi tới T3. LogRAG là phần rủi ro cao nhất nên được làm trước trong T3.
2. **Một data contract chung:** mọi phương pháp đọc cùng `data/splits/*` và ghi cùng định dạng kết quả `runs/<method>/<dataset>/<variant>/seed<k>/` (predictions + metrics + cost + meta). Phân tích RQ1–RQ4 chỉ đọc từ đây.
3. **Một đơn vị đánh giá chung:** HDFS_v1 → **block**; BGL → **cửa sổ thời gian 20s/10s**. Dự đoán ở mức dòng (LightAD-BGL, LogRAG) được gộp lên đơn vị này (đơn vị bất thường nếu có ít nhất 1 dòng bị gắn cờ; điểm số = max).
4. **Test set bị khóa:** chỉ chạy test sau khi đã chốt cấu hình trên validation. Mỗi lần chạm test đều được ghi vào `runs/test_access.log`.
5. **Ngân sách GPU Kaggle (~30 giờ GPU/tuần, kiểm tra lại trong Settings):** cache embedding, cache câu trả lời LLM, checkpoint để chạy tiếp qua nhiều phiên 12 giờ.
6. **Chỉ tiêu ND4 là giả thuyết**, không phải điều kiện nghiệm thu: kết quả LogRAG-TG được báo cáo trung thực dù đạt hay không đạt.
7. **Viết song song:** mỗi tháng có ít nhất 1 sản phẩm viết, để tháng 6 chỉ còn khâu hoàn thiện.

---

## GIAI ĐOẠN 1 (T1 — 01/2027): DỮ LIỆU LOG VÀ PHÂN TÍCH LOG

_Đề cương T1 — ND1. Sản phẩm: Bảng tổng hợp tài liệu; Bảng đặc điểm 2 dataset; Pipeline tiền xử lý; Nháp Chương 1–2._

### Tuần 1: Khởi động + 3 bài báo gốc

| # | Task | Output |
|---|---|---|
| 1.0 | **Chuẩn bị hạ tầng** (làm trong 1–2 ngày): xác thực số điện thoại Kaggle (để bật GPU + Internet); tạo HF token và chấp nhận license Mistral-7B-Instruct-v0.2; tạo OpenAI API key + đặt hạn mức chi tiêu; đưa 3 repo baseline vào git (hiện đang nằm trong `.gitignore`); tạo Zotero/BibTeX | `docs/setup_checklist.md` hoàn tất |
| 1.1 | Đọc kỹ 3 bài báo gốc (LightAD, LogFormer, LogRAG): kiến trúc, dữ liệu, giao thức chia, metric, kết quả, hạn chế; đối chiếu với mã nguồn | `literature/01_core_papers_summary.md` |

### Tuần 2: Tổng quan tài liệu + tải dữ liệu

| # | Task | Output |
|---|---|---|
| 1.2 | Tổng quan ≥30 bài báo (DeepLog, LogAnomaly, LogRobust, PLELog, NeuralLog, LogBERT, LogGD, RAGLog, LogPrompt, LogLLM, survey LogAD…) | `literature/02_literature_review.md` + `02_papers.bib` |
| 1.3 | Tổng hợp bản chất dữ liệu log: bán cấu trúc, phi dừng, tốc độ cao, mất cân bằng | `literature/03_log_data_characteristics.md` |
| 1.4 | Lập checklist ACM SIGSOFT Empirical Standards (General + Data Science + Replication; các phần bổ trợ Benchmarking, Open Science) | `methodology/04_empirical_standards_checklist.md` |
| 1.5 | Tải HDFS_v1 và BGL từ LogHub (Zenodo), kiểm tra số dòng và nhãn | `data/raw/` + `data/README.md` |

### Tuần 3: Pipeline parsing + thống kê

| # | Task | Output |
|---|---|---|
| 1.6 | Parse bằng **Drain (depth=4, st=0.5)**, dùng bản `LogFormer/Drain.py` (định dạng `*_structured.csv` mà LogFormer và LogRAG đọc trực tiếp) | `data/parsed/{HDFS,BGL}.log_structured.parquet` + templates |
| 1.7 | Thống kê mô tả: số dòng/template/block/cửa sổ, tỷ lệ bất thường, phân phối template, độ dài chuỗi (P50/P95/P99), số cửa sổ 20s/10s | `analysis/dataset_statistics.json` + hình |
| 1.8 | So sánh HDFS_v1 vs BGL và hệ quả với thiết kế thực nghiệm (đơn vị đánh giá, mức nhãn, rò rỉ) | `analysis/hdfs_vs_bgl_comparison.md` |

### Tuần 4: RQ + viết

| # | Task | Output |
|---|---|---|
| 1.9 | Phát biểu chính thức RQ1–RQ4 (metric, cách đo, kỳ vọng) | `methodology/research_questions.md` |
| 1.10 | Nháp Chương 1 (Giới thiệu) | `thesis/ch1` (~12–15 trang) |
| 1.11 | Nháp Chương 2 phần 1 (Dữ liệu log, parsing, dataset) | `thesis/ch2_part1` (~10 trang) |
| 1.12 | Họp GVHD: duyệt RQ, pipeline, **các quyết định thiết kế cần xác nhận** (xem mục cuối file) | Biên bản `reviews/month1.md` |

> **✅ Gate T1:** parse xong cả 2 dataset; số liệu trong `dataset_statistics.json` khớp LogHub (HDFS_v1: 11.175.629 dòng / 575.061 block / 16.838 block bất thường; BGL: 4.747.963 dòng / 348.460 dòng bất thường); đã có số cửa sổ BGL thực tế để so với số dự kiến trong đề cương (60.493 / 12.963 / 12.963).

---

## GIAI ĐOẠN 2 (T2 — 02/2027): PHÁT HIỆN BẤT THƯỜNG + MÔI TRƯỜNG

_Đề cương T2 — ND2. Sản phẩm: Bảng taxonomy; Khung khái niệm; Môi trường sẵn sàng; Nháp Chương 3._

### Tuần 1–2: Khung khái niệm

| # | Task | Output |
|---|---|---|
| 2.1 | Định nghĩa anomaly / fault / failure trong ngữ cảnh log | `methodology/05_anomaly_taxonomy.md` |
| 2.2 | Phân loại bất thường điểm / tập thể / ngữ cảnh + ví dụ thật từ HDFS_v1, BGL | (cùng file) |
| 2.3 | Hướng tiếp cận: giám sát / bán giám sát / không giám sát, xếp đúng 3 phương pháp (LightAD: giám sát; LogFormer: giám sát; LogRAG: bán giám sát — DeepSVDD học từ dữ liệu bình thường) | `methodology/06_method_taxonomy.md` |
| 2.4 | Taxonomy họ kỹ thuật (ML cổ điển / DL tuần tự–Transformer / LLM–RAG) | Hình taxonomy |
| 2.5 | Nháp Chương 2 phần 2 (Phát hiện bất thường + 3 phương pháp) | `thesis/ch2_part2` (~10–12 trang) |

### Tuần 3: Môi trường + smoke test (giảm rủi ro sớm)

| # | Task | Output |
|---|---|---|
| 2.6 | Tạo 3 Kaggle notebook riêng (mỗi phương pháp một bộ thư viện, tránh xung đột: LogRAG pin torch 1.13/langchain 0.2) + 1 notebook phân tích dùng CPU | `notebooks/kaggle/*.ipynb` |
| 2.7 | Ghi lại phiên bản thực tế của image Kaggle (Python/PyTorch/CUDA); pin thư viện bổ sung | `env/requirements-*.txt`, `env/versions.json` |
| 2.8 | Upload dữ liệu đã parse thành **Kaggle Dataset riêng tư** (không tốn dung lượng 20 GB của `/kaggle/working`) | Kaggle Dataset `logad-bench-data` |
| 2.9 | Smoke test: LightAD trên HDFS 100k mẫu; LogFormer 1 epoch trên mẫu nhỏ; LogRAG trên `bgl-example` với Mistral-7B 4-bit **và** GPT-4o-mini | `experiments/00_smoke_test.md` (thời gian, VRAM, lỗi) |
| 2.10 | Viết tiện ích chung: seed, đo thời gian, đo bộ nhớ đỉnh (NVML + psutil, polling 0,1s), ghi `meta.json` | `common/` + unit test |

### Tuần 4: Chương 3

| # | Task | Output |
|---|---|---|
| 2.11 | Nháp Chương 3: pipeline 5 bước, giao thức chia, đơn vị đánh giá, kiểm soát rò rỉ RAG, cấu hình phần cứng/LLM, xử lý bất định, thống kê | `thesis/ch3` (~15 trang) |
| 2.12 | Ước lượng ngân sách GPU/API từ số liệu smoke test; cập nhật bảng ngân sách | `experiments/budget.md` |
| 2.13 | Họp GVHD: duyệt Chương 2 + nháp Chương 3 | `reviews/month2.md` |

> **✅ Gate T2:** cả 3 repo chạy được end-to-end trên dữ liệu mẫu trong môi trường Kaggle; Mistral-7B 4-bit nạp được trên 1 T4 (≈4,5–5 GB VRAM); gọi được GPT-4o-mini; đã có ngân sách GPU/API ước lượng.

---

## GIAI ĐOẠN 3 (T3 — 03/2027): UNIFIED SPLITS + TÁI LẬP 3 BASELINE

_Đề cương T3 — ND3(a). Sản phẩm: Unified splits; 3 baseline tái lập với 2 cấu hình LLM; RAG KB + metadata; chạy thông 5 seeds; Reproduction Report (ablation tiền xử lý, Mistral vs GPT-4o-mini)._

### Tuần 1: Splits + evaluate + LightAD

| # | Task | Output | Rủi ro |
|---|---|---|---|
| 3.1 | **Unified splits**: HDFS_v1 80/10/10 stratified (seed 42); BGL 70/15/15 theo thời gian, cửa sổ 20s/10s tạo riêng trong từng phần (không có cửa sổ vắt qua ranh giới) | `data/splits/hdfs_split.npz`, `bgl_split.npz` + `*_meta.json` | Thấp |
| 3.2 | `evaluate.py` thống nhất (P/R/F1/PR-AUC/FPR, gộp dòng → đơn vị) + unit test | `common/evaluate.py` | Thấp |
| 3.3 | **LightAD**: bỏ đường dẫn hardcode; adapter từ unified splits; HDFS: KNN/DT/SLFN trên event-count vector; BGL: semantic match gốc (mức dòng) + KNN/DT/SLFN trên vector đếm sự kiện của cửa sổ; chọn mô hình theo F1 trên validation | `runs/lightad/...` (5 seeds × 2 dataset) | Thấp |

### Tuần 2: LogRAG (làm trước vì rủi ro cao nhất)

| # | Task | Output | Rủi ro |
|---|---|---|---|
| 3.4 | **LogRAG — BGL**: thay cách chia 80% nội bộ bằng unified split; cache embedding BigLog theo nội dung đã làm sạch (tránh tràn RAM); Mistral nạp 4-bit; GPT-4o-mini qua endpoint chính thức; ghi token/latency mỗi lần gọi LLM; cache câu trả lời LLM | `runs/lograg/bgl/...` | **Cao** |
| 3.5 | **Kiểm soát rò rỉ RAG**: KB = template bình thường của **train** khi tune trên val → dựng lại KB từ **train+val** cho lần chạy test; ghi metadata retrieval (số mẫu truy xuất, cosine) | `results/lograg_kb_audit.json` | Trung bình |
| 3.6 | **LogRAG — HDFS_v1** (mở rộng, bài gốc không có HDFS): ánh xạ dòng → block, train DeepSVDD trên dòng của block bình thường, gộp dự đoán theo block | `runs/lograg/hdfs/...` | Cao |

> [!WARNING]
> **Dự phòng:** nếu đến hết tuần 2 LogRAG vẫn chưa chạy được trên BGL → báo GVHD ngay; phương án: (1) giảm HDFS cho LogRAG xuống tập con stratified có ghi rõ; (2) cuối cùng mới tính đến bỏ LogRAG-HDFS. Không chờ quá 1,5 tuần.

### Tuần 3: LogFormer

| # | Task | Output | Rủi ro |
|---|---|---|---|
| 3.7 | **LogFormer**: thêm `--seed`, `--data_dir`, tập validation (early stopping + ngưỡng); sửa lỗi lệch tên file `.npz` giữa preprocess và train; lưu chuỗi template-ID + bảng embedding (thay vì vector 768 chiều cho từng dòng → tránh tràn RAM); xuất xác suất cho PR-AUC | `runs/logformer/...` | Trung bình |
| 3.8 | Pipeline gốc của LogFormer: pre-train trên train của dataset nguồn → adapter-tune trên train của dataset đích (chỉ dùng train/val, không dùng test của dataset nào) | Checkpoint + log | Trung bình |

### Tuần 4: Chạy thông + ablation + báo cáo

| # | Task | Output |
|---|---|---|
| 3.9 | Chạy thông **8 cấu hình × 5 seeds** trên validation (chưa chạm test) | `runs/*/val/...` |
| 3.10 | **Ablation tiền xử lý**: Drain baseline chung vs tối ưu riêng của từng phương pháp (ghi cấu hình) | `experiments/ablation_preprocessing.md` |
| 3.11 | Đối chiếu với bài báo gốc theo **giao thức gốc** của từng bài (tách khỏi kết quả unified) | `experiments/reproduction_vs_paper.csv` |
| 3.12 | **Reproduction Report** (code đã sửa, sai lệch so với bài gốc, Mistral vs GPT-4o-mini trên val) | `experiments/reproduction_report.md` |

> **✅ Gate T3:** 40 lần chạy trên validation hoàn tất, không có NaN; audit rò rỉ đạt (giao giữa KB và test = ∅); đã chốt cấu hình cuối cho từng phương pháp và **đóng băng cấu hình** (commit tag `freeze-v1`) trước khi chạy test.

---

## GIAI ĐOẠN 4 (T4 — 04/2027): BENCHMARK CHÍNH (RQ1 + RQ2 + RQ3)

_Đề cương T4 — ND3(b). Sản phẩm: Bảng RQ1–RQ2 (mean ± std, 5 lần); Mann-Whitney U; Bảng Mistral vs GPT-4o-mini; Pareto RQ3 + efficiency ratio; Báo cáo thực nghiệm._

### Tuần 1–2: RQ1 — Hiệu quả phát hiện

| # | Task | Output |
|---|---|---|
| 4.1 | Chạy chính thức 8 cấu hình × 5 seeds (42–46) trên **test** với cấu hình đã đóng băng | `runs/*/test/...` |
| 4.2 | Tính P, R, F1, PR-AUC, FPR cho từng lần chạy (đơn vị: block / cửa sổ) | `results/rq1_runs.csv` |
| 4.3 | Tổng hợp mean ± std, CI 95% (t-distribution, n = 5) | `results/rq1_summary.csv` + bảng luận văn |
| 4.4 | Mann-Whitney U (hai phía, α = 0,05) từng cặp cấu hình trên F1 + effect size (Vargha–Delaney A12); hiệu chỉnh Holm cho so sánh bội | `results/stats_rq1.csv` |

### Tuần 3: RQ2 — Chi phí tính toán

| # | Task | Output |
|---|---|---|
| 4.5 | Thời gian huấn luyện (wall-clock, mean ± std qua 5 lần) | `results/rq2_cost.csv` |
| 4.6 | Độ trễ suy luận: warmup 10 mẫu + đo 100 mẫu (batch = 1), mean và P95; throughput khi suy luận theo lô trên toàn bộ test | (cùng file) |
| 4.7 | Bộ nhớ đỉnh: VRAM (NVML) + RAM (psutil), polling 0,1s, lấy max qua 5 lần | (cùng file) |
| 4.8 | **Chi phí API GPT-4o-mini**: token input/output, latency mỗi lần gọi, USD (đơn giá lấy theo ngày chạy, ghi vào config); với Mistral: token + thời gian GPU | `results/rq2_api_cost.csv` |
| 4.9 | **Bảng so sánh Mistral-7B local vs GPT-4o-mini** (F1, latency, VRAM, USD) + Mann-Whitney U | `results/mistral_vs_gpt.csv` |

### Tuần 4: RQ3 + chuẩn bị ND4 (kéo sớm)

| # | Task | Output |
|---|---|---|
| 4.10 | Pareto: F1 vs Latency, F1 vs Memory, F1 vs API Cost (có error bar) | `thesis/figures/rq3_*.pdf` |
| 4.11 | Efficiency ratio (F1/latency, F1/memory, F1/cost) + CI 95% | `results/rq3_efficiency.csv` |
| 4.12 | Báo cáo thực nghiệm chi tiết RQ1–RQ3 (nháp phần kết quả) | `analysis/rq1_rq3_report.md` |
| 5.1* | _(kéo sớm từ T5)_ Phân tích điểm yếu retrieval của LogRAG từ log retrieval của T4 | `analysis/lograg_weakness.md` |
| 5.2* | _(kéo sớm từ T5)_ Dựng ma trận co-occurrence template từ train (+val) | `models/lograg_tg/*_cooc.npz` |

> **✅ Gate T4:** đủ 40 lần chạy test; mọi ô trong bảng RQ1/RQ2 có mean ± std; có bảng Mistral vs GPT-4o-mini; có 3 biểu đồ Pareto.

---

## GIAI ĐOẠN 5 (T5 — 05/2027): RQ4 + ĐỀ XUẤT LogRAG-TG (ND4)

_Đề cương T5 — ND3(c) + ND4. Sản phẩm: RQ4; case study; cây quyết định; PoC LogRAG-TG + so sánh + ablation; nháp Chương 4–5._

### Tuần 1–2: LogRAG-TG

| # | Task | Output |
|---|---|---|
| 5.3 | Cài đặt lọc ứng viên theo template: template của query (Drain) → tập template đồng xuất hiện → lọc KB (metadata filter) → semantic top-K | `lograg_tg/` + unit test |
| 5.4 | Chạy LogRAG-TG trên toàn bộ HDFS_v1 và BGL với 2 LLM, 5 seeds | `runs/lograg_tg/...` |
| 5.5 | Đo: F1, retrieval precision@K, latency (retrieval + LLM), token/USD, mức giảm không gian tìm kiếm | `results/lograg_tg_vs_base.csv` |
| 5.6 | Ablation 3 biến thể: pure semantic (gốc) / pure template / hybrid (TG) | `results/lograg_ablation.csv` |
| 5.7 | Mann-Whitney U cho chênh lệch F1 (TG vs gốc) + A12; kết luận giả thuyết H1–H3 | `results/stats_lograg_tg.csv` |

### Tuần 2–3: RQ4 — Phân tích lỗi + khả năng giải thích

| # | Task | Output |
|---|---|---|
| 5.8 | Trích 50–100 FP + 50–100 FN cho mỗi phương pháp × dataset (seed 42, lấy mẫu stratified, cố định random_state) | `analysis/rq4_samples/*.csv` |
| 5.9 | Gán nhãn thủ công theo codebook (template chưa thấy, chuỗi ngắn, lỗi parsing, nhiễu nhãn, mơ hồ ngữ nghĩa…); 20% mẫu gán nhãn lại sau 1 tuần để đo độ nhất quán (Cohen's κ) | `analysis/rq4_error_coding.csv` |
| 5.10 | Phân bố lỗi theo nhóm + 2–3 case study mỗi phương pháp | `analysis/rq4_error_report.md` |
| 5.11 | Giải thích: LightAD (đường quyết định DT / láng giềng KNN), LogFormer (attention), LogRAG (reasoning text + mẫu truy xuất) | `analysis/rq4_explanations/` |
| 5.12 | Chấm khả năng giải thích theo rubric (actionability, clarity, correctness, thang 1–5) trên cùng một tập mẫu cho cả 3 phương pháp | `analysis/rq4_explainability.md` |

### Tuần 4: Tổng hợp + viết

| # | Task | Output |
|---|---|---|
| 5.13 | Cây quyết định / cẩm nang chọn phương pháp theo ràng buộc (độ trễ, bộ nhớ, ngân sách API, yêu cầu giải thích) | `analysis/decision_guide.md` + hình |
| 5.14 | Nháp Chương 4 (Kết quả: RQ1–RQ4 + ND4) | `thesis/ch4` (~15–20 trang) |
| 5.15 | Nháp Chương 5 (Thảo luận, threats to validity, khuyến nghị) | `thesis/ch5` (~10–12 trang) |
| 5.16 | Họp GVHD duyệt Chương 4–5 | `reviews/month5.md` |

> **✅ Gate T5:** đủ deliverable ND3(c) + ND4; mọi con số trong Chương 4 truy được về file trong `results/`.

---

## GIAI ĐOẠN 6 (T6 — 06/2027): HOÀN THIỆN VÀ BẢO VỆ

| Tuần | Task | Output |
|---|---|---|
| 1–2 | 6.1–6.6: Hoàn thiện Chương 1–5, viết Chương 6 (Kết luận + hướng phát triển) | Bản luận văn đầy đủ |
| 3 | 6.7–6.9: Rà soát logic/thuật ngữ/chính tả; hình, bảng, phụ lục; tài liệu tham khảo | Bản rà soát |
| 3 | 6.10–6.11: Đóng gói reproducibility package (scripts, configs, splits, hướng dẫn chạy trên Kaggle, DOI Zenodo nếu được) | Repository công khai |
| 3 | 6.12: Gửi GVHD review | Feedback |
| 4 | 6.13–6.16: Sửa theo góp ý; slide 25–30 trang; tập trình bày 15–20 phút; chuẩn bị câu hỏi phản biện | Luận văn cuối + slide |

> **✅ Gate T6:** chạy lại 1 cấu hình bất kỳ từ repository công khai trên Kaggle cho ra kết quả nằm trong mean ± 2·std đã báo cáo.

---

## NGÂN SÁCH TÀI NGUYÊN (ước lượng — hiệu chỉnh sau smoke test ở task 2.9)

| Hạng mục | T3 | T4 | T5 | Ghi chú |
|---|---|---|---|---|
| GPU Kaggle (giờ) | 25–40 | 30–45 | 20–35 | Quota ~30 giờ/tuần → đủ nếu rải đều theo tuần; LogFormer và DeepSVDD chiếm phần lớn |
| GPT-4o-mini (USD) | < 5 | < 10 | < 10 | LogRAG chỉ gọi LLM **một lần cho mỗi template bị gắn cờ**, không phải mỗi dòng → số lần gọi nhỏ; có cache |
| Embedding | 0 | 0 | 0 | Dùng mô hình embedding local (xem quyết định D6) |

---

## TỔNG HỢP RỦI RO & GIẢI PHÁP

| Rủi ro | Khả năng | Ảnh hưởng | Giải pháp |
|---|---|---|---|
| Quota GPU Kaggle (~30 giờ/tuần) và giới hạn phiên 12 giờ | Cao | Cao | Checkpoint + chạy tiếp; cache embedding/LLM; xếp lịch GPU theo tuần; dự phòng Colab Pro |
| Xung đột thư viện (LogRAG pin torch 1.13, langchain 0.2, tensorflow) với image Kaggle mới | Cao | Trung bình | Mỗi phương pháp một notebook riêng; bỏ phụ thuộc tensorflow không dùng; pin langchain 0.2.x; smoke test ở T2 |
| Tràn RAM: LogRAG lưu tensor 768 chiều cho từng dòng (BGL ~3,3 triệu dòng train, HDFS ~9 triệu) | Cao | Cao | Lưu chỉ số → bảng embedding theo nội dung duy nhất (task 3.4) |
| Tràn RAM: LogFormer lưu vector 768 chiều cho từng dòng trong `.npz` | Cao | Cao | Lưu chuỗi template-ID + bảng embedding, tra cứu trong DataLoader (task 3.7) |
| Mistral-7B nạp full precision trong code gốc (`.to(device)`) → không vừa T4 16 GB | Chắc chắn | Cao | Nạp `BitsAndBytesConfig` 4-bit nf4, `max_new_tokens` 256 |
| GPT-4o-mini bị khai tử/đổi giá trong 2027 | Thấp–TB | Trung bình | Pin snapshot (`gpt-4o-mini-2024-07-18`), ghi đơn giá theo ngày; nếu bị khai tử → model kế nhiệm cùng phân khúc, ghi vào giải trình |
| LogRAG khó tái lập / không hỗ trợ HDFS | Trung bình | Cao | Làm LogRAG đầu tiên trong T3; phương án dự phòng ở tuần 2 |
| Phương pháp tất định (KNN, DT, LLM temperature 0) có std ≈ 0 | Chắc chắn | Thấp | Ghi rõ trong báo cáo; Mann-Whitney vẫn áp dụng được; thêm phân tích độ nhạy theo seed chia dữ liệu (tùy chọn) |
| Rò rỉ dữ liệu qua KB hoặc qua cửa sổ chồng lấn ở ranh giới | Thấp | Cao | KB chỉ từ train(+val); cửa sổ BGL tạo riêng từng phần; audit tự động (task 3.5) |
| Số cửa sổ BGL thực tế khác số trong đề cương | Trung bình | Thấp | Báo cáo số thực tế; ghi chú trong Chương 3 |
| LogRAG-TG không đạt chỉ tiêu (+2–4% F1…) | Trung bình | Thấp | Đây là giả thuyết; báo cáo trung thực + phân tích nguyên nhân là kết quả hợp lệ |
| Ablation cho thấy tối ưu riêng không có lợi | Trung bình | Thấp | Kết quả hợp lệ; báo cáo trung thực |
| Thiếu thời gian viết | Trung bình | Trung bình | Viết song song từ T1; tháng 6 chỉ hoàn thiện |

---

## CHECKLIST TỔNG THỂ (khớp đề cương T1–T6)

- [ ] **T1:** Bảng tổng hợp ≥30 bài báo; Bảng đặc điểm 2 dataset (HDFS_v1, BGL); Pipeline tiền xử lý (Drain depth=4, st=0.5); Nháp Chương 1–2
- [ ] **T2:** Bảng taxonomy; Khung khái niệm; Môi trường Kaggle sẵn sàng (2× T4, Mistral-7B 4-bit, GPT-4o-mini); Smoke test 3 repo; Nháp Chương 3
- [ ] **T3:** `hdfs_split.npz`, `bgl_split.npz`; 3 baseline tái lập với 2 cấu hình LLM; RAG KB (train+val) + metadata retrieval; 8 cấu hình × 5 seeds chạy thông; Reproduction Report (ablation tiền xử lý + Mistral vs GPT-4o-mini)
- [ ] **T4:** Bảng RQ1–RQ2 (mean ± std, 5 lần); Mann-Whitney U; Bảng Mistral vs GPT-4o-mini (F1, latency, memory, API cost); Pareto RQ3 + efficiency ratio; Báo cáo thực nghiệm
- [ ] **T5:** RQ4 (FP/FN 50–100 mẫu, giải thích); Case study; Cây quyết định; PoC LogRAG-TG + so sánh + ablation; Nháp Chương 4–5
- [ ] **T6:** Luận văn hoàn chỉnh; Repository mã nguồn mở; Slide bảo vệ

---

## MAPPING VỚI ĐỀ CƯƠNG

| Tháng | Nội dung đề cương | Task | Sản phẩm chính |
|:---:|---|---|---|
| **T1** | ND1: Dữ liệu log và phân tích log | 1.0–1.12 | ≥30 bài báo; pipeline Drain; thống kê; Ch.1–2 nháp |
| **T2** | ND2: Phát hiện bất thường + môi trường | 2.1–2.13 | Taxonomy; môi trường + smoke test; Ch.3 nháp |
| **T3** | ND3(a): Unified splits + tái lập | 3.1–3.12 | Splits; 8 cấu hình × 5 seeds; Reproduction Report |
| **T4** | ND3(b): RQ1, RQ2, RQ3 | 4.1–4.12 (+5.1*, 5.2*) | Bảng benchmark; Mistral vs GPT; Pareto |
| **T5** | ND3(c): RQ4 + ND4: LogRAG-TG | 5.3–5.16 | LogRAG-TG PoC; FP/FN; giải thích; Ch.4–5 nháp |
| **T6** | Hoàn thiện | 6.1–6.16 | Luận văn; repository; slide |

**Research Questions (theo đề cương):**
- **RQ1** Hiệu quả: Precision, Recall, F1, PR-AUC, FPR.
- **RQ2** Chi phí: thời gian huấn luyện, độ trễ suy luận (mean, P95), throughput, bộ nhớ đỉnh (VRAM/RAM), **chi phí API** (token, latency, USD).
- **RQ3** Đánh đổi: Pareto F1 vs Latency / Memory / **API Cost**; efficiency ratio F1/latency, F1/memory, F1/cost.
- **RQ4** Lỗi + giải thích: phân loại FP/FN có cấu trúc (50–100 mẫu), so sánh cơ chế giải thích.

---

## QUYẾT ĐỊNH THIẾT KẾ CẦN GVHD XÁC NHẬN (họp T1, task 1.12)

Các điểm dưới đây đề cương chưa nói rõ, nhưng phải chốt thì mới viết được code. Chi tiết và lý do ở mục **D1–D12** trong `ke_hoach_agent_executable.md`.

1. **Đơn vị đánh giá thống nhất** (block cho HDFS, cửa sổ 20s/10s cho BGL); dự đoán mức dòng được gộp bằng phép "any/max".
2. **LogFormer:** pre-train trên dataset nguồn → adapter-tune trên dataset đích (đúng pipeline của bài báo) là cấu hình chính; huấn luyện chỉ trên dataset đích là ablation.
3. **LogRAG embedding:** dùng mô hình embedding local cho cả 2 backbone (thay OpenAI `text-embedding-ada-002` trong code gốc) để chỉ LLM là yếu tố khác nhau giữa 2 cấu hình.
4. **Retrieval precision@K:** KB gốc chỉ chứa log bình thường nên "cùng nhãn" sẽ suy biến → đề xuất đo trên một index chẩn đoán có gán nhãn (train+val), chỉ dùng để đo, không dùng để phát hiện.
5. **PR-AUC của LogRAG:** đầu ra cuối là nhị phân → báo cáo PR-AUC dựa trên điểm DeepSVDD (giai đoạn 1); với kết quả cuối, ghi "N/A (binary)".
6. **LogRAG-TG với template chưa từng thấy:** dùng ngữ cảnh (các template đã biết trong cùng block/cửa sổ) để tra co-occurrence, thay vì quay về pure semantic.
