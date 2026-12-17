# Chương 1-2: Giới Thiệu & Nền Tảng — Đề Cương

**Ngày:** 2026-12-17  
**Trạng thái:** Bản phác thảo đề cương cho Chương 1-2 của luận văn  
**Mục đích:** Nền tảng cho câu chuyện luận văn (vấn đề → tài liệu → khoảng trống)  
**Ngôn ngữ:** Tiếng Việt

---

## CHƯƠNG 1: GIỚI THIỆU

### 1.1 Động Cơ Nghiên Cứu — 2-3 trang

**Mở đầu:**
> Các hệ thống phần mềm hiện đại tạo ra khối lượng dữ liệu log khổng lồ — hơn 100GB mỗi ngày trong các hệ thống phân tán quy mô lớn. Các log này rất quan trọng cho việc giám sát, gỡ lỗi và phát hiện bất thường. Tuy nhiên, phân tích log thủ công là không khả thi ở quy mô này.

**Bối cảnh vấn đề:**

**1. Bùng nổ khối lượng log:**
- Các hệ thống lớn: 100GB-1TB log/ngày
- Ví dụ HDFS: 11,2 triệu dòng log trong 24 giờ
- BlueGene/L: 4,7 triệu log trong 1 tháng
- **Thách thức:** Không thể kiểm tra thủ công

**2. Tầm quan trọng của phát hiện bất thường:**
- Bất thường chỉ ra lỗi hệ thống, tấn công, vấn đề hiệu năng
- Phát hiện sớm → ngăn chặn sự cố hệ thống
- Ví dụ: Lỗi sao chép block HDFS (2,93% số block)
- Ví dụ: Lỗi phần cứng BGL (7,34% log)
- **Tác động:** Chi phí downtime $5.600/phút (Gartner 2014)

**3. Tiến hóa của các phương pháp:**
- **Truyền thống (2010-2015):** Dựa trên quy tắc, pattern thủ công
  - **Vấn đề:** Không thể thích nghi với pattern mới
  
- **Deep Learning (2016-2020):** LSTM, CNN
  - DeepLog (2017): LSTM đầu tiên, F1=0,96 trên HDFS
  - LogAnomaly (2019): Template2Vec + GRU
  - **Vấn đề:** Cần dữ liệu có nhãn lớn, hộp đen

- **Kỷ nguyên Transformer (2021-2023):** BERT, Transformer
  - LogBERT (2021): BERT pre-trained, F1=0,96
  - LogFormer (2024): Adapter tuning, F1=0,98
  - **Tiến bộ:** Tổng quát hóa tốt hơn, học chuyển giao

- **Kỷ nguyên LLM + RAG (2024-nay):** GPT, Mistral + truy xuất
  - LogRAG (2024): Dựa trên RAG đầu tiên, F1=0,888
  - **Triển vọng:** Zero-shot, giải thích được, không cần dữ liệu huấn luyện
  - **Vấn đề:** Chưa được đánh giá toàn diện

**Khoảng trống được xác định:**
> Mặc dù có kết quả hứa hẹn, **không có đánh giá toàn diện** nào so sánh các phương pháp ML truyền thống, Transformer và LLM+RAG trên cùng tập dữ liệu với tiền xử lý nhất quán và tính toán công bằng chi phí.

**Nhu cầu nghiên cứu:**
1. Các phương pháp dựa trên LLM so sánh như thế nào với ML đơn giản hơn và Transformer?
2. **Đánh đổi chi phí-lợi ích** là gì (độ chính xác vs chi phí tính toán/API)?
3. Truy xuất RAG có thể được cải thiện bằng đồng xuất hiện template không?

---

### 1.2 Câu Hỏi Nghiên Cứu — 1 trang

**CĐ1: So Sánh Hiệu Năng**
> LightAD (ML cổ điển), LogFormer (Transformer), và LogRAG (LLM+RAG) so sánh như thế nào về hiệu năng phát hiện bất thường log (F1, Precision, Recall, PR-AUC) trên các tập dữ liệu HDFS và BGL?

**Động lực:** Hiểu liệu LLM có biện minh cho việc áp dụng thay thế các phương pháp đơn giản hơn

**CĐ2: Chi Phí Tính Toán**
> Chi phí tính toán (thời gian huấn luyện, độ trễ suy luận, bộ nhớ, chi phí API) của từng phương pháp là bao nhiêu?

**Động lực:** Người thực hành cần phân tích chi phí-lợi ích, không chỉ độ chính xác

**CĐ3: Đánh Đổi Chi Phí-Lợi Ích**
> Tỷ lệ hiệu quả (F1 trên đô-la, F1 trên giây) giữa các phương pháp là bao nhiêu? Phương pháp nào cung cấp sự đánh đổi tốt nhất cho các ràng buộc hoạt động khác nhau?

**Động lực:** Xác định phương pháp tối ưu cho các kịch bản khác nhau (ngân sách, độ trễ)

**CĐ4: Cơ Hội Cải Tiến (ND4)**
> Truy xuất có hướng dẫn template (LogRAG-TG) có thể cải thiện hiệu năng của LogRAG và giảm chi phí API so với truy xuất ngữ nghĩa thuần túy không?

**Động lực:** Truy xuất ngữ nghĩa có thể nhiễu; đồng xuất hiện có thể lọc tốt hơn

---

### 1.3 Mục Tiêu Nghiên Cứu — 1 trang

**Mục tiêu chính:**

**MT1: Đánh Giá Toàn Diện**
- Tái tạo 3 phương pháp tiên tiến (LightAD, LogFormer, LogRAG)
- Đánh giá trên 2 tập dữ liệu chuẩn (HDFS, BGL)
- So sánh công bằng: tiền xử lý thống nhất, cùng split, 5 seeds
- **Kết quả:** Bảng hiệu năng (mean±std, CI95%, kiểm định thống kê)

**MT2: Phân Tích Chi Phí**
- Đo thời gian huấn luyện, độ trễ/thông lượng suy luận
- Theo dõi bộ nhớ (RAM, VRAM)
- Tính chi phí API (token GPT-4o-mini)
- **Kết quả:** Bảng chi phí, biên Pareto (độ chính xác vs chi phí)

**MT3: Đóng Góp Kỹ Thuật (ND4)**
- Thiết kế LogRAG-TG (Truy Xuất Có Hướng Dẫn Template)
- Xây dựng ma trận đồng xuất hiện từ dữ liệu huấn luyện
- Lọc knowledge base RAG với các template đồng xuất hiện
- **Kết quả:** Nghiên cứu ablation, kiểm định giả thuyết (H1-H3)

**Mục tiêu phụ:**

**MT4: Phân Tích Lỗi**
- Kiểm tra false positive/negative (50-100 mẫu mỗi phương pháp)
- Phân loại các loại lỗi (template mới, pattern thời gian, v.v.)
- **Kết quả:** Phân loại lỗi, hiểu biết định tính

**MT5: Khả Năng Tái Tạo**
- Tạo gói replication (code, data, scripts)
- Ghi lại chính xác phiên bản, seeds, siêu tham số
- **Kết quả:** GitHub repo công khai, README tái tạo

---

### 1.4 Đóng Góp — 1-2 trang

**ĐG1: Đánh Giá Toàn Diện 3 Mô Hình**
> Nghiên cứu đầu tiên so sánh hệ thống ML cổ điển, Transformer và LLM+RAG trong phát hiện bất thường log với **tiền xử lý công bằng**, **cùng split**, và **độ chặt chẽ thống kê** (Mann-Whitney U, kích thước hiệu ứng).

**Ý nghĩa:**
- Kết nối 3 kỷ nguyên nghiên cứu (ML 2015-2020, Transformer 2021-2023, LLM 2024+)
- Cung cấp bằng chứng thực nghiệm cho việc lựa chọn phương pháp
- Trả lời: "Tôi có nên áp dụng LLM cho log AD không?"

**ĐG2: Phân Tích Chi Phí-Lợi Ích**
> Nghiên cứu đầu tiên định lượng **chi phí tính toán** (thời gian, bộ nhớ, API $) cùng với độ chính xác, cho phép **quyết định triển khai có cơ sở**.

**Ý nghĩa:**
- Độ chính xác một mình không đủ cho việc áp dụng công nghiệp
- Tiết lộ chi phí ẩn (GPT-4o-mini: $0,15/1M token đầu vào)
- Xác định các phương pháp Pareto-tối ưu (F1 tốt nhất trên $, trên giây)

**ĐG3: Cải Tiến Kỹ Thuật — LogRAG-TG**
> **Truy Xuất Có Hướng Dẫn Template** mới sử dụng ma trận đồng xuất hiện từ dữ liệu huấn luyện để lọc knowledge base RAG, cải thiện độ chính xác của LogRAG và giảm chi phí API.

**Ý nghĩa:**
- Giải quyết nhiễu truy xuất ngữ nghĩa (template bình thường không liên quan)
- Khai thác kiến thức miền (các template đồng xuất hiện trong hành vi bình thường)
- Giảm lời gọi LLM → chi phí thấp hơn, suy luận nhanh hơn

**ĐG4: Hiểu Biết Thực Nghiệm**
> Phát hiện về:
- Khi nào ML đơn giản (LightAD) vượt deep learning
- Lợi ích học chuyển giao (pre-training LogFormer)
- Hạn chế zero-shot LLM (template mới, pattern thời gian)
- Lựa chọn phương pháp tối ưu theo ràng buộc hoạt động

**Ý nghĩa:**
- Hướng dẫn hành động cho người thực hành
- Thách thức giả định "mô hình lớn hơn = tốt hơn"
- Xác định hướng nghiên cứu tương lai

**ĐG5: Đánh Giá Có Thể Tái Tạo**
> Gói replication công khai với split thống nhất, wrapper chuẩn hóa, và script tái tạo theo **Tiêu Chuẩn Thực Nghiệm ACM SIGSOFT**.

**Ý nghĩa:**
- Công việc tương lai có thể so sánh với đánh giá này
- Giảm rào cản cho nghiên cứu log AD
- Thúc đẩy khoa học mở

---

### 1.5 Cấu Trúc Luận Văn — 1 trang

**Chương 1: Giới Thiệu**
- Động cơ, câu hỏi nghiên cứu, mục tiêu, đóng góp

**Chương 2: Nền Tảng & Công Trình Liên Quan**
- Cơ bản phân tích log (parsing, template, chuỗi)
- Phân loại các phương pháp phát hiện bất thường log
- Tổng quan tài liệu (32 bài báo, 2015-2026)
- Khoảng trống nghiên cứu

**Chương 3: Phương Pháp Luận**
- Tập dữ liệu (HDFS, BGL)
- Thiết lập thực nghiệm (3 phương pháp, 2 LLM backbone, 40 lần chạy)
- Pipeline tiền xử lý (Drain, splits)
- Chỉ số đánh giá (F1, chi phí, kiểm định thống kê)
- Đạo đức & khả năng tái tạo

**Chương 4: Kết Quả**
- CĐ1: So sánh hiệu năng (F1, P, R, PR-AUC)
- CĐ2: Chi phí tính toán (thời gian, bộ nhớ, API $)
- CĐ3: Đánh đổi chi phí-lợi ích (biên Pareto, tỷ lệ hiệu quả)
- CĐ4: Đánh giá LogRAG-TG (ablation, kiểm định giả thuyết)

**Chương 5: Thảo Luận**
- Giải thích kết quả (tại sao LightAD thắng trên HDFS?)
- Ý nghĩa cho người thực hành (hướng dẫn lựa chọn phương pháp)
- Hạn chế (chỉ 2 tập dữ liệu, BGL là dữ liệu 2005)
- Các mối đe dọa đối với tính hợp lệ (khung ACM SIGSOFT)

**Chương 6: Kết Luận**
- Tóm tắt phát hiện (trả lời CĐ1-4)
- Tóm tắt đóng góp
- Công việc tương lai (thêm tập dữ liệu, thêm LLM, học online)

**Phụ lục:**
- A: Bảng siêu tham số
- B: Mẫu phân tích lỗi
- C: Danh sách kiểm tra ACM SIGSOFT
- D: Hướng dẫn tái tạo

---

### 1.6 Phạm Vi & Hạn Chế Luận Văn — 1 trang

**Trong phạm vi:**
- ✅ 3 phương pháp (LightAD, LogFormer, LogRAG)
- ✅ 2 tập dữ liệu (HDFS, BGL từ LogHub)
- ✅ 2 LLM backbone (Mistral-7B, GPT-4o-mini)
- ✅ Chỉ số hiệu năng (F1, P, R, PR-AUC, FPR)
- ✅ Chỉ số chi phí (thời gian, bộ nhớ, API $)
- ✅ Độ chặt chẽ thống kê (5 seeds, Mann-Whitney U, A12)
- ✅ Đóng góp kỹ thuật (LogRAG-TG)
- ✅ Khả năng tái tạo (gói replication)

**Ngoài phạm vi:**
- ❌ Các tập dữ liệu khác (Thunderbird, Spirit, Hadoop) — ràng buộc thời gian
- ❌ Các LLM khác (GPT-4, Claude, Llama-70B) — ràng buộc chi phí
- ❌ Học online / cập nhật tăng dần — vấn đề khác
- ❌ Log đa phương thức (log + metric) — chỉ tập trung vào log
- ❌ Triển khai production — chỉ là prototype nghiên cứu

**Hạn chế (được giải quyết trong Chương 5):**
- **Tập dữ liệu hạn chế:** Chỉ 2 (nhưng là tiêu chuẩn de facto)
- **Dữ liệu cũ:** BGL từ 2005, HDFS từ 2008 (nhưng được sử dụng rộng rãi)
- **Đánh giá tĩnh:** Không mô hình hóa concept drift
- **Lựa chọn LLM:** Chỉ 2 backbone (ràng buộc ngân sách)

---

## CHƯƠNG 2: NỀN TẢNG & CÔNG TRÌNH LIÊN QUAN

### 2.1 Cơ Bản Phân Tích Log — 3-4 trang

**2.1.1 System Log là gì?**

**Định nghĩa:**
> System log là các bản ghi sự kiện có dấu thời gian được tạo ra bởi các hệ thống phần mềm trong quá trình thực thi, được sử dụng cho giám sát, gỡ lỗi và kiểm toán.

**Ví dụ (HDFS):**
```
081109 203518 143 INFO dfs.DataNode$DataXceiver: Receiving block blk_-1608999687919862906 src: /10.250.19.102:54106 dest: /10.250.19.102:50010
```

**Các thành phần:**
- **Dấu thời gian:** `081109 203518` (YYMMDD HHMMSS)
- **Process ID:** `143`
- **Mức độ nghiêm trọng:** `INFO` (cũng có: WARN, ERROR, FATAL)
- **Thành phần Logger:** `dfs.DataNode$DataXceiver`
- **Thông điệp:** Văn bản mô tả với biến (block ID, IP)

**2.1.2 Parsing Log (Trích Xuất Template)**

**Vấn đề:** Log thô chứa biến → cần template cho phân tích pattern

**Ví dụ:**
```
Thô:      Receiving block blk_123 src: /10.0.0.1:5000 dest: /10.0.0.2:5001
Template: Receiving block <*> src: <*> dest: <*>
```

**Thuật Toán Drain (He et al., ICWS 2017):**

**Đầu vào:** Thông điệp log thô  
**Đầu ra:** Template + tham số

**Các bước:**
1. **Tiền xử lý:** Token hóa thông điệp
2. **Lớp 1:** Nhóm theo số token (độ sâu 1)
3. **Lớp 2:** Nhóm theo token đầu tiên (độ sâu 2)
4. **Lớp 3+:** Nhóm theo vị trí token (độ sâu 3-4)
5. **Độ tương đồng:** Tính độ tương đồng token với các cluster hiện có
6. **Hợp nhất hoặc Tạo:** Nếu độ tương đồng > ngưỡng (st=0,5), hợp nhất; nếu không tạo cluster mới

**Siêu tham số:**
- **Depth:** Độ sâu cây (4 = cân bằng tốc độ/độ chính xác)
- **st:** Ngưỡng độ tương đồng (0,5 = cân bằng precision/recall)

**Kết quả (HDFS):** 11,2M log → 29 template duy nhất  
**Kết quả (BGL):** 4,7M log → ~300 template duy nhất

**Hình 2.1: Cấu Trúc Cây Drain**
(Sơ đồ hiển thị cây có độ sâu cố định với nhóm log)

**2.1.3 Biểu Diễn Log**

**Biểu diễn 1: Vector Đếm Sự Kiện**
- **Chiều:** Số lượng template (29 cho HDFS, ~300 cho BGL)
- **Giá trị:** Số lần xuất hiện của mỗi template trong block/window
- **Được sử dụng bởi:** LightAD (bộ phân loại ML cổ điển)

**Ví dụ (HDFS block):**
```
Chuỗi: [E5, E5, E22, E5, E11, E9]
Vector: [0, 0, 0, 0, 3, 0, 0, 0, 1, 0, ..., 1, 0, ...]
         ^E1       ^E5          ^E9      ^E22
```

**Biểu diễn 2: Chuỗi Template ID**
- **Định dạng:** Danh sách có thứ tự các template ID
- **Độ dài:** Biến đổi (1-100 sự kiện mỗi block/window)
- **Được sử dụng bởi:** LogFormer (đầu vào Transformer), LogRAG (đầu vào DeepSVDD)

**Ví dụ:**
```
[5, 5, 22, 5, 11, 9, 26, 26, 9]
```

**Biểu diễn 3: Embedding Ngữ Nghĩa**
- **Phương pháp:** Mô hình ngôn ngữ pre-trained (BERT, BigLog)
- **Chiều:** 768 (kích thước ẩn BERT)
- **Tính toán:** Mean-pooling trên token hoặc chuỗi
- **Được sử dụng bởi:** LogRAG (encoder DeepSVDD, truy xuất RAG)

**2.1.4 Bài Toán Phát Hiện Bất Thường Log**

**Định nghĩa hình thức:**

**Đầu vào:**
- Tập huấn luyện: `D_train = {(x_1, y_1), ..., (x_n, y_n)}`
  - `x_i` = chuỗi log (block hoặc window)
  - `y_i ∈ {0, 1}` (0=Bình thường, 1=Bất thường)

**Đầu ra:**
- Bộ phân loại: `f: X → {0, 1}`
- Điểm tin cậy: `s: X → [0, 1]`

**Đánh giá:**
- Precision (Độ chính xác): `P = TP / (TP + FP)`
- Recall (Độ phủ): `R = TP / (TP + FN)`
- F1 Score: `F1 = 2PR / (P + R)`

**Thách thức:**
1. **Mất cân bằng lớp cao:** 2,93% (HDFS), 7,34% (BGL) bất thường
2. **Chiều cao:** ~300 template (BGL), độ dài chuỗi biến đổi
3. **Concept drift:** Hành vi hệ thống thay đổi theo thời gian
4. **Pattern mới:** Bất thường thường có các template chưa thấy

---

### 2.2 Phân Loại Các Phương Pháp Phát Hiện Bất Thường Log — 4-5 trang

**Sơ đồ phân loại:**

```
Các Phương Pháp Phát Hiện Bất Thường Log
│
├─ Học Máy Cổ Điển (2015-2020)
│  ├─ Có giám sát: SVM, Decision Tree, Random Forest
│  ├─ Không giám sát: One-Class SVM, Isolation Forest, LOF
│  └─ Bán giám sát: PU Learning
│
├─ Deep Learning (2016-2023)
│  ├─ Recurrent: LSTM, GRU, BiLSTM
│  │  └─ DeepLog (CCS 2017), LogAnomaly (IJCAI 2019), LogRobust (FSE 2019)
│  ├─ Autoencoder: VAE, DeepSVDD
│  │  └─ LogRAG sử dụng DeepSVDD (ISSRE 2024)
│  ├─ Attention: Transformer, BERT
│  │  └─ LogBERT (IJCNN 2021), LogFormer (AAAI 2024)
│  └─ Mạng Nơ-ron Đồ Thị
│     └─ LogEntity-Graph (TSE 2025)
│
└─ Mô Hình Ngôn Ngữ Lớn (2024-nay)
   ├─ Zero-shot: Kỹ thuật prompt (GPT-3.5, GPT-4)
   ├─ Few-shot: Học trong ngữ cảnh
   └─ Tăng cường RAG: LogRAG (ISSRE 2024) ⭐ Luận văn này
```

**Bảng 2.1: So Sánh Phương Pháp**

| Danh mục | Đại diện | Năm | Dữ liệu | F1 (HDFS) | F1 (BGL) | Đổi mới chính |
|----------|----------|-----|---------|-----------|----------|---------------|
| **ML cổ điển** | LightAD | 2024 | HDFS, BGL | **0,9990** | **0,9802** | Lựa chọn mô hình tự động |
| **LSTM** | DeepLog | 2017 | HDFS, BGL | 0,96 | 0,78 | DL đầu tiên |
| **Template2Vec** | LogAnomaly | 2019 | HDFS, BGL | 0,95 | 0,96 | Ngữ nghĩa + định lượng |
| **BERT** | LogBERT | 2021 | HDFS, BGL | 0,96 | 0,93 | LM pre-trained |
| **Transformer** | LogFormer | 2024 | HDFS, BGL | 0,98 | 0,97 | Adapter tuning |
| **LLM + RAG** | LogRAG | 2024 | HDFS, BGL | 0,888 | 0,845 | Zero-shot + giải thích được |

**Quan sát chính:**
1. **LightAD (ML đơn giản) SOTA:** Đáng ngạc nhiên là ML cổ điển thắng deep learning
2. **LLM kém hiệu năng:** F1 của LogRAG thấp hơn các phương pháp khác mặc dù sức mạnh LLM
3. **Giả thuyết đánh đổi:** LLM có thể cung cấp khả năng giải thích hơn F1 thuần túy

---

### 2.3 Tổng Quan Tài Liệu — 8-10 trang

**(Tích hợp nội dung từ TASK 1.2: `literature/03_literature_review.md`)**

**Tổ chức:**

**2.3.1 Công Trình Nền Tảng (2015-2019)**
- DeepLog (CCS 2017): LSTM đầu tiên, >1200 trích dẫn
- Drain (ICWS 2017): Parser de facto, >500 trích dẫn
- LogAnomaly (IJCAI 2019): Template2Vec + GRU, >400 trích dẫn
- LogRobust (FSE 2019): BiLSTM + Attention cho log không ổn định

**2.3.2 Kỷ Nguyên Deep Learning (2020-2023)**
- LogBERT (IJCNN 2021): BERT pre-trained cho log
- LogFormer (AAAI 2024): Học chuyển giao với adapter
- Nghiên cứu Thực nghiệm (ICSE 2022): Đánh giá nghiêm ngặt các phương pháp DL
- SpikeLog (TKDE 2024): Mạng nơ-ron spiking

**2.3.3 Kỷ Nguyên LLM (2024-nay)**
- LogRAG (ISSRE 2024): Dựa trên RAG đầu tiên, 2 giai đoạn (DeepSVDD + LLM)
- LogPrompt (ICSE 2024): Prompting zero-shot
- LightAD (ICSE 2024): Lựa chọn ML tự động (thắng DL!)
- Đánh giá Nghiêm ngặt (FSE 2024): Thách thức trong đánh giá log AD

**Bảng 2.2: Tóm Tắt Tài Liệu (32 Bài Báo, 2015-2026)**
(Từ TASK 1.2, Bảng trong `03_literature_review.md`)

---

### 2.4 Khoảng Trống Nghiên Cứu — 2-3 trang

**Khoảng trống 1: Không Có Đánh Giá LLM Toàn Diện**
> LogRAG (2024) là phương pháp LLM+RAG đầu tiên cho log AD, nhưng:
- **Không so sánh** với ML cổ điển và Transformer trong cài đặt công bằng
- **Không phân tích chi phí** (lời gọi API, bộ nhớ, độ trễ)
- **Không ablation** các thành phần RAG (chất lượng truy xuất, LLM backbone)

**Bằng chứng:**
- Tổng quan tài liệu (32 bài báo): Chỉ 1 bài báo sử dụng LLM+RAG (LogRAG)
- Các bài báo LLM khác (LogPrompt) chỉ sử dụng prompting, không có RAG
- Không có bài báo nào so sánh LLM vs Transformer vs ML với cùng tiền xử lý

**Khoảng trống 2: Chi Phí Bị Bỏ Qua Trong Đánh Giá**
> Hầu hết các bài báo chỉ báo cáo điểm F1, bỏ qua:
- **Thời gian huấn luyện:** Một số phương pháp mất nhiều ngày để huấn luyện
- **Độ trễ suy luận:** Quan trọng cho giám sát thời gian thực
- **Chi phí API:** GPT-4o-mini tốn $0,15 mỗi 1M token đầu vào
- **Bộ nhớ:** Một số phương pháp yêu cầu RAM 32GB+

**Bằng chứng:**
- Khảo sát 32 bài báo: Chỉ 3 báo cáo thời gian huấn luyện
- Không có bài báo nào báo cáo chi phí API
- Chỉ 1 bài báo (LightAD) báo cáo độ trễ suy luận

**Khoảng trống 3: Truy Xuất RAG Chưa Được Tối Ưu Cho Log**
> LogRAG sử dụng truy xuất ngữ nghĩa (độ tương đồng cosine trên embedding):
- **Vấn đề:** Có thể truy xuất các template không liên quan (nhiễu)
- **Kiến thức miền không được sử dụng:** Pattern đồng xuất hiện template bị bỏ qua
- **Cơ hội:** Lọc KB với ma trận đồng xuất hiện

**Bằng chứng:**
- Bài báo LogRAG: Không có ablation của chiến lược truy xuất
- Không có công trình trước đây về đồng xuất hiện template cho truy xuất
- Các phương pháp dựa trên đồ thị (LogEntity-Graph) sử dụng đồng xuất hiện nhưng không cho RAG

---

### 2.5 Định Vị Nghiên Cứu — 1-2 trang

**Luận Văn Này Giải Quyết Các Khoảng Trống:**

**Khoảng trống 1 → CĐ1 & MT1:**
> Đánh giá toàn diện LightAD, LogFormer, LogRAG với **tiền xử lý công bằng**, **cùng split**, **5 seeds**, và **kiểm định thống kê**.

**Khoảng trống 2 → CĐ2, CĐ3 & MT2:**
> Phân tích chi phí-lợi ích đầu tiên: đo **thời gian huấn luyện**, **độ trễ suy luận**, **bộ nhớ**, và **chi phí API** cùng với F1.

**Khoảng trống 3 → CĐ4 & MT3:**
> **Truy Xuất Có Hướng Dẫn Template (LogRAG-TG)** mới sử dụng ma trận đồng xuất hiện để lọc knowledge base RAG.

**Đóng góp dự kiến:**
1. Bằng chứng thực nghiệm cho lựa chọn phương pháp (khi nào dùng ML/Transformer/LLM?)
2. Đánh đổi chi phí-lợi ích (biên Pareto, tỷ lệ hiệu quả)
3. Cải tiến kỹ thuật (LogRAG-TG)
4. Đánh giá có thể tái tạo (gói replication)

**Hình 2.2: Định Vị Nghiên Cứu**
(Sơ đồ Venn: ML cổ điển ∩ Transformer ∩ LLM ∩ Phân tích chi phí ∩ RAG → Luận văn này)

---

### 2.6 Tóm Tắt — 1 trang

**Tóm tắt Chương 2:**

1. **Cơ bản:** Log, parsing (Drain), biểu diễn (đếm/chuỗi/embedding)
2. **Phân loại:** ML cổ điển → Deep Learning → LLM (3 kỷ nguyên)
3. **Tài liệu:** 32 bài báo (Q1/Q2, 2015-2026)
   - Nền tảng: DeepLog, Drain, LogAnomaly
   - Tiên tiến: LightAD (ML), LogFormer (Transformer), LogRAG (LLM)
4. **Khoảng trống:** Không có đánh giá LLM, chi phí bị bỏ qua, RAG chưa tối ưu
5. **Định vị:** Luận văn này lấp đầy cả 3 khoảng trống (CĐ1-4, MT1-3)

**Chuyển tiếp sang Chương 3:**
> Sau khi xác định các khoảng trống nghiên cứu, Chương 3 mô tả phương pháp luận của chúng tôi cho đánh giá toàn diện các phương pháp phát hiện bất thường log qua 3 mô hình với phân tích chi phí-lợi ích và cải tiến kỹ thuật cho truy xuất RAG.

---

## KẾ HOẠCH TÍCH HỢP

### Từ TASK 1.2 (Tổng Quan Tài Liệu):
- Mục 2.3: Sử dụng nội dung `literature/03_literature_review.md`
  - Tóm tắt 32 bài báo (2015-2026)
  - Phân loại theo phương pháp (LLM/RAG, Transformer, Graph, v.v.)
  - Bảng 2.2: Bảng tóm tắt (từ Mục 3 của file đó)

### Từ TASK 1.3 (Đặc Điểm Dữ Liệu):
- Mục 2.1.4: Sử dụng `literature/04_log_data_characteristics.md`
  - Đặc điểm HDFS (575K block, 2,93% bất thường)
  - Đặc điểm BGL (4,7M dòng, 7,34% bất thường)
  - Bảng phân tích so sánh

### Từ TASK 1.1 (Bài Báo Cốt Lõi):
- Mục 2.3.1-2.3.3: Sử dụng `literature/01_core_papers_summary.md`
  - Chi tiết LightAD (Mục 2 của file đó)
  - Chi tiết LogFormer (Mục 3)
  - Chi tiết LogRAG (Mục 4)

### Tham Chiếu Chéo:
- Chương 1.2 (CĐ) → Chương 3.1 (Giới thiệu phương pháp luận)
- Chương 2.4 (Khoảng trống) → Chương 1.4 (Đóng góp)
- Chương 2.2 (Phân loại) → Chương 3.3.2 (Phương pháp baseline)

---

## DANH SÁCH KIỂM TRA VIẾT

**Chương 1 (8-10 trang):**
- [ ] 1.1: Động cơ (khối lượng log, tiến hóa ML→DL→LLM, khoảng trống)
- [ ] 1.2: Câu hỏi nghiên cứu (CĐ1-4)
- [ ] 1.3: Mục tiêu (MT1-5)
- [ ] 1.4: Đóng góp (ĐG1-5)
- [ ] 1.5: Cấu trúc luận văn (6 chương + phụ lục)
- [ ] 1.6: Phạm vi & hạn chế

**Chương 2 (20-25 trang):**
- [ ] 2.1: Cơ bản (log, parsing, biểu diễn, bài toán)
- [ ] 2.2: Phân loại (3 kỷ nguyên, bảng so sánh)
- [ ] 2.3: Tổng quan tài liệu (tích hợp TASK 1.2, 32 bài báo)
- [ ] 2.4: Khoảng trống nghiên cứu (3 khoảng trống với bằng chứng)
- [ ] 2.5: Định vị nghiên cứu (sơ đồ Venn)
- [ ] 2.6: Tóm tắt + chuyển tiếp sang Chương 3

**Các Hình Cần Thiết:**
- Hình 1.1: Tăng trưởng khối lượng log (biểu đồ cột: 2015-2024)
- Hình 2.1: Cấu trúc cây Drain
- Hình 2.2: Định vị nghiên cứu (sơ đồ Venn)
- Hình 2.3: Dòng thời gian tiến hóa phương pháp (2015-2026)

**Các Bảng Cần Thiết:**
- Bảng 2.1: So sánh phương pháp (6 phương pháp × 7 cột)
- Bảng 2.2: Tóm tắt tài liệu (32 bài báo, từ TASK 1.2)

---

**Trạng thái:** ✅ Đề cương hoàn thành  
**Số từ (ước tính):**
- Chương 1: ~3.000 từ (8-10 trang)
- Chương 2: ~8.000 từ (20-25 trang)
- **Tổng:** ~11.000 từ (28-35 trang)

**Tiếp theo:** Viết Chương 1-2 sau khi thu thập dữ liệu thực nghiệm cho các ví dụ cụ thể
