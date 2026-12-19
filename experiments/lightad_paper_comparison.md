# BÁO CÁO ĐỐI CHIẾU KẾT QUẢ THỰC NGHIỆM LIGHTAD VỚI BÀI BÁO GỐC (ICSE 2024)

> **Bài báo gốc:** Boxi Yu, Jiayi Yao, Qiuai Fu, Zhiqing Zhong, Haotian Xie, Yaoliang Wu, Yuchi Ma, and Pinjia He (2024), *"Deep Learning or Classical Machine Learning? An Empirical Study on Log-Based Anomaly Detection"*, IEEE/ACM 46th International Conference on Software Engineering (ICSE '24), DOI: `10.1145/3597503.3623308` (`LightAD.pdf`).  
> **Nguồn dữ liệu thực nghiệm luận văn:** 35 runs chính thức 5 seeds (`[42, 123, 456, 789, 2024]`) = 70 thư mục `val+test` tại `runs/lightad/`, tổng hợp tự động tại `thesis/tables/all_runs_raw.csv`, `thesis/tables/table_rq1_accuracy.md`, `thesis/tables/table_rq2_rq3_efficiency_cost.md`.  
> **Ngày lập báo cáo:** 2026-12-19

---

## 1. So sánh thiết lập thực nghiệm

| Tiêu chí | Bài báo gốc (`LightAD.pdf`, §3.2–3.4 & Table 1) | Thực nghiệm luận văn (`runners/run_lightad.py`, Quy ước D1–D11) |
|---|---|---|
| **Phần cứng đo** | Linux workstation (192 GB RAM, RTX A6000 GPU) | Kaggle CPU (`0 MB` VRAM, ~`1.02–1.82 GB` peak RAM) |
| **Số lần chạy** | 5 lần (lấy trung bình) | 5 seeds cố định `[42, 123, 456, 789, 2024]` (`mean ± std` + 95% CI) |
| **Phân chia HDFS_v1** | `80/20` ngẫu nhiên theo `BlockId` (không có `val`) | `80/10/10` phân tầng theo `BlockId` (`460,048 / 57,506 / 57,507` blocks) |
| **Phân chia BGL** | `80/20` theo thời gian (không có `val`) | `70/15/15` theo thời gian (`36,274 / 27,345 / 22,791` cửa sổ) |
| **Đơn vị đánh giá BGL** | Cửa sổ cố định **10 dòng / bước 10** (§4.1, trang 5) | Cửa sổ trượt **20 giây / bước 10 giây** (tạo độc lập trong từng tập) |
| **Tiền xử lý HDFS** | Tách token theo khoảng trắng, bỏ token chứa số → event-count vector (Fig. 2) | Drain parser (`29` templates) → event-count vector |
| **Tiền xử lý BGL** | `KNN (N=1)` Jaccard trên log giữ phần header từ cột 8 (`RAS KERNEL INFO/FATAL ...`, Fig. 3); `DT`/`SLFN` để `N/A` | Chạy **song song cả 2**: (1) `semantics_match` thuần `Content` (bóc sạch header `FATAL`/`INFO`, 100% tập train, vector hóa CSR); (2) Drain count-vector cho `DT`/`KNN`/`SLFN` để đo trực tiếp tác động của template drift |
| **Chỉ số báo cáo** | Precision, Recall, F1, Train/Infer time | Bổ sung PR-AUC, FPR, latency (ms), throughput (u/s), Peak RAM, kiểm định Mann-Whitney U + Holm + Vargha-Delaney $A_{12}$ |

---

## 2. So sánh độ chính xác (Precision / Recall / F1 — đối chiếu Table 2, trang 5)

### 2.1. Tập dữ liệu HDFS_v1 (block-wise)

| Biến thể | Bài báo gốc (`Table 2`)<br>P / R / **F1** | Kết quả luận văn (`Test`, 5 seeds)<br>P / R / **F1 (mean ± std)** | PR-AUC | Sai lệch ΔF1 | Nhận xét tái lập |
|---|---|---|---:|---:|---|
| **DT** | 0.9988 / 0.9991 / **0.9990** | 0.9994 / 0.9999 / **0.9996 ± 0.0001** | 0.9999 | **+0.0006** | ✅ Khớp gần tuyệt đối (`1.0` FP, `0.2` FN / `57,507` blocks) |
| **KNN (N=1)** | 0.9986 / 1.0000 / **0.9988** | 0.9988 / 0.9994 / **0.9991 ± 0.0000** | 0.9994 | **+0.0003** | ✅ Khớp gần tuyệt đối (`2.0` FP, `1.0` FN) |
| **SLFN** | 0.9962 / 0.9962 / **0.9962** | 0.9940 / 0.9974 / **0.9957 ± 0.0034** | 0.9973 | **-0.0005** | ✅ Khớp sát trong biên độ ±1 độ lệch chuẩn |

- **Thứ tự xếp hạng khớp 100% bài báo gốc:** `DT > KNN > SLFN`.
- Toàn bộ 3 biến thể chỉ lệch tối đa **±0.0006 F1** (≤ 0.06%), khẳng định độ trung thực tái lập trên HDFS.

### 2.2. Tập dữ liệu BGL (message-wise → cửa sổ)

| Biến thể | Bài báo gốc (`Table 2`)<br>P / R / **F1** | Kết quả luận văn (`Val` & `Test`, 5 seeds)<br>P / R / **F1 (mean ± std)** | PR-AUC | Sai lệch ΔF1 (Test) | Nhận xét tái lập |
|---|---|---|---:|---:|---|
| **KNN (N=1) Jaccard** (`semantics_match`, không parser) | 0.9747 / 0.9858 / **0.9802** | **Val:** 0.9961 / 0.9917 / **0.9939**<br>**Test:** 0.9661 / 0.9668 / **0.9665 ± 0.0000** | 0.9862 | **-0.0137** *(Test)*<br>**+0.0137** *(Val)* | ✅ Rất sát và chặt chẽ hơn bài báo gốc (`49` FP, `48` FN / `22,791` windows) |
| **DT** (Drain count-vector) | `N/A` *(không đánh giá)* | **Val:** 0.7735<br>**Test:** 0.9673 / 0.3440 / **0.5075 ± 0.0050** | 0.3744 | Mở rộng của luận văn | ✅ Định lượng hóa sụt giảm `-0.4590` F1 do 83.5% unseen-template drift ($p=0.0073, A_{12}=1.00$) |
| **SLFN** (Drain count-vector) | `N/A` *(không đánh giá)* | **Val:** 0.7735<br>**Test:** 0.9377 / 0.3346 / **0.4930 ± 0.0147** | 0.4577 | Mở rộng của luận văn | ✅ Sụt `-0.4734` F1 so với `semantics_match` ($p=0.0075, A_{12}=1.00$) |
| **KNN** (Drain count-vector) | `N/A` *(không đánh giá)* | **Val:** 0.6335<br>**Test:** 0.9194 / 0.2918 / **0.4430 ± 0.0000** | 0.3720 | Mở rộng của luận văn | ✅ Sụt `-0.5234` F1 so với `semantics_match` ($p=0.0040, A_{12}=1.00$) |

---

## 3. So sánh hiệu năng thời gian & tài nguyên (đối chiếu Table 4, trang 6)

| Dataset | Biến thể | Bài báo gốc (`Table 4`)<br>Train / Infer (s) | Kết quả luận văn<br>Train / Infer (s) | Độ trễ trung bình | Thông lượng (u/s) | Peak RAM (MB) | Nhận xét |
|---|---|---:|---:|---:|---:|---:|---|
| **HDFS** | **DT** | 2.3986 / **0.2994** | **1.1662** / 0.5767 | 0.30 ms | 99,721.9 | 1,023.7 | ✅ Cùng bậc tốc độ (< 2s) |
| **HDFS** | **KNN (N=1)** | **1.8742** / 2.3104 | 5.5981 / **0.5955** | 1.69 ms | 96,677.1 | 1,113.0 | ✅ Infer nhanh hơn ~3.9× nhờ cache vector duy nhất |
| **HDFS** | **SLFN** | 29.8954 / 0.4844 | **23.3117** / 0.5765 | 0.37 ms | 99,760.3 | 1,024.7 | ✅ Khớp rất sát |
| **BGL** | **KNN Jaccard** (`semantics_match`) | 4.0601 / 3.1934 | **0.0438** / **0.2367** | **0.034 ms** | **96,384.6** | 1,260.7 | ✅ Nhanh hơn **~93× train / ~13× infer** nhờ vector hóa ma trận thưa CSR |
| **BGL** | **DT / SLFN / KNN** (Drain) | `N/A` | 7.13–51.82 / 7.31–13.37 | 0.31–46.50 ms | 1,704.8–3,117.0 | 1,606.7–1,817.3 | Chậm hơn `semantics_match` do chiều đặc trưng Drain (`1,820` EventId) |

---

## 4. Phân tích nguyên nhân 4 điểm chênh lệch giữa luận văn và bài báo gốc

1. **Loại bỏ rò rỉ mức độ log `FATAL`/`INFO` trong header BGL (nguyên nhân chính cho ΔF1 = `-0.0137`):**
   - Trong `LightAD.pdf` (**Hình 3, trang 6**), tiền xử lý BGL giữ lại chuỗi header từ cột 8 (`RAS KERNEL INFO ...` / `RAS KERNEL FATAL ...`). Từ khóa `FATAL` có tương quan cực mạnh với nhãn bất thường của BGL, làm giảm độ khó của bài toán.
   - Luận văn bóc sạch header và chỉ dùng **thuần cột `Content`** (Quy ước `D4`). Dù mất tín hiệu `FATAL`, `semantics_match` vẫn đạt **`0.9665`** trên `test` (`0.9939` trên `val`), cung cấp bằng chứng chặt chẽ hơn bài báo gốc rằng so khớp từ vựng Jaccard thực sự nắm bắt tốt ngữ nghĩa lỗi trong nội dung log.
2. **Tách thời gian khó hơn (`70/15/15` thay vì `80/20`):**
   - Bài báo gốc chia `80/20` không có tập `val`, nên phần đầu của `test` nằm sát `train`.
   - Với `70/15/15`, tập `val` (`70%–85%`, liền kề `train`) đạt **Val F1 = `0.9939`** (cao hơn `0.9802`), còn tập `test` (`85%–100%`, xa `train` hơn với `83.5%` template chưa từng gặp) giảm nhẹ xuống **`0.9665`** — phản ánh trung thực hiện tượng *temporal concept drift*.
3. **Đơn vị cửa sổ đánh giá khác nhau:**
   - Bài báo gốc gom BGL theo cửa sổ cố định **10 dòng / bước 10** (§4.1, trang 5).
   - Luận văn chuẩn hóa thành cửa sổ trượt **20 giây / bước 10 giây** (`22,791` cửa sổ test) để so sánh đồng nhất trên cùng đơn vị giữa `LightAD`, `LogFormer`, `LogRAG` và `LogRAG-TG`.
4. **Sửa lỗi kỹ thuật trong mã nguồn gốc (`LightAD/`):**
   - Sửa lỗi đánh máy tie-break tại `LightAD/models/match.py:86` (`elif vote_normal > vote_normal:` luôn `False` → sửa thành `vote_normal > vote_abnormal` kèm tie-break Levenshtein).
   - Thay vòng lặp Python `eval()` chậm bằng nhân ma trận thưa CSR tương đương toán học (`L2` trong [`experiments/deviations_log.md`](./deviations_log.md)), đồng thời dùng **100% tập `train`** thay vì lấy mẫu ngẫu nhiên 10% (`main_super.py:29`) → loại bỏ hoàn toàn phương sai ngẫu nhiên (`std = 0.0000`).

---

## 5. Đối chiếu kết luận khoa học & đóng góp mở rộng của luận văn

### 5.1. Các phát hiện của `LightAD.pdf` được xác nhận hoàn toàn
- **RQ1 của LightAD (Simple ML vs DL):** Trên cùng benchmark thống nhất, học máy cổ điển (`LightAD DT = 0.9996` trên HDFS; `semantics_match = 0.9665` trên BGL) vẫn **vượt mô hình học sâu có giám sát** (`LogFormer scratch = 0.9033 / 0.8825`; `adapter = 0.8984 / 0.8270`) cả về F1 lẫn hiệu quả tính toán (CPU-only, `\$0`, nhanh hơn hàng chục đến hàng trăm lần).
- **RQ2 của LightAD (tác hại của tiền xử lý thừa/cứng nhắc):** Trong khi bài báo gốc để trống (`N/A`) cho `DT`/`SLFN` trên BGL, thực nghiệm luận văn đã **chứng minh định lượng trực tiếp** rằng áp dụng Drain parser lên tập dữ liệu có drift cao khiến `DT/SLFN/KNN` sụp từ `0.9665` xuống `0.4430–0.5075` (`Recall` rơi từ `0.9668` xuống `0.29–0.34`), xác nhận mạnh mẽ luận điểm *parsing-free* của Yu et al.

### 5.2. Điểm luận văn mở rộng vượt ra ngoài `LightAD.pdf`
- Ở **§4.4 Threats to Validity (trang 10)**, chính nhóm tác giả LightAD nêu hạn chế rằng nghiên cứu *chỉ xét mô hình có giám sát*, không khảo sát mô hình bán giám sát/không giám sát.
- Khi hệ thống thực tế **không có nhãn bất thường** để huấn luyện `LightAD`, cải tiến đề xuất **`LogRAG-TG (Mistral 4-bit)`** của luận văn đạt **`0.9205 ± 0.0000` F1 trên BGL với 0 nhãn bất thường và `\$0` chi phí API** — vượt cả `LogFormer scratch` có giám sát (`0.8825`, $p=0.0075, A_{12}=1.00$) và chỉ kém `LightAD semantics_match` có giám sát `0.0460` F1.

### 5.3. Phạm vi cố ý không tái lập từ `LightAD.pdf`
Luận văn không tái lập 2 thí nghiệm bổ trợ chỉ áp dụng riêng cho HDFS của bài báo gốc:
1. **Deduplicated HDFS** (`589` vector duy nhất, Table 7, trang 8).
2. **Bayesian Tuner tối ưu `ModelGain`** (Table 10, trang 10).

Lý do: Mục tiêu của luận văn là đối chuẩn công bằng giữa 3 họ mô hình (Classical ML — Deep Transfer Learning — LLM-RAG) trên cùng tập dữ liệu đầy đủ chuẩn hóa (`D1`, `D2`).

---

## 6. Kết luận

Bản tái lập `LightAD` trong luận văn **đạt độ tương thích rất cao với bài báo gốc** (`LightAD.pdf`):
- **HDFS:** Sai lệch tối đa `±0.0006` F1 trên cả 3 bộ phân loại (`DT`, `KNN`, `SLFN`), giữ đúng thứ tự `DT > KNN > SLFN`.
- **BGL:** `semantics_match` đạt `0.9665` trên `test` (`0.9939` trên `val`) dù áp dụng thiết lập khắt khe hơn bài báo gốc (bỏ cột mức độ `FATAL`/`INFO` và tách thời gian `70/15/15`), đồng thời chạy nhanh hơn ~93× train / ~13× infer nhờ vector hóa CSR.
- Đủ cơ sở khoa học chặt chẽ để sử dụng trực tiếp trong **Chương 4 (Kết quả thực nghiệm)** và **Chương 5 (Thảo luận & Threats to Validity)**.
