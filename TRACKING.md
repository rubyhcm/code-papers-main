# TRACKING — LUẬN VĂN THẠC SĨ

> **Nguồn chân lý duy nhất** về tiến độ dự án.
> - Đề cương chính thức: [`S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`](./S01.QuiTrinh.Mẫu%202_De%20cuong%20LVThS.md)
> - Kế hoạch chi tiết tuần: [`ke_hoach_thuc_hien.md`](./ke_hoach_thuc_hien.md)
> - Kế hoạch thực thi agent: [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md)
> - Lịch sử thay đổi: [`CHANGELOG_ke_hoach.md`](./CHANGELOG_ke_hoach.md)
>
> **Khởi tạo:** 2026-12-16  
> **Thời gian thực hiện:** 6 tháng (01/2027 – 06/2027)

---

## 📊 TỔNG QUAN DỰ ÁN

### Thông tin cơ bản

| Hạng mục | Giá trị |
|----------|---------|
| **Đề tài** | Đánh giá thực nghiệm các phương pháp phát hiện bất thường dựa trên dữ liệu log: Từ học máy đến mô hình ngôn ngữ lớn |
| **Học viên** | [Tên học viên] |
| **GVHD** | [Tên GVHD] |
| **Thời gian** | 01/2027 – 06/2027 (6 tháng) |
| **Trạng thái** | 🟡 Chuẩn bị (Pre-implementation) |

### Phạm vi nghiên cứu

- **3 phương pháp:** LightAD (ML cổ điển), LogFormer (Transformer), LogRAG (LLM + RAG)
- **2 LLM backbone:** Mistral-7B-Instruct-v0.2 (4-bit local) & GPT-4o-mini (API)
- **2 datasets:** HDFS_v1 (575K blocks), BGL (4.7M lines)
- **Phần cứng:** Kaggle Notebooks (2× Tesla T4, 29 GB RAM)
- **Số thí nghiệm:** 8 cấu hình × 5 seeds = 40 runs chính thức
- **Cải tiến đề xuất:** LogRAG-TG (Template-Guided Retrieval)

---

## 🎯 TIẾN ĐỘ THEO GIAI ĐOẠN

### Tháng 1 (01/2027): Dữ liệu log và phân tích log

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/12 tasks hoàn thành  
**Deliverables chính:**
- [ ] Bảng tổng hợp ≥30 bài báo
- [ ] Dữ liệu HDFS_v1 & BGL đã parse (Drain depth=4, st=0.5)
- [ ] Pipeline tiền xử lý hoàn chỉnh
- [ ] Phân tích thống kê mô tả datasets
- [ ] Nháp Chương 1–2

**Gate:** Parse đúng 100% số dòng LogHub; chốt 6 quyết định thiết kế (D1,D3,D6,D8,D9,D10)

---

### Tháng 2 (02/2027): Phát hiện bất thường + Môi trường

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/13 tasks hoàn thành  
**Deliverables chính:**
- [ ] Taxonomy anomaly detection hoàn chỉnh
- [ ] Môi trường Kaggle sẵn sàng (4 notebooks)
- [ ] Smoke test 3 repo (LightAD, LogFormer, LogRAG)
- [ ] Thư viện `common/` + unit tests
- [ ] Nháp Chương 3

**Gate:** Smoke test pass 3/3 repo; Mistral-7B 4-bit + GPT-4o-mini chạy được

---

### Tháng 3 (03/2027): Unified Splits + Tái lập 3 Baseline

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/12 tasks hoàn thành  
**Deliverables chính:**
- [ ] Unified splits (hdfs_split.npz, bgl_split.npz)
- [ ] 3 baseline tái lập với 2 LLM backbone
- [ ] 8 cấu hình × 5 seeds chạy thông trên validation
- [ ] RAG KB + metadata retrieval + audit rò rỉ
- [ ] Ablation tiền xử lý
- [ ] Reproduction Report

**Gate:** 40/40 runs validation pass; 0 rò rỉ; tag `freeze-v1`

---

### Tháng 4 (04/2027): Benchmark chính (RQ1 + RQ2 + RQ3)

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/12 tasks hoàn thành  
**Deliverables chính:**
- [ ] 40 runs test hoàn tất
- [ ] Bảng RQ1 (P/R/F1/PR-AUC/FPR với mean±std, CI95%)
- [ ] Mann-Whitney U + Holm + A12
- [ ] Bảng RQ2 (chi phí tính toán + API cost)
- [ ] Bảng so sánh Mistral vs GPT-4o-mini
- [ ] 3 biểu đồ Pareto + efficiency ratio (RQ3)
- [ ] Ma trận co-occurrence cho ND4

**Gate:** 40/40 runs test; mọi ô có mean±std; 3 Pareto plots

---

### Tháng 5 (05/2027): LogRAG-TG (ND4) + RQ4

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/16 tasks hoàn thành  
**Deliverables chính:**
- [ ] LogRAG-TG implementation + unit tests
- [ ] 20 runs LogRAG-TG (2 datasets × 2 LLMs × 5 seeds)
- [ ] Ablation 3 biến thể
- [ ] Kiểm định giả thuyết H1-H3
- [ ] RQ4: Phân tích lỗi FP/FN (50-100 mẫu/method)
- [ ] Cohen's κ ≥ 0.75
- [ ] Đánh giá khả năng giải thích (rubric 1-5)
- [ ] Cây quyết định / cẩm nang
- [ ] Nháp Chương 4–5

**Gate:** ND4 deliverables đủ; κ ≥ 0.75; Ch.4-5 nháp

---

### Tháng 6 (06/2027): Hoàn thiện & Bảo vệ

**Trạng thái:** ⬜ Chưa bắt đầu  
**Tiến độ:** 0/16 tasks hoàn thành  
**Deliverables chính:**
- [ ] Chương 1-6 hoàn thiện
- [ ] Rà soát thuật ngữ, hình, bảng, tài liệu tham khảo
- [ ] Reproducibility package công khai
- [ ] Repro gate: chạy lại 1 cấu hình → F1 trong mean±2std
- [ ] Slide bảo vệ (25-30 trang)
- [ ] Luyện tập trình bày (3 lần)
- [ ] Luận văn cuối + slide

**Gate:** Repro gate pass; 0 lộ key; luận văn & slide cuối

---

## 📝 NHẬT KÝ THỰC HIỆN

### 2026-12-17 (TASK 1.1 HOÀN THÀNH ✅)

**Công việc:**
- ✅ Đọc toàn văn 3 papers từ extracted text (.extract/)
- ✅ Scan toàn bộ mã nguồn LightAD/, LogFormer/, LogRAG/
- ✅ Tạo `literature/01_core_papers_summary.md` (713 lines)

**Phát hiện quan trọng (discrepancies):**
- **LogFormer:** Log-Attention Module (đóng góp chính) **KHÔNG** có trong code release — cần implement lại từ paper khi reproduce
- **LogFormer:** Code dùng `distilbert-base-nli-mean-tokens` thay vì `sentence-bert` như paper nêu
- **LightAD:** ModelGain formula trong code khác notation paper (equivalent về mặt toán học)
- **LogRAG:** `is_pretrain: False` — không rõ có dùng AE pretraining không
- **LogRAG:** Cần OpenAI API key cho cả embedding (text-embedding-ada-002) lẫn inference

**Kết quả số liệu chính:**
- LightAD: KNN đạt F1=0.9802 (BGL), 0.9990 (HDFS) — simple methods outperform DL
- LogFormer: F1=0.98 (HDFS), 0.97 (BGL), 0.99 (Thunderbird) — SOTA
- LogRAG-ChatGPT: F1=0.888 (BGL w=0.5h), 0.927 (Spirit w=0.5h) — precision=1.0 trên Spirit

**Gaps phát hiện cho LogRAG-TG:**
1. Retrieval quality: flat cosine similarity → cần template clustering
2. Precision-recall balance: LogRAG-Mistral kém hơn ChatGPT đáng kể
3. HDFS không được test trong LogRAG → thesis cần cover
4. Cross-method fair comparison thiếu unified benchmark

**Quyết định:**
- Cần implement Log-Attention từ scratch khi reproduce LogFormer
- Dùng OpenRouter cho LLM inference thay vì trực tiếp OpenAI để tiết kiệm chi phí
- Unified splits HDFS_v1 + BGL là ưu tiên Tháng 3

**Vấn đề:**
- Không có vấn đề blocker

---

### 2026-12-16 (TASK 1.0 HOÀN THÀNH ✅)

**Công việc:**
- ✅ Tạo file `TRACKING.md`
- ✅ Xác nhận tất cả file kế hoạch đã đồng bộ với đề cương S01
- ✅ **TASK 1.0 (HOÀN THÀNH 100%):**
  - ✅ Tạo cấu trúc thư mục dự án (theo mục 2.1)
  - ✅ Tạo `docs/setup_checklist.md` với hướng dẫn chi tiết
  - ✅ Cập nhật `.gitignore` (bảo mật + file lớn)
  - ✅ Tạo thư mục `patches/` cho các sửa đổi baseline
  - ✅ Khởi tạo `literature/02_papers.bib` (5 bài báo cốt lõi)
  - ✅ Tạo `env/pricing.json` (OpenAI + OpenRouter pricing)
  - ✅ Tạo `docs/openrouter_setup.md` (hướng dẫn OpenRouter)
  - ✅ Tạo test scripts (test_task_1.0_setup.py, test_openrouter.py)
  - ✅ Setup Kaggle/HuggingFace/OpenRouter (người dùng hoàn tất)
  - ✅ **ALL TESTS PASSED** (GPU + HF + OpenRouter verified)

**Quyết định:**
- Chọn Option A: Giữ 3 repo baseline trong `.gitignore`, dùng `patches/` cho sửa đổi
- Chọn BibTeX thuần (không dùng Zotero GUI)
- **Chọn OpenRouter** cho testing phase (free models: Nemotron 3 Ultra 550B MoE)

**Infrastructure đã xác nhận:**
- Kaggle: 2× Tesla T4 (15.64GB each), ~29GB RAM
- HuggingFace: Mistral-7B-Instruct-v0.2 accessible
- OpenRouter: nvidia/nemotron-3-ultra-550b-a55b:free working

**Vấn đề:**
- ⚠️ OpenRouter free models đã thay đổi (Dec 2026): Updated pricing.json
- ⚠️ Syntax error trong test script: Fixed

**Ghi chú:**
- 🎉 TASK 1.0 acceptance criteria 100% met
- 💰 Chi phí đến giờ: $0.00 (all free tier)
- 🚀 Sẵn sàng bắt đầu TASK 1.1

---

## 🔥 CÔNG VIỆC ĐANG LÀM

**Hiện tại:** 🎉 TASK 1.1 hoàn thành! Chuẩn bị TASK 1.2 (Dataset preparation)

**TASK 1.1 ✅ HOÀN THÀNH 100%:**
- ✅ Đọc toàn văn LightAD.pdf (ICSE 2024, 13 pages)
- ✅ Đọc toàn văn LogFormer.pdf (AAAI 2024, 9 pages)
- ✅ Đọc toàn văn LogRAG.pdf (ISSRE 2024, 12 pages)
- ✅ Scan mã nguồn LightAD/, LogFormer/, LogRAG/
- ✅ Tạo `literature/01_core_papers_summary.md` (713 lines)
- ✅ Tóm tắt chi tiết từng bài (~800-1000 từ/bài)
- ✅ Bảng đối chiếu Paper vs Code (phát hiện discrepancies)
- ✅ Bảng so sánh 3 methods đầy đủ
- ✅ Key Insights + gaps cho LogRAG-TG (ND4)

**TASK 1.0 ✅ HOÀN THÀNH 100%:**
- ✅ Tạo cấu trúc thư mục đầy đủ
- ✅ Tạo `docs/setup_checklist.md` + `docs/openrouter_setup.md`
- ✅ Cập nhật `.gitignore` với quy tắc bảo mật
- ✅ Tạo `patches/` structure + README
- ✅ Khởi tạo `literature/02_papers.bib`
- ✅ Tạo `env/pricing.json` (OpenAI + OpenRouter)
- ✅ Tạo 2 test scripts (full setup + OpenRouter only)
- ✅ Setup Kaggle/HF/OpenRouter (người dùng hoàn tất)
- ✅ **ALL TESTS PASSED** (verified with real API calls)

**Kế hoạch tiếp theo:**
1. TASK 1.2: Download và preprocess HDFS_v1 + BGL datasets
2. TASK 1.3: Tạo taxonomy anomaly detection
3. Nháp Chương 1–2 luận văn

---

## ⚠️ VẤN ĐỀ & RỦI RO

### Vấn đề hiện tại
- Không có

### Rủi ro cần theo dõi
- **[HIGH]** LogRAG: RAM overflow, VRAM overflow, dependency conflicts → Giảm thiểu: Smoke test ở T2
- **[MEDIUM]** Quota GPU Kaggle (~30h/tuần) → Giảm thiểu: Checkpoint + cache + xếp lịch
- **[MEDIUM]** LogRAG khó tái lập / không hỗ trợ HDFS → Giảm thiểu: Làm LogRAG đầu tiên T3
- **[LOW]** GPT-4o-mini thay đổi giá → Giảm thiểu: Pin snapshot, ghi đơn giá theo ngày

---

## 📋 CHECKLIST TỔNG THỂ (theo Đề cương S01)

### Tháng 1
- [ ] Bảng tổng hợp ≥30 bài báo
- [ ] Bảng đặc điểm 2 dataset
- [ ] Pipeline tiền xử lý log
- [ ] Nháp Chương 1–2

### Tháng 2
- [ ] Taxonomy anomaly detection
- [ ] Khung khái niệm
- [ ] Môi trường sẵn sàng
- [ ] Nháp Chương 3

### Tháng 3
- [ ] Unified splits
- [ ] 3 baseline + 2 LLM
- [ ] RAG KB + metadata
- [ ] 40 runs validation
- [ ] Reproduction Report

### Tháng 4
- [ ] Bảng RQ1-RQ2
- [ ] Mann-Whitney U
- [ ] Mistral vs GPT
- [ ] Pareto + efficiency ratio
- [ ] Báo cáo thực nghiệm

### Tháng 5
- [ ] RQ4 (lỗi + giải thích)
- [ ] Case study
- [ ] Cây quyết định
- [ ] LogRAG-TG + ablation
- [ ] Nháp Ch.4-5

### Tháng 6
- [ ] Luận văn hoàn chỉnh
- [ ] Repository mã nguồn
- [ ] Slide bảo vệ

---

## 📊 THỐNG KÊ

### Tiến độ tổng thể
- **Tasks hoàn thành:** 0 / 81 (0%)
- **Deliverables:** 0 / 42 (0%)
- **Gates passed:** 0 / 6 (0%)

### Thời gian
- **Thời gian đã dùng:** 0 giờ
- **Thời gian ước lượng còn lại:** 295-380 giờ người + 84-140 giờ GPU

### Ngân sách
- **GPU Kaggle đã dùng:** 0 / ~180 giờ
- **API cost đã dùng:** $0 / ~$25 budget

---

## 🎓 HỌP VỚI GVHD

### Tháng 1 (Dự kiến cuối 01/2027)
- **Trạng thái:** ⬜ Chưa diễn ra
- **Nội dung:** Duyệt RQ, pipeline, 6 quyết định thiết kế (D1,D3,D6,D8,D9,D10)
- **Biên bản:** `reviews/month1.md`

### Tháng 2 (Dự kiến cuối 02/2027)
- **Trạng thái:** ⬜ Chưa diễn ra
- **Nội dung:** Duyệt Chương 2 + nháp Chương 3
- **Biên bản:** `reviews/month2.md`

### Tháng 5 (Dự kiến cuối 05/2027)
- **Trạng thái:** ⬜ Chưa diễn ra
- **Nội dung:** Duyệt Chương 4-5
- **Biên bản:** `reviews/month5.md`

### Tháng 6 (Dự kiến cuối 06/2027)
- **Trạng thái:** ⬜ Chưa diễn ra
- **Nội dung:** Duyệt luận văn hoàn chỉnh
- **Biên bản:** `reviews/month6.md`

---

## 📚 TÀI LIỆU THAM KHẢO

### File kế hoạch
- Đề cương: [`S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`](./S01.QuiTrinh.Mẫu%202_De%20cuong%20LVThS.md)
- Kế hoạch tuần: [`ke_hoach_thuc_hien.md`](./ke_hoach_thuc_hien.md)
- Kế hoạch agent: [`ke_hoach_agent_executable.md`](./ke_hoach_agent_executable.md)
- Changelog: [`CHANGELOG_ke_hoach.md`](./CHANGELOG_ke_hoach.md)
- Hướng dẫn: [`README_KE_HOACH.md`](./README_KE_HOACH.md)

### Mã nguồn gốc
- LightAD: `LightAD/` (ICSE 2024)
- LogFormer: `LogFormer/` (AAAI 2024)
- LogRAG: `LogRAG/` (ISSRE 2024)

### Bài báo
- LightAD: `LightAD.pdf`
- LogFormer: `LogFormer.pdf`
- LogRAG: `LogRAG.pdf`

---

**Lần cập nhật cuối:** 2026-12-16  
**Người cập nhật:** AI Agent (khởi tạo)  
**Lần cập nhật tiếp theo:** Sau khi hoàn thành TASK 1.0
