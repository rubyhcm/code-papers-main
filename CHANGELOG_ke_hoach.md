# CHANGELOG — HỆ THỐNG KẾ HOẠCH LUẬN VĂN

Ghi lại toàn bộ lịch sử rà soát và điều chỉnh giữa `S01.QuiTrinh.Mẫu 2_De cuong LVThS.md`, `ke_hoach_thuc_hien.md`, `ke_hoach_agent_executable.md` và `README_KE_HOACH.md`.

---

## 2026-12-16 — Phiên bản v2 (Rà soát toàn diện trước khi bắt đầu thực hiện)

### Lý do chỉnh sửa
Kiểm tra chéo hai file kế hoạch v1 với đề cương `S01.QuiTrinh.Mẫu 2_De cuong LVThS.md` và mã nguồn thực tế (`LightAD/`, `LogFormer/`, `LogRAG/`) phát hiện nhiều mâu thuẫn nghiêm trọng khiến kế hoạch v1 **không thể thực thi trực tiếp** nếu chạy theo từng lệnh đã viết.

### Các lỗi nghiêm trọng ở v1 đã khắc phục

#### 1. Mâu thuẫn trực tiếp với đề cương `S01`
- **Sai phiên bản dataset:** `ke_hoach_agent_executable.md` dùng `HDFS_v3` (14,8 triệu dòng) trong toàn bộ T1–T6 thay vì **HDFS_v1** (11,17 triệu dòng / 575.061 block, 2,93% bất thường).
- **Sai cách chia dữ liệu & định dạng lưu:** v1 chia BGL 80/10/10 bằng cửa sổ đếm 20 dòng và xuất `.csv`, trái với đề cương (BGL 70/15/15 theo thời gian, cửa sổ trượt **20s/10s**, unified splits định dạng **`.npz`**).
- **Sai cấu hình phần cứng & phần mềm:** v1 lẫn lộn giữa Kaggle 2× T4 với **NVIDIA RTX 3090 / 24 GB VRAM / 32 GB RAM / Python 3.8 / PyTorch 1.13 / CUDA 11.7 / scikit-learn 1.3** (xuất hiện ở cả `ke_hoach_thuc_hien.md` dòng 291, 307 và `ke_hoach_agent_executable.md` T2, T6).
- **Thiếu GPT-4o-mini & chi phí API ở T3–T4:** `ke_hoach_thuc_hien.md` T3–T4 quên GPT-4o-mini, bỏ sót bảng so sánh Mistral-7B vs GPT-4o-mini và chi phí API trong RQ2/RQ3; `ke_hoach_agent_executable.md` vẫn dùng `gpt-3.5-turbo` (giá cứng `$0.002/1K`).
- **Sai tập seed và kiểm định thống kê:** `ke_hoach_agent_executable.md` dùng `SEEDS = [42, 123, 456, 789, 2024]` và kiểm định `wilcoxon` thay vì `42, 43, 44, 45, 46` và **Mann-Whitney U** như đề cương.
- **Thiếu giao thức đo chi phí của đề cương:** v1 thiếu warmup 10 + đo 100 mẫu cho độ trễ, thiếu luồng polling 0,1s cho bộ nhớ đỉnh NVML/psutil, thiếu `efficiency ratio` & CI 95% trong RQ3, thiếu kiểm soát rò rỉ RAG (`train` cho val → `train+val` cho test) và thiếu ablation tiền xử lý trong `ke_hoach_agent_executable.md`.

#### 2. Sai lệch so với mã nguồn thực tế trong repo
- **LightAD:** không có `config.py` hay `main_bgl.py` (BGL dùng `main_super.py` với `semantics_match`); `main_hdfs.py` hardcode `/mnt/ssd1/...`; tiền xử lý gốc bỏ token chứa chữ số (không dùng Drain); KNN/DT/SLFN đều là **supervised** (v1 gán nhầm LightAD-KNN là unsupervised).
- **LogFormer:** không dùng HuggingFace `bert-base`, không có CLI `--dataset`/`--epochs`/`--seed`, không có `output_attentions=True` (dùng `nn.MultiheadAttention` tự định nghĩa); có lỗi lệch tên file `.npz` giữa `preprocess_bgl.py` (`_data.npz`) và `train_transformer.py` (`_training.npz`); lưu vector 768 chiều cho từng dòng gây tràn RAM 29 GB.
- **LogRAG:** dùng **Chroma** + `OpenAIEmbeddings("text-embedding-ada-002")` (không phải FAISS); `bgl.py` nhân bản tensor 768 chiều theo từng dòng gây tràn RAM; `RAG.py` nạp Mistral FP32 gây OOM trên T4 16 GB, hardcode `gpt-3.5-turbo` ở hàm fallback `ask_ChatGPT`, và gõ nhầm cột `frequency_intest`; gọi LLM theo **unique `EventTemplate`**, không phải từng dòng; chưa hỗ trợ HDFS.
- **Log parsing & nhãn:** v1 dùng `Drain3` với key không tồn tại `result['matched']`, và ghép nhãn sai bằng index dòng (`merge(..., left_index=True, right_index=True)`) cho cả HDFS (`anomaly_label.csv` gắn theo `BlockId`) lẫn BGL (nhãn nằm ở token đầu mỗi dòng `BGL.log`).
- **Tài nguyên sẵn có & citation:** 3 repo và 3 PDF đã có sẵn trong workspace nhưng v1 bảo `git clone` lại; DOI LightAD sai (`3639180` thay vì `3623308`); citation `PLELog` bị sai hoàn toàn (ASE 2023 Prompt Learning thay vì ICSE 2021 Probabilistic Label Estimation).

#### 3. Tối ưu hóa lộ trình & tính khoa học
- **Đưa Smoke Test cả 3 repo lên T2 (Task 2.9)** và **đẩy LogRAG lên Tuần 2 của T3** để lộ sớm mọi rủi ro VRAM/RAM/dependency.
- **Bổ sung Task 1.0** chuẩn bị hạ tầng (xác thực Kaggle, HF token, OpenAI limit, quản lý git).
- **Xây dựng Data Contract chung** (`data/splits/*.npz` + `runs/<method>/<dataset>/<variant>/<split>/seed<k>/` + `runs/test_access.log`) giúp tách biệt rõ code chạy mô hình và code phân tích RQ1–RQ4.
- **Bổ sung 12 quyết định thiết kế tường minh (D1–D12)**, trong đó làm rõ: đơn vị đánh giá thống nhất (D1), embedding cục bộ chung cho cả 2 LLM backbone (D6), xử lý PR-AUC nhị phân của LogRAG (D8), thiết kế **LogRAG-TG xử lý unseen template bằng ngữ cảnh block/cửa sổ + PPMI** (D9), đo `Precision@K` bằng diagnostic index (D10), và coi các chỉ tiêu ND4 là **giả thuyết khoa học H1–H3** thay vì điều kiện pass/fail cứng (D12).
- **Kéo Task 5.1*–5.2* (phân tích yếu điểm LogRAG & dựng ma trận co-occurrence) sang Tuần 4 của T4** để giảm quá tải cho T5.
- **Khắc phục lỗi đánh số & trùng lặp** trong `ke_hoach_agent_executable.md` (T5 từng nhảy số từ 5.8–5.11 ngược về 5.5–5.9; phần cuối bị lặp hai đoạn trạng thái mâu thuẫn nhau).
- **Thay rubric đánh giá khả năng giải thích từ gắn sao cảm tính sang thang 1–5 có giải trình trên cùng tập ≥15 mẫu** và thêm **Cohen's κ** kiểm tra độ nhất quán gán nhãn lỗi RQ4.
- **Cập nhật `README_KE_HOACH.md`** phân định rõ file Active (v2) vs file Legacy (`de_cuong_chi_tiet_tong_hop.md`, `chart-1.html`, `notes.md`).
