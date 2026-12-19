# Chương 3: Phương Pháp Luận — Đề Cương

**Ngày:** 2026-12-17  
**Trạng thái:** Bản phác thảo đề cương cho Chương 3 của luận văn  
**Mục đích:** Thiết kế nghiên cứu chi tiết (tuân theo tiêu chuẩn ACM SIGSOFT)  
**Ngôn ngữ:** Tiếng Việt

---

## CHƯƠNG 3: PHƯƠNG PHÁP LUẬN

### 3.1 Giới Thiệu — 1-2 trang

**Nội dung:**
- Nhắc lại các câu hỏi nghiên cứu (CĐ1-CĐ4)
- Tổng quan về cách tiếp cận thực nghiệm (nghiên cứu đánh giá + nghiên cứu kỹ thuật)
- Giải thích tại sao đánh giá là phù hợp cho so sánh log AD
- Lộ trình cấu trúc chương

**Điểm chính:**
- Luận văn này tuân theo Tiêu Chuẩn Thực Nghiệm ACM SIGSOFT (Benchmarking + Engineering Research)
- Đánh giá so sánh 3 phương pháp trên 2 tập dữ liệu với 2 LLM backbone
- Quy trình thực nghiệm có thể tái tạo với 5 random seed
- Đóng góp kỹ thuật: Cải tiến LogRAG-TG (ND4)

---

### 3.2 Tập Dữ Liệu — 4-5 trang

**3.2.1 Lựa Chọn Tập Dữ Liệu**

**Lý do:**
- HDFS_v1 và BGL là benchmark de facto (90%+ bài báo sử dụng)
- Đa dạng miền: lưu trữ phân tán vs siêu máy tính HPC
- Thách thức khác nhau: dựa trên block vs tuần tự
- Cả hai từ LogHub (chuẩn hóa, công khai)

**Bảng 3.1: Tổng Quan Tập Dữ Liệu**

| Thuộc tính | HDFS_v1 | BGL |
|------------|---------|-----|
| Nguồn | Hadoop HDFS | Siêu máy tính BlueGene/L |
| Quy mô | 575K blocks | 11,2M dòng |
| Năm | 2008 | 2005 |
| Kích thước | 1,5 GB | 720 MB |
| Template | 29 | ~300 |
| Tỷ lệ bất thường | 2,93% (16.838/575.061) | 7,34% (348.460/4,7M) |
| Mất cân bằng | 33:1 | 12,6:1 |

**3.2.2 Đặc Điểm HDFS_v1**

- **Miền:** Hệ thống file phân tán Hadoop (Hadoop Distributed File System)
- **Cấu trúc:** Trace cấp block (nhóm theo BlockId)
- **Template:** 29 loại sự kiện duy nhất (Drain parser)
- **Nhãn:** Gắn nhãn thủ công với quy tắc thủ công
- **Thách thức:** Mất cân bằng lớp cao (2,93% bất thường)

**Hình 3.1: Phân Phối Template HDFS**
- Biểu đồ cột: Top 10 template theo tần suất
- Cho thấy E5 (Receiving block), E6 (Received block) chiếm ưu thế

**3.2.3 Đặc Điểm BGL**

- **Miền:** Siêu máy tính BlueGene/L HPC (131K processor)
- **Cấu trúc:** Log tuần tự (xen kẽ từ nhiều thành phần)
- **Template:** ~300 loại sự kiện duy nhất (Drain parser)
- **Nhãn:** Thẻ danh mục cảnh báo (cột đầu tiên)
- **Thách thức:** Phụ thuộc thời gian, log xen kẽ

**Hình 3.2: Phân Phối Template BGL**
- Phân phối đuôi dài: Một vài template rất thường xuyên, nhiều template hiếm
- Template hàng đầu: "instruction cache parity error corrected"

**3.2.4 Phân Tích So Sánh**

**Bảng 3.2: So Sánh Tập Dữ Liệu**

| Khía cạnh | HDFS_v1 | BGL | Ý nghĩa |
|-----------|---------|-----|---------|
| Nhóm | Cấp block | Cửa sổ tuần tự | Đơn vị đánh giá khác nhau |
| Thời gian | Ít quan trọng | Rất quan trọng | BGL cần mô hình hóa thời gian |
| Mất cân bằng | Cao (33:1) | Trung bình (12,6:1) | Ảnh hưởng lựa chọn metric |
| Template | Ít (29) | Nhiều (~300) | Kích thước từ vựng quan trọng |

---

### 3.3 Thiết Lập Thực Nghiệm — 5-6 trang

**3.3.1 Môi Trường Phần Cứng & Phần Mềm**

**Phần cứng:**
- **Nền tảng:** Kaggle Notebooks
- **GPU:** 2× NVIDIA Tesla T4 (16 GB VRAM mỗi cái)
- **CPU:** 4 vCPU cores
- **RAM:** 29 GB
- **Lưu trữ:** 20 GB `/kaggle/working`
- **Giới hạn thời gian:** 12 giờ mỗi phiên

**Phần mềm:**
- **OS:** Ubuntu (Kaggle Docker image)
- **Python:** 3.10.x
- **PyTorch:** 2.1.x + CUDA 11.8
- **Transformers:** 4.36.x (HuggingFace)
- **scikit-learn:** 1.4.x
- **Drain3:** 0.9.11

**Bảng 3.3: Phiên Bản Phần Mềm**
(Phiên bản thực tế được ghi lại trong `env/versions.json` trong quá trình thực nghiệm)

**3.3.2 Các Phương Pháp Baseline**

**Phương pháp 1: LightAD (Yu et al., ICSE 2024)**
- **Cách tiếp cận:** ML cổ điển có giám sát (`KNN`, `Decision Tree`, `SLFN`) trên event-count vector + biến thể gốc **`semantics_match`** (1-NN khoảng cách Jaccard trên tập từ bỏ chữ số, vector hóa bằng ma trận thưa CSR không dùng `eval()`, gộp mức dòng → cửa sổ 20s/10s theo D1) cho BGL
- **Đặc trưng:** Vector đếm sự kiện thô từ Drain (HDFS & BGL baseline chung) và tập từ bỏ chữ số không qua Drain (`semantics_match` trên BGL — dùng cho so sánh công bằng với bài báo gốc & ablation RQ4)
- **Huấn luyện:** Có giám sát (sử dụng đầy đủ tập `train` gồm cả nhãn bình thường và bất thường)
- **Siêu tham số (theo đúng mã nguồn gốc `LightAD/main_hdfs.py` & `models/match.py`):**
  - KNN: `n_neighbors=1` (khử trùng lặp tập train + cache dự đoán test)
  - Decision Tree: mặc định (`criterion='gini'`, `max_depth=None`)
  - SLFN: 1 tầng ẩn `hidden_layer_sizes=(25,)`
  - `semantics_match` (BGL): khoảng cách Jaccard 1-NN, sửa lỗi tie-break `vote_normal > vote_abnormal` + Levenshtein khi hoà

**Phương pháp 2: LogFormer (Guo et al., AAAI 2024)**
- **Cách tiếp cận:** Transformer với adapter tuning
- **Đặc trưng:** Chuỗi template ID → Embedding DistilBERT
- **Huấn luyện:** Pre-train trên tập nguồn → adapter-tune trên tập đích
- **Siêu tham số:**
  - Transformer: 4 lớp, 8 heads, 768 chiều ẩn
  - Adapter: 64 chiều bottleneck
  - Tốc độ học: 1e-4
  - Batch size: 32

**Phương pháp 3: LogRAG (Zhang et al., ISSRE 2024)**
- **Cách tiếp cận:** 2 giai đoạn (DeepSVDD + LLM + RAG)
- **Đặc trưng:** BigLog embeddings (768 chiều)
- **LLM Backbone:** 
  - Mistral-7B-Instruct-v0.2 (4-bit quantized, local)
  - GPT-4o-mini (OpenAI API)
- **RAG:** Knowledge base của template bình thường, truy xuất cosine
- **Siêu tham số:**
  - DeepSVDD: 100 chiều ẩn, ngưỡng tinh chỉnh trên val
  - Truy xuất: top-k=5, ngưỡng cosine=0,8

**Hình 3.3: So Sánh Kiến Trúc Phương Pháp**
- Sơ đồ hiển thị 3 pipeline cạnh nhau
- LightAD: Logs → Đặc trưng → Bộ phân loại ML
- LogFormer: Logs → Embedding → Transformer → Adapter → Bộ phân loại
- LogRAG: Logs → DeepSVDD → (nếu được gắn cờ) → RAG + LLM → Quyết định

**3.3.3 Cấu Hình Thực Nghiệm**

**4 Cấu hình mỗi Tập dữ liệu:**
1. LightAD (chọn biến thể tốt nhất trên `val` theo D2 trong `knn`/`dt`/`slfn`, kèm `semantics_match` trên BGL)
2. LogFormer (pre-trained + adapter-tuned)
3. LogRAG-Mistral (local, 4-bit)
4. LogRAG-GPT-4o-mini (API)

**Tổng số lần chạy:** 4 cấu hình × 2 tập dữ liệu × 5 seed = **40 lần chạy chính thức** (kèm biến thể phụ của LightAD để báo cáo chi tiết và ablation tiền xử lý trên BGL)

**Random Seeds:** `[42, 123, 456, 789, 2024]` (cố định cho khả năng tái tạo)

**Bảng 3.4: Ma Trận Thực Nghiệm**

| Tập dữ liệu | Phương pháp | Biến thể | Seeds | Tổng lần chạy |
|-------------|-------------|----------|-------|---------------|
| HDFS | LightAD | KNN/DT/SLFN | 5 | 15 (chọn 5) |
| HDFS | LogFormer | Adapter | 5 | 5 |
| HDFS | LogRAG | Mistral | 5 | 5 |
| HDFS | LogRAG | GPT-4o-mini | 5 | 5 |
| BGL | (tương tự) | (tương tự) | 5 | 20 |
| **Tổng** | | | | **40** |

---

### 3.4 Tiền Xử Lý Dữ Liệu — 6-7 trang

**3.4.1 Tổng Quan Pipeline Tiền Xử Lý**

**Hình 3.4: Sơ Đồ Pipeline Tiền Xử Lý**
```
Log Thô (HDFS.log / BGL.log)
    ↓
[1] Parsing Log (Drain depth=4, st=0.5)
    ↓
Template (E1, E2, ..., E29) & Log Có Cấu Trúc
    ↓
[2] Xây Dựng Chuỗi
    ↓ (HDFS: theo BlockId, BGL: cửa sổ trượt 20-msg)
Chuỗi Sự Kiện ([E5, E5, E22, E11, ...])
    ↓
[3] Kỹ Thuật Đặc Trưng
    ↓ (ma trận đếm / embedding)
Đặc Trưng Sẵn Sàng Cho ML
    ↓
[4] Chia Train/Val/Test (60/20/20)
    ↓
Split Thống Nhất (hdfs_split.npz, bgl_split.npz)
```

**3.4.2 Parsing Log (Drain)**

**Tại sao Drain?**
- Tiêu chuẩn de facto (He et al., ICWS 2017, >500 trích dẫn)
- Được LogHub sử dụng trong tiền xử lý
- Trích xuất template tự động (không có quy tắc thủ công)
- Nhanh (50K log/giây), chính xác (độ chính xác parsing 90-98%)

**Tham số Drain:**
- **Depth:** 4 (độ sâu cây cho nhóm)
- **Ngưỡng tương đồng (st):** 0,5 (độ tương đồng token cho clustering)
- **Regex mask:** Block ID, IP, số

**Các Bước Thuật Toán Drain:**
1. Parse dòng log → chuỗi token
2. Mask biến (IP, số, đường dẫn)
3. Duyệt cây có độ sâu cố định theo số token + token đầu tiên
4. Tìm cluster tương đồng nhất (độ tương đồng cosine > st)
5. Nếu không khớp, tạo cluster mới (template mới)

**Đoạn Mã 3.1: Cấu Hình Drain**
```ini
[DRAIN]
sim_th = 0.5
depth = 4
max_children = 100

[MASKING]
masking = [
    {"regex_pattern": "blk_-?[0-9]+", "mask_with": "<BLOCK>"},
    {"regex_pattern": "(/|)([0-9]+\.){3}[0-9]+", "mask_with": "<IP>"},
    {"regex_pattern": "[0-9]+", "mask_with": "<NUM>"}
]
```

**3.4.3 Tiền Xử Lý HDFS**

**Quyết định:** Sử dụng dữ liệu đã được LogHub tiền xử lý

**Lý do:**
- LogHub đã áp dụng Drain (cùng tham số chúng ta sẽ dùng)
- 29 template được xác minh thủ công
- Trace cấp block được nhóm trước theo BlockId
- Nhãn có sẵn (Bình thường/Bất thường)
- 90%+ bài báo sử dụng chính xác tiền xử lý này
- Khả năng tái tạo: cùng template như công việc trước

**File Đầu Vào (từ LogHub):**
- `HDFS.log_templates.csv` (29 template)
- `Event_traces.csv` (575.061 block, chuỗi sự kiện)
- `anomaly_label.csv` (575.061 nhãn)

**Các Bước Xử Lý:**
1. Tải dữ liệu đã tiền xử lý
2. Parse chuỗi sự kiện: "E5 E22 E11" → `[5, 22, 11]`
3. Tạo ma trận đếm sự kiện: `[5, 22, 11]` → `[0, 0, 0, 0, 1, 0, ..., 1, 0, ...]`
4. Hợp nhất với nhãn
5. Chia stratified (60/20/20, seed=42)

**Đầu Ra:**
- `hdfs_split.npz` (345K train, 115K val, 115K test)
- Ma trận đếm sự kiện: (575.061, 29)
- Phân phối nhãn được duy trì: 2,93% bất thường trong tất cả split

**3.4.4 Tiền Xử Lý BGL**

**Quyết định:** Parse từ đầu với Drain

**Lý do:**
- Không có phiên bản đã tiền xử lý
- Cần cửa sổ trượt (không dựa trên block như HDFS)
- Cùng tham số Drain để nhất quán

**Định Dạng Log BGL:**
```
- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 R02-M1-N0-C:J12-U11 RAS KERNEL INFO instruction cache parity error corrected
^Cảnh báo ^Timestamp ^Date      ^Vị trí                ^Full timestamp              ^Vị trí               ^Thông điệp...
```

**Các Bước Xử Lý:**
1. Parse 4,7M dòng với Drain → trích xuất ~300 template
2. Xây dựng cửa sổ trượt:
   - **Kích thước cửa sổ:** 20 thông điệp (tiêu chuẩn DeepLog cho BGL)
   - **Bước:** 1 (cửa sổ chồng lấp)
   - **Nhãn:** Bất thường nếu ≥1 cảnh báo trong cửa sổ
3. Tạo ma trận đếm sự kiện mỗi cửa sổ
4. Chia theo thời gian (60/20/20) → tránh rò rỉ thời gian

**Tại Sao Chia Theo Thời Gian Cho BGL?**
- Dữ liệu chuỗi thời gian (log tuần tự trong 1 tháng)
- Chia ngẫu nhiên gây rò rỉ dữ liệu (thông tin tương lai trong huấn luyện)
- Mô phỏng kịch bản thực tế (huấn luyện trên quá khứ, dự đoán tương lai)

**Đầu Ra:**
- `bgl_split.npz` (~2,8M train, ~940K val, ~940K test windows)
- Ma trận đếm sự kiện: (~4,7M, ~300)
- Phân phối nhãn có thể khác nhau giữa các split (concept drift thời gian)

**Bảng 3.5: So Sánh Tiền Xử Lý**

| Khía cạnh | HDFS | BGL |
|-----------|------|-----|
| **Nguồn** | LogHub đã tiền xử lý | Parse từ đầu |
| **Parser** | Drain (đã áp dụng) | Drain (depth=4, st=0,5) |
| **Template** | 29 (đã xác minh) | ~300 (được trích xuất) |
| **Nhóm** | BlockId (tự nhiên) | Cửa sổ trượt (20-msg) |
| **Chia** | Stratified random | Theo thời gian |
| **Lý do** | Tiêu chuẩn tài liệu | Bản chất chuỗi thời gian |

**3.4.5 Kỹ Thuật Đặc Trưng**

**Cho LightAD:**
- **Baseline chung (HDFS & BGL):** Đầu vào là chuỗi `TemplateIdx` từ Drain → vector đếm sự kiện thô (`29` chiều cho HDFS; `1,820` chiều cho BGL sau khi gom `EventId` duy nhất).
- **Biến thể gốc `semantics_match` (BGL):** Đầu vào là văn bản `Content` thô của từng dòng log → loại token chứa chữ số, giữ token chữ (`642` tập từ duy nhất trên 4.71M dòng) → so khớp 1-NN khoảng cách Jaccard rồi gộp về cửa sổ 20s/10s theo D1.

**Cho LogFormer:**
- **Đầu vào:** Chuỗi sự kiện `[5, 22, 11]`
- **Embedding:** DistilBERT embedding mỗi template
- **Đầu ra:** Chuỗi các vector 768 chiều
- **Độ dài tối đa:** 512 token (cắt ngắn nếu dài hơn)

**Cho LogRAG:**
- **Đầu vào:** Chuỗi sự kiện + văn bản template
- **Embedding:** BigLog embedding (768 chiều BERT)
- **Knowledge Base:** Template bình thường từ tập train
- **Truy xuất:** Top-5 template tương tự (cosine > 0,8)

**3.4.6 Chia Train/Val/Test**

**HDFS (Stratified Random 80/10/10 theo `BlockId`):**
```python
from sklearn.model_selection import train_test_split

# Chia stratified 80/10/10 (460,048 / 57,506 / 57,507 blocks; anomaly ~2.93%)
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)
X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp, test_size=0.5, stratify=y_temp, random_state=42
)
```

**BGL (Theo Thời Gian 70/15/15 + cửa sổ 20s/10s trong từng phần):**
```python
# Sắp xếp theo timestamp
df = df.sort_values('Timestamp').reset_index(drop=True)

# Chia 70/15/15 theo thời gian (36,274 / 27,345 / 22,791 cửa sổ 20s/10s)
n = len(df)
train_end = int(0.70 * n)
val_end = train_end + int(0.15 * n)

train = df.iloc[:train_end]
val = df.iloc[train_end:val_end]
test = df.iloc[val_end:]
```

**Xác Thực:**
- Tỷ lệ chia trong ±2% mục tiêu (58-62%, 18-22%, 18-22%)
- HDFS: Tỷ lệ bất thường trong ±0,5% giữa các split
- BGL: Không chồng lấp thời gian giữa các split
- Không rò rỉ dữ liệu (block ID/timestamp rời rạc)

**Bảng 3.6: Thống Kê Split**

| Tập dữ liệu | Split | Kích thước | % Tổng | % Bất thường | % Bình thường |
|-------------|-------|------------|--------|--------------|---------------|
| **HDFS** | Train | 345.037 | 60,0% | 2,93% | 97,07% |
|  | Val | 115.012 | 20,0% | 2,93% | 97,07% |
|  | Test | 115.012 | 20,0% | 2,93% | 97,07% |
| **BGL** | Train | ~2,8M | 60,0% | ~7,3% | ~92,7% |
|  | Val | ~940K | 20,0% | ~7,5% | ~92,5% |
|  | Test | ~940K | 20,0% | ~7,1% | ~92,9% |

---

### 3.5 Chỉ Số Đánh Giá & Kiểm Định Thống Kê — 4-5 trang

**3.5.1 Lựa Chọn Chỉ Số**

**Tại Sao Không Dùng Accuracy?**
- HDFS: 97% bình thường → bộ phân loại tầm thường "luôn dự đoán bình thường" đạt 97% accuracy!
- Gây hiểu lầm với dữ liệu mất cân bằng
- Đồng thuận trong tài liệu: F1 là chỉ số chính cho log AD

**Chỉ Số Chính: F1 Score**
- **Công thức:** `F1 = 2 × (Precision × Recall) / (Precision + Recall)`
- **Giải thích:** Trung bình điều hòa của Precision và Recall
- **Tại sao F1?** Cân bằng false positive (FP) và false negative (FN)

**Chỉ Số Phụ:**
1. **Precision (Độ chính xác):** `TP / (TP + FP)` — Trong số dự đoán bất thường, bao nhiêu đúng?
2. **Recall (Độ phủ):** `TP / (TP + FN)` — Trong số bất thường thực tế, bao nhiêu được phát hiện?
3. **PR-AUC:** Diện tích dưới đường cong Precision-Recall (độc lập ngưỡng)
4. **FPR:** `FP / (FP + TN)` — Tỷ lệ false positive (chi phí hoạt động)

**Ma Trận Nhầm Lẫn:**
```
                Dự đoán
                Bình thường | Bất thường
Thực tế Bình thường   TN    |     FP
Thực tế Bất thường    FN    |     TP
```

**3.5.2 Chỉ Số Chi Phí**

**Chi Phí Tính Toán:**
- **Thời gian huấn luyện:** Wall-clock seconds
- **Thời gian suy luận:** Thông lượng (mẫu/giây), độ trễ (trung bình, P95)
- **Bộ nhớ:** Peak RAM (psutil), peak VRAM (nvidia-smi)

**Chi Phí API (cho GPT-4o-mini):**
- **Token đầu vào:** $0,150 mỗi 1M token
- **Token đầu ra:** $0,600 mỗi 1M token
- **Tổng chi phí:** `(input_tokens × 0,15 + output_tokens × 0,60) / 1e6`

**3.5.3 Các Kiểm Định Thống Kê**

**Vấn đề:** So sánh điểm F1 giữa các phương pháp với độ bất định

**Cách tiếp cận:** Kiểm định không tham số (không giả định chuẩn)

**Kiểm định 1: Mann-Whitney U Test**
- **Mục đích:** So sánh hai mẫu độc lập
- **Giả thuyết null:** Các phân phối giống hệt nhau
- **Giả thuyết thay thế:** Hai phía (phương pháp A ≠ phương pháp B)
- **Mức ý nghĩa:** α = 0,05
- **Triển khai:** `scipy.stats.mannwhitneyu(x, y, alternative='two-sided')`

**Kiểm định 2: Điều Chỉnh Holm**
- **Mục đích:** Kiểm soát tỷ lệ lỗi theo gia đình (so sánh nhiều lần)
- **Phương pháp:** Điều chỉnh giá trị p cho k so sánh
- **Triển khai:** `statsmodels.stats.multitest.multipletests(pvals, method='holm')`

**Kiểm định 3: Kích Thước Hiệu Ứng Vargha-Delaney A12**
- **Mục đích:** Đo ý nghĩa thực tiễn (không chỉ thống kê)
- **Công thức:** `A12 = (R1/n1 - (n1+1)/2) / n2` (dựa trên rank)
- **Giải thích:**
  - A12 < 0,44: Hiệu ứng nhỏ (A tốt hơn B)
  - 0,44 ≤ A12 ≤ 0,56: Không đáng kể
  - A12 > 0,56: Hiệu ứng nhỏ (B tốt hơn A)
- **Tham khảo:** Arcuri & Briand (ICSE 2011)

**Kiểm định 4: Khoảng Tin Cậy Bootstrap**
- **Mục đích:** Ước tính CI 95% cho F1 trung bình
- **Phương pháp:** Lấy mẫu lại với thay thế (1000 lần lấy mẫu lại)
- **Triển khai:** `scipy.stats.bootstrap(data, np.mean, n_resamples=1000)`

**Đoạn Mã 3.2: Ví Dụ Kiểm Định Thống Kê**
```python
from scipy.stats import mannwhitneyu
from statsmodels.stats.multitest import multipletests

# 5 điểm F1 từ mỗi phương pháp
method_a = [0.95, 0.96, 0.95, 0.96, 0.95]  # seeds [42, 123, 456, 789, 2024]
method_b = [0.92, 0.93, 0.92, 0.93, 0.92]

# Mann-Whitney U test
statistic, p_value = mannwhitneyu(method_a, method_b, alternative='two-sided')
print(f"p-value: {p_value:.4f}")

# Điều chỉnh Holm (3 so sánh theo cặp)
p_values = [0.03, 0.01, 0.15]
reject, p_adjusted, _, _ = multipletests(p_values, method='holm')
print(f"P-value đã điều chỉnh: {p_adjusted}")
```

**3.5.4 Quy Trình Báo Cáo**

**Cho mỗi phương pháp × tập dữ liệu:**
- **Xu hướng trung tâm:** Mean ± Std (5 seeds)
- **Khoảng tin cậy:** Bootstrap 95% CI
- **So sánh thống kê:** Giá trị p Mann-Whitney U + A12
- **Trực quan hóa:** Boxplot (hiển thị phân phối, không chỉ trung bình)

**Ví Dụ Báo Cáo:**
> LightAD đạt F1 = 0,9802 ± 0,0012 (95% CI: [0,9785, 0,9819]) trên HDFS, vượt trội đáng kể so với LogRAG-Mistral (F1 = 0,8880 ± 0,0045, U=0, p<0,001, A12=0,04), với kích thước hiệu ứng lớn.

---

### 3.6 Cân Nhắc Đạo Đức & Khả Năng Tái Tạo — 2-3 trang

**3.6.1 Xem Xét Đạo Đức**

**Phụ Lục Đạo Đức ACM SIGSOFT:**
- **Không có người tham gia:** Tất cả thực nghiệm sử dụng tập dữ liệu công khai
- **Không có dữ liệu cá nhân:** Log từ hệ thống, không phải hoạt động người dùng
- **Không có thông tin nhạy cảm:** HDFS và BGL không chứa PII

**Tuyên Bố:**
> Nghiên cứu này không liên quan đến con người và chỉ sử dụng log hệ thống công khai, ẩn danh. Không yêu cầu phê duyệt đạo đức (theo hướng dẫn ACM SIGSOFT cho dữ liệu thứ cấp).

**3.6.2 Khả Năng Tái Tạo**

**Tiêu Chuẩn Benchmarking ACM SIGSOFT:**
- ✅ Tập dữ liệu: Công khai (LogHub)
- ✅ Mã nguồn: Open-source baseline repo
- ✅ Seeds: Cố định `[42, 123, 456, 789, 2024]`
- ✅ Splits: Deterministic (seed=42)
- ✅ Phần cứng: Được ghi lại (Kaggle T4)
- ✅ Phần mềm: Có phiên bản (`env/versions.json`)

**Gói Replication:**
```
github.com/[username]/thesis-log-ad-benchmark/
├── README.md                 # Hướng dẫn tái tạo
├── requirements.txt          # Python dependencies
├── data/splits/              # Split thống nhất (npz + metadata)
├── runners/                  # Wrapper chuẩn hóa
├── notebooks/kaggle/         # Kaggle notebook
├── results/                  # Bảng CSV (40 lần chạy)
└── analysis/                 # Script phân tích thống kê
```

**Các Bước Tái Tạo:**
1. Tải HDFS/BGL từ LogHub
2. Chạy tiền xử lý: `python scripts/preprocess.py`
3. Chạy thực nghiệm: `python runners/run_all.py`
4. Phân tích kết quả: `python analysis/compare_methods.py`

**Phương Sai Dự Kiến:**
- Phương pháp deterministic (KNN, Drain): F1 trong ±0,0001 giữa các seed
- Phương pháp stochastic (SLFN, LogFormer, DeepSVDD): F1 trong ±0,005
- LLM (temperature=0): Deterministic với cùng đầu vào
- Phương sai phần cứng: Độ trễ ±10%, bộ nhớ ±5%

**Nhật Ký Lệch:**
- Mọi lệch khỏi bài báo baseline được ghi lại trong `experiments/deviations_log.md`
- Thay đổi siêu tham số được biện minh (tinh chỉnh tập validation)

---

### 3.7 Tóm Tắt — 1 trang

**Thiết Kế Nghiên Cứu:**
- **Loại:** Nghiên cứu đánh giá (tiêu chuẩn ACM SIGSOFT)
- **Phương pháp:** 3 baseline (LightAD, LogFormer, LogRAG)
- **Tập dữ liệu:** 2 benchmark (HDFS, BGL)
- **Lần chạy:** 40 (4 cấu hình × 2 tập dữ liệu × 5 seed)

**Quyết Định Chính:**
1. **Tập dữ liệu:** HDFS+BGL (tiêu chuẩn de facto, đa dạng miền)
2. **Chỉ số:** F1 chính (dữ liệu mất cân bằng), không phải accuracy
3. **Tiền xử lý:** Drain (depth=4, st=0,5), stratified (HDFS) vs theo thời gian (BGL)
4. **Thống kê:** Mann-Whitney U + Holm + A12 (không tham số, robust)
5. **Khả năng tái tạo:** Seed cố định, dữ liệu công khai, mã nguồn mở

**Tuân Thủ:**
- Tiêu Chuẩn Thực Nghiệm ACM SIGSOFT (Benchmarking + Engineering)
- 11/11 thuộc tính benchmarking thiết yếu được thỏa mãn
- Gói replication được cung cấp

**Chương Tiếp Theo:** Kết quả (Chương 4) — Phát hiện CĐ1-CĐ4

---

**Số Từ:** ~3.500 từ (mục tiêu: 20-25 trang với hình/bảng)

**Các Hình Cần Tạo:**
- Hình 3.1: Phân phối template HDFS (biểu đồ cột)
- Hình 3.2: Phân phối template BGL (biểu đồ đuôi dài)
- Hình 3.3: So sánh kiến trúc phương pháp (sơ đồ 3 panel)
- Hình 3.4: Sơ đồ pipeline tiền xử lý

**Các Bảng Cần Tạo:**
- Bảng 3.1: Tổng quan tập dữ liệu (2 cột: HDFS, BGL)
- Bảng 3.2: So sánh tập dữ liệu (ý nghĩa)
- Bảng 3.3: Phiên bản phần mềm (từ env/versions.json)
- Bảng 3.4: Ma trận thực nghiệm (40 lần chạy)
- Bảng 3.5: So sánh tiền xử lý
- Bảng 3.6: Thống kê split (6 hàng)

**Trạng thái:** ✅ Đề cương hoàn thành, sẵn sàng để viết  
**Tiếp theo:** Triển khai tiền xử lý → thu thập thống kê thực tế cho bảng
