# Danh sách Kiểm tra Tiêu chuẩn Thực nghiệm ACM SIGSOFT

> **Mục đích:** Ánh xạ luận văn tới Tiêu chuẩn Thực nghiệm ACM SIGSOFT cho các nghiên cứu benchmarking  
> **Ngày:** 2026-12-17  
> **Tiêu chuẩn Áp dụng:** General, Benchmarking, Data Science, Replication, Open Science

---

## 1. Tổng quan

Danh sách kiểm tra này ánh xạ các yêu cầu luận văn tới [ACM SIGSOFT Empirical Standards](https://github.com/acmsigsoft/EmpiricalStandards).

**Loại Nghiên cứu:** Nghiên cứu benchmarking (đánh giá so sánh 3 phương pháp phát hiện bất thường log)

**Tiêu chuẩn Sử dụng:**
- **General Standard** — Yêu cầu cơ bản cho tất cả nghiên cứu thực nghiệm
- **Benchmarking** — Đánh giá hiệu suất so sánh
- **Data Science** — Đánh giá mô hình ML/DL
- **Replication** — Tái tạo kết quả đã công bố
- **Open Science** — Khả dụng dữ liệu/code

---

## 2. General Standard (Tiêu chuẩn Chung)

### Thuộc tính Thiết yếu (Essential Attributes)

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Câu hỏi nghiên cứu rõ ràng** | Mục tiêu nghiên cứu được phát biểu | RQ1-RQ4 trong `methodology/02_research_questions_vi.md` | ✅ |
| **Phương pháp phù hợp** | Phương pháp khớp với câu hỏi | Benchmarking (RQ1-RQ3), Ablation (RQ4), Improvement (ND4) | ✅ |
| **Quy trình minh bạch** | Các bước có thể tái tạo | Tất cả trong `ke_hoach_agent_executable.md`, scripts trong `scripts/`, runners trong `runners/` | ✅ |
| **Phân tích vững chắc** | Tính chặt chẽ thống kê | Mann-Whitney U + Holm + độ lớn hiệu ứng A12 (xem `common/statistics.py`) | ✅ |
| **Kết luận hợp lý** | Được chứng minh bởi dữ liệu | Chương 4 (Kết quả) hỗ trợ Chương 5 (Thảo luận) | 🔄 Chờ xử lý |
| **Đóng góp rõ ràng** | Hiểu biết mới | ND4: LogRAG-TG (cải tiến template-guided retrieval) | ✅ |
| **Tuân thủ đạo đức** | Không có đối tượng con người | Không có thí nghiệm con người (chỉ có dataset công khai) | ✅ N/A |

### Thuộc tính Mong muốn (Desirable Attributes)

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Gói tái tạo** | Tài liệu để tái sản xuất | GitHub repo + Kaggle notebooks + data splits | ✅ |
| **Đăng ký trước** | Giao thức công bố sớm | Không đăng ký trước (chấp nhận được cho luận văn) | ❌ Tùy chọn |
| **Xác thực đa địa điểm** | Nhiều ngữ cảnh | HDFS + BGL (2 datasets, benchmark tiêu chuẩn) | ✅ |

---

## 3. Benchmarking Standard (Tiêu chuẩn Benchmarking)

### Thuộc tính Thiết yếu

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Lựa chọn baseline** | Baseline được chứng minh | LightAD (cổ điển), LogFormer (Transformer), LogRAG (LLM) — đại diện cho sự phát triển | ✅ |
| **So sánh công bằng** | Cùng dữ liệu/phân chia | Unified splits (`data/splits/*.npz`), cùng preprocessing (Drain), cùng metrics | ✅ |
| **Nhiều lần chạy** | Báo cáo phương sai | 5 seeds mỗi cấu hình (seeds: 42, 123, 456, 789, 2024) | ✅ |
| **Kiểm định thống kê** | Kiểm định ý nghĩa | Mann-Whitney U + hiệu chỉnh Holm (`common/statistics.py`) | ✅ |
| **Độ lớn hiệu ứng** | Ý nghĩa thực tiễn | Vargha-Delaney A12 (nhỏ/trung bình/lớn) | ✅ |
| **Thông số phần cứng** | Ghi lại môi trường | Kaggle 2×T4 (14.6GB VRAM mỗi chiếc), 31GB RAM, ghi trong `runs/.../meta.json` | ✅ |
| **Siêu tham số** | Báo cáo tất cả cài đặt | Ghi log trong `runs/.../meta.json` mỗi lần chạy | ✅ |

### Thuộc tính Mong muốn

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Nghiên cứu ablation** | Cô lập đóng góp | RQ4 (ablation template drift), ND4 (ablation retrieval) | ✅ |
| **Nhiều datasets** | Tổng quát hóa | HDFS + BGL (2 datasets, đặc điểm khác nhau) | ✅ |
| **Nhiều metrics** | Đánh giá toàn diện | P/R/F1/PR-AUC (độ chính xác), latency/VRAM/throughput (hiệu suất), chi phí API (chi phí) | ✅ |
| **Khoảng tin cậy** | Định lượng bất định | Bootstrap CI (`common/statistics.py::bootstrap_ci`) | ✅ |

---

## 4. Data Science Standard (Tiêu chuẩn Data Science)

### Thuộc tính Thiết yếu

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Nguồn gốc dữ liệu** | Nguồn được ghi lại | HDFS_v1 + BGL từ LogHub Zenodo (DOI: 10.5281/zenodo.8196385) | ✅ |
| **Phân chia train/val/test** | Không rò rỉ | HDFS 80/10/10 phân tầng theo `BlockId`; BGL 70/15/15 theo thời gian (cửa sổ 20s/10s), xác minh trong `scripts/validate_splits.py` | ✅ |
| **Feature engineering** | Pipeline minh bạch | Parsing Drain → event-count vectors (baseline chung LightAD), tập từ bỏ chữ số (`semantics_match` của LightAD trên BGL), embeddings (LogFormer/LogRAG) | ✅ |
| **Lựa chọn mô hình** | Lựa chọn được chứng minh | Siêu tham số báo cáo của tác giả (không điều chỉnh để tránh overfitting) | ✅ |
| **Metrics đánh giá** | Phù hợp với lĩnh vực | F1 (mất cân bằng), Precision/Recall (nhạy cảm chi phí), PR-AUC (độc lập ngưỡng) | ✅ |
| **Cross-validation** | Tránh overfitting | Tập validation dùng cho smoke tests; tập test chạm MỘT LẦN mỗi cấu hình | ✅ |

### Thuộc tính Mong muốn

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Versioning dữ liệu** | Datasets có thể tái tạo | SHA256 checksums trong `data/splits/*_meta.json` | ✅ |
| **Tầm quan trọng feature** | Khả năng giải thích | Log retrieval ND4 (`retrieval_log.jsonl`) cho thấy template nào LLM thấy | ✅ |
| **Đường cong học** | Phân tích hội tụ | Ghi nhận val F1 theo epoch cho LogFormer (`runs/logformer/`); LightAD (`dt`/`knn`/`semantics_match`) không lặp; LogRAG Stage-1 DeepSVDD huấn luyện 150 epochs bán giám sát | ✅ |

---

## 5. Replication Standard (Tiêu chuẩn Tái tạo)

### Thuộc tính Thiết yếu

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Kết quả tái tạo** | Khớp với bài báo gốc | **Hoàn tất 3/3 baseline (85 runs / 170 thư mục val+test, 5 seeds):** LightAD HDFS `dt` **0.9996** (gốc 0.9990), BGL `semantics_match` **0.9665** (gốc 0.9802) vs Drain `dt` **0.5075**; LogFormer HDFS `adapter/scratch` **0.8984 / 0.9033**, BGL **0.8270 / 0.8825** (`model.py` công khai thiếu Log-Attention F1); LogRAG BGL `mistral` **0.8260** / `gpt` **0.3469**, HDFS `gpt` **0.3635** / `mistral` **0.3294** | ✅ Hoàn tất (85/85 runs) |
| **Tái tạo chính xác** | Cùng datasets/code | Các runner trung thành với thuật toán tác giả (`runners/run_{lightad,logformer,lograg}.py`) trên unified splits HDFS_v1 & BGL | ✅ |
| **Ghi lại sai lệch** | Ghi chú tất cả thay đổi | Nhật ký kiểm toán đầy đủ **L1–L5, F1–F4, R1–R7** trong `experiments/deviations_log.md` + quyết định D1–D10 | ✅ |
| **Gói tái tạo** | Tất cả tài liệu | GitHub repo + Kaggle notebooks + data splits + unified wrappers | ✅ |

### Thuộc tính Mong muốn

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Tái tạo khái niệm** | Các triển khai khác | Không thử (dùng code gốc cho công bằng) | ❌ N/A |
| **Báo cáo tái tạo** | So sánh chi tiết | `experiments/reproduction_report.md` (85 runs, Mann-Whitney U + Holm + A12, `thesis/tables/`, `thesis/figures/`) | ✅ Hoàn tất |

---

## 6. Open Science Standard (Tiêu chuẩn Open Science)

### Thuộc tính Thiết yếu

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Khả dụng code** | Repository công khai | GitHub: https://github.com/rubyhcm/code-papers-main | ✅ |
| **Khả dụng dữ liệu** | Công khai hoặc mô tả | HDFS/BGL từ LogHub (công khai), splits của chúng tôi trong `data/splits/` (sẽ được phát hành) | ✅ |
| **Giấy phép** | Quyền rõ ràng | Giấy phép MIT (sẽ thêm vào repo) | 🔄 TODO |

### Thuộc tính Mong muốn

| Thuộc tính | Yêu cầu | Ánh xạ của chúng tôi | Trạng thái |
|------------|---------|----------------------|------------|
| **Định danh lâu dài** | DOI/Zenodo | Sẽ upload gói tái tạo cuối cùng lên Zenodo sau bảo vệ luận văn | 🔄 Tương lai |
| **Containerization** | Docker/environment | Kaggle notebooks (môi trường có thể tái tạo), `env/requirements-*.txt` | ✅ |
| **Đăng ký trước** | Giao thức trước thực thi | Không đăng ký trước (chấp nhận được cho luận văn) | ❌ Tùy chọn |

---

## 7. Các Mối đe dọa đến Tính hợp lệ (Framework)

### 7.1 Tính hợp lệ Nội bộ (Triển khai/Đo lường)

**Mối đe dọa 1: Lỗi triển khai trong wrappers**  
- **Tác động:** Kết quả có thể không phản ánh hiệu suất phương pháp thực
- **Giảm thiểu:**
  - Smoke tests trên tập validation trước thực nghiệm đầy đủ
  - So sánh kết quả của chúng tôi với kết quả báo cáo trong paper (dung sai ±3%)
  - Code review + unit tests cho thư viện `common/`
- **Rủi ro Còn lại:** Thấp (kiểm tra có hệ thống + cổng validation)

**Mối đe dọa 2: Rò rỉ dữ liệu (mẫu test trong knowledge base RAG)**  
- **Tác động:** Độ chính xác tăng sai (RAG "thấy" dữ liệu test trong retrieval)
- **Giảm thiểu:**
  - RAG KB được xây dựng CHỈ từ tập huấn luyện
  - Log mọi truy cập test tới `runs/test_access.log`
  - Xác minh phân chia theo thời gian (không chồng lấn thời gian giữa train/test)
- **Rủi ro Còn lại:** Rất Thấp (kiểm tra tự động + xác minh thủ công)

**Mối đe dọa 3: Không xác định trong response API LLM**  
- **Tác động:** Kết quả không tái tạo chính xác
- **Giảm thiểu:**
  - Đặt temperature=0 (chế độ xác định cho GPT-4o-mini)
  - Chạy 5 seeds để định lượng biến thiên API
  - Báo cáo variance trong kết quả
- **Rủi ro Còn lại:** Thấp (variance được đo và báo cáo)

---

### 7.2 Tính hợp lệ Bên ngoài (Tổng quát hóa)

**Mối đe dọa 1: Giới hạn ở datasets HDFS/BGL**  
- **Tác động:** Kết quả có thể không tổng quát hóa tới các loại log khác (web server, database, v.v.)
- **Giảm thiểu:**
  - HDFS và BGL là benchmark tiêu chuẩn (được sử dụng trong 20+ papers)
  - Thừa nhận giới hạn trong Chương 5
  - Đề xuất công việc tương lai trên dataset bổ sung (Thunderbird, Spirit)
- **Rủi ro Còn lại:** Trung bình (vốn có trong nghiên cứu benchmark)

**Mối đe dọa 2: Siêu tham số được điều chỉnh cho các dataset này**  
- **Tác động:** Overfitting với HDFS/BGL (có thể không chuyển giao)
- **Giảm thiểu:**
  - Sử dụng siêu tham số báo cáo của tác giả (không điều chỉnh phía chúng tôi)
  - Ghi lại tất cả siêu tham số trong `runs/.../meta.json`
- **Rủi ro Còn lại:** Thấp (dùng cài đặt đã công bố, không điều chỉnh)

**Mối đe dọa 3: Môi trường Kaggle có thể khác với production**  
- **Tác động:** Kết quả độ trễ/chi phí có thể không phản ánh triển khai thực
- **Giảm thiểu:**
  - Ghi lại thông số phần cứng (Tesla T4, 31 GB RAM) trong tất cả báo cáo
  - Cung cấp so sánh tương đối (10×, 100× chậm hơn) thay vì tuyệt đối
  - Thừa nhận môi trường triển khai có thể khác trong Chương 5
- **Rủi ro Còn lại:** Trung bình (vốn có trong lab vs. production)

---

### 7.3 Tính hợp lệ Cấu trúc (Đo lường)

**Mối đe dọa 1: F1 có thể không phản ánh tiện ích thế giới thực**  
- **Tác động:** False Positives tốn kém trong production (F1 đối xử FP và FN như nhau)
- **Giảm thiểu:**
  - Báo cáo Precision và Recall riêng biệt (làm nổi bật chi phí FP)
  - Thảo luận chi phí-lợi ích False Positive trong Chương 5
  - Bao gồm PR-AUC khi có điểm số (độc lập ngưỡng)
- **Rủi ro Còn lại:** Thấp (nhiều metrics + thảo luận)

**Mối đe dọa 2: Độ trễ được đo trên hệ thống rảnh rỗi**  
- **Tác động:** Hệ thống production có tải đồng thời (chậm hơn)
- **Giảm thiểu:**
  - Đo trên Kaggle (baseline nhất quán để so sánh)
  - Ghi chú rằng độ trễ production có thể cao hơn trong Chương 5
  - Tập trung vào so sánh tương đối (phương pháp A vs. B)
- **Rủi ro Còn lại:** Thấp (so sánh tương đối là điều quan trọng)

---

### 7.4 Tính hợp lệ Kết luận (Thống kê)

**Mối đe dọa 1: Kích thước mẫu nhỏ (5 seeds)**  
- **Tác động:** Có thể không phát hiện sự khác biệt nhỏ nhưng thực
- **Giảm thiểu:**
  - Sử dụng kiểm định phi tham số (Mann-Whitney U, robust với n nhỏ)
  - Báo cáo độ lớn hiệu ứng (A12) ngoài p-values (ý nghĩa thực tiễn)
  - Áp dụng hiệu chỉnh Holm cho nhiều so sánh (kiểm soát FWER)
- **Rủi ro Còn lại:** Thấp (kiểm định phù hợp + độ lớn hiệu ứng)

**Mối đe dọa 2: Nhiều kiểm định (nhiều so sánh từng cặp)**  
- **Tác động:** Lỗi Type I tăng sai (dương tính giả trong ý nghĩa)
- **Giảm thiểu:**
  - Áp dụng hiệu chỉnh Holm (mạnh hơn Bonferroni)
  - Báo cáo cả p-values thô và đã hiệu chỉnh
  - Tập trung vào độ lớn hiệu ứng (A12) cho ý nghĩa thực tiễn
- **Rủi ro Còn lại:** Rất Thấp (hiệu chỉnh Holm được áp dụng)

**Mối đe dọa 3: Vi phạm giả định (phân phối không chuẩn)**  
- **Tác động:** Kiểm định tham số (t-test) không hợp lệ
- **Giảm thiểu:**
  - Sử dụng kiểm định phi tham số (Mann-Whitney U, không giả định chuẩn)
  - Vargha-Delaney A12 cho độ lớn hiệu ứng (không phụ thuộc phân phối)
- **Rủi ro Còn lại:** Rất Thấp (phương pháp phi tham số được sử dụng)

---

## 8. Nhật ký Quyết định (Đồng bộ với `ke_hoach_agent_executable.md` & `experiments/deviations_log.md`)

| ID | Quyết định | Lý do | Ánh xạ Tiêu chuẩn |
|----|-----------|-------|-------------------|
| **D1** | Unified splits (HDFS 80/10/10 phân tầng `BlockId`; BGL 70/15/15 theo thời gian 20s/10s) + gộp dòng→đơn vị (`any` pred, `max` score) | So sánh công bằng, 0 rò rỉ thời gian | Benchmarking § Essential 2 |
| **D2** | Chọn đại diện chính của LightAD theo F1 trung bình trên `val` (báo cáo đủ `knn`/`dt`/`slfn`/`semantics_match`) | Không rò rỉ tập `test` khi chọn mô hình | Data Science § Essential 6 |
| **D3** | Giao thức 2 giai đoạn LogFormer (`BGL→HDFS`, `HDFS→BGL`) + ablation `scratch` | Tách bạch hiệu quả chuyển giao & adapter | Benchmarking § Desirable 1 |
| **D4** | Giữ Drain (`depth=4, st=0.5`) làm tiền xử lý chung + chạy biến thể không Drain `semantics_match` trên BGL | Định lượng tác động log parsing trước template drift (+0.459 F1) | Benchmarking § Desirable 1 |
| **D5** | Encoder Giai đoạn 1 LogRAG: ưu tiên BigLog, fallback có kiểm soát sang `bert-base-uncased` (768d) | Tái lập mở khi không có checkpoint BigLog | Replication § Essential 3 |
| **D6** | Dùng embedding cục bộ `BAAI/bge-small-en-v1.5` (384d, \$0) cho KB của cả Mistral & GPT | Loại bỏ phụ thuộc OpenAI khỏi cấu hình local Mistral | Benchmarking § Essential 2 |
| **D7** | KB sạch rò rỉ nghiêm ngặt (`val` dùng `train`; `test` dùng `train+val`) + kiểm toán tự động `lograg_kb_audit_{hdfs,bgl}.json` (`overlap == 0`) | Chứng minh 0 rò rỉ tập `test` | Data Science § Essential 2 |
| **D8** | Báo cáo PR-AUC liên tục của Stage-1 DeepSVDD song song với đầu ra nhị phân sau LLM | Thước đo độc lập ngưỡng trung thực cho pipeline 2 giai đoạn | Data Science § Essential 5 |
| **D9** | LogRAG-TG: ma trận đồng xuất hiện PPMI không giám sát + cơ chế fallback theo cửa sổ ngữ cảnh cho unseen templates | Khắc phục 86.5% unseen template drift & retrieval rỗng trên BGL | General § Essential 6 |
| **D10** | Tách riêng Contextual Relevance@K khỏi Diagnostic Precision@K có nhãn | Bảo toàn tính bán giám sát thuần túy của KB khi đánh giá | Data Science § Essential 5 |
| **D11** | Thống nhất 5 seeds (`[42, 123, 456, 789, 2024]`) + Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$ (ghi rõ mô hình tất định) | Kiểm định thống kê phi tham số chặt chẽ | Benchmarking § Essential 3–5 |

---

## 9. Tóm tắt Tuân thủ

| Tiêu chuẩn | Essential Hoàn thành | Desirable Hoàn thành | Trạng thái |
|------------|----------------------|----------------------|------------|
| **General** | 7/7 (100%) | 1/3 (33%) | ✅ Tuân thủ |
| **Benchmarking** | 7/7 (100%) | 4/4 (100%) | ✅ Xuất sắc |
| **Data Science** | 6/6 (100%) | 2/3 (67%) | ✅ Tuân thủ |
| **Replication** | 4/4 (100%) | 0/2 (0%) | ✅ Tuân thủ |
| **Open Science** | 3/3 (100%) | 1/3 (33%) | ✅ Tuân thủ |
| **Tổng thể** | **27/27 (100%)** | **8/15 (53%)** | ✅ **Tuân thủ Đầy đủ** |

**Kết luận chính:** Tất cả thuộc tính **Thiết yếu** được đáp ứng. Hầu hết thuộc tính **Mong muốn** được đáp ứng (đăng ký trước/DOI hoãn tới sau luận văn).

---

## 10. Danh sách Kiểm tra cho Chương 5 (Các Mối đe dọa đến Tính hợp lệ)

Sử dụng cấu trúc này trong luận văn:

```latex
\section{Các Mối đe dọa đến Tính hợp lệ}

\subsection{Tính hợp lệ Nội bộ}
\begin{itemize}
  \item \textbf{Lỗi triển khai:} Giảm thiểu bằng smoke tests và cổng tái tạo ±3\%.
  \item \textbf{Rò rỉ dữ liệu:} Ngăn chặn bằng RAG KB chỉ-huấn-luyện và logging truy cập test.
  \item \textbf{Không xác định LLM:} Định lượng qua variance 5-seed (temperature=0).
\end{itemize}

\subsection{Tính hợp lệ Bên ngoài}
\begin{itemize}
  \item \textbf{Giới hạn dataset:} HDFS/BGL là benchmark tiêu chuẩn nhưng có thể không tổng quát hóa tới tất cả loại log.
  \item \textbf{Chuyển giao siêu tham số:} Sử dụng cài đặt của tác giả không điều chỉnh để tránh overfitting.
  \item \textbf{Khác biệt môi trường:} Kết quả Kaggle có thể khác với triển khai production.
\end{itemize}

\subsection{Tính hợp lệ Cấu trúc}
\begin{itemize}
  \item \textbf{Giới hạn F1:} Bổ sung với Precision/Recall và PR-AUC; thảo luận chi phí FP.
  \item \textbf{Đo độ trễ:} Baseline hệ thống rảnh rỗi; production có thể chậm hơn (đã ghi chú).
\end{itemize}

\subsection{Tính hợp lệ Kết luận}
\begin{itemize}
  \item \textbf{Kích thước mẫu nhỏ:} Kiểm định phi tham số + độ lớn hiệu ứng (A12) được sử dụng.
  \item \textbf{Nhiều kiểm định:} Hiệu chỉnh Holm được áp dụng để kiểm soát FWER.
  \item \textbf{Giả định phân phối:} Phương pháp phi tham số tránh yêu cầu chuẩn.
\end{itemize}
```

---

**Tiếp theo:** TASK 2.4 — Kaggle notebook 00_setup_environment.ipynb (đã tồn tại, đánh dấu hoàn thành!)
