# BÁO CÁO PHÂN TÍCH LỖI CÓ CẤU TRÚC & CASE STUDIES (RQ4a)

> **Nguồn dữ liệu:** `predictions.parquet` & `retrieval_log.jsonl` chính thức (`seed=42`, tập `test`) trên **HDFS_v1** (`57,507` blocks, `1,684` bất thường) và **BGL** (`22,791` cửa sổ 20s/10s, `1,446` bất thường).  
> **Bộ mã phân loại lỗi & Rubric:** [`methodology/rq4_error_codebook.md`](../methodology/rq4_error_codebook.md)  
> **Bảng tổng hợp tự động:** [`thesis/tables/table_rq4_error_taxonomy.md`](../thesis/tables/table_rq4_error_taxonomy.md)

---

## 1. Thống kê cấu trúc nguồn lỗi gốc của 2 tập dữ liệu

- **HDFS_v1 (`test`):**
  - **77.8%** (`1,310 / 1,684`) block bất thường **chỉ chứa các template bình thường** (bất thường chuỗi/tần suất `E2` — chặn trần Recall đơn-template ở `22.21%`).
  - **40.1%** (`675 / 1,684`) block bất thường có độ dài **> 20 sự kiện** (trực tiếp ảnh hưởng đến cắt cụt `window_size=20` của LogFormer `E3`).
- **BGL (`test`):**
  - **83.5%** (`1,207 / 1,446`) cửa sổ bất thường chứa **≥ 1 Drain template chưa từng xuất hiện trong `train`** (`E1` — nguyên nhân trực tiếp làm sụp LightAD Drain `dt`/`knn`/`slfn`).

---

## 2. Bảng phân rã định lượng lỗi FP/FN toàn benchmark

| Dataset | Mô hình | TP | FP | FN | FP có unseen tpl (E1) | FN có unseen tpl (E1) | FN toàn normal tpl (E2) | FN chuỗi dài >20 (E3) | Empty Ret % (E5) | Empty→Anom % (E6) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HDFS | LightAD (dt) | 1,684 | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | — | — |
| HDFS | LogFormer (scratch) | 1,399 | 11 | 285 | 0.0% | 0.0% | 99.3% | 99.6% | — | — |
| HDFS | LogFormer (adapter) | 1,393 | 26 | 291 | 0.0% | 0.0% | 99.3% | 99.3% | — | — |
| HDFS | LogRAG (Mistral) | 332 | 0 | 1,352 | 0.0% | 0.0% | 96.9% | 49.1% | 17.6% | 100.0% |
| HDFS | LogRAG (GPT-4.1) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 17.6% | 100.0% |
| HDFS | LogRAG-TG (Mistral) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 0.0% | 0.0% |
| HDFS | LogRAG-TG (GPT-4.1) | 374 | 0 | 1,310 | 0.0% | 0.0% | 100.0% | 48.2% | 0.0% | 0.0% |
| BGL | LightAD (semantics_match) | 1,398 | 49 | 48 | 100.0% | 70.8% | 29.2% | 56.2% | — | — |
| BGL | LightAD (Drain dt) | 500 | 11 | 946 | 45.5% | 96.8% | 2.0% | 84.9% | — | — |
| BGL | LogFormer (scratch) | 1,210 | 128 | 236 | 75.8% | 91.5% | 6.8% | 84.7% | — | — |
| BGL | LogFormer (adapter) | 1,086 | 118 | 360 | 86.4% | 90.6% | 6.9% | 82.5% | — | — |
| BGL | LogRAG (Mistral) | 1,351 | 474 | 95 | 100.0% | 45.3% | 47.4% | 64.2% | 20.1% | 59.2% |
| BGL | LogRAG (GPT-4.1) | 1,398 | 4,903 | 48 | 97.6% | 8.3% | 93.8% | 72.9% | 20.1% | 93.4% |
| BGL | LogRAG-TG (Mistral) | 1,337 | 122 | 109 | 92.6% | 48.6% | 21.1% | 63.3% | 6.6% | 96.0% |
| BGL | LogRAG-TG (GPT-4.1) | 1,398 | 5,091 | 48 | 97.7% | 8.3% | 93.8% | 72.9% | 6.6% | 100.0% |

---

## 3. Phân tích chồng lấp lỗi giữa các họ mô hình (Error Complementarity)

### 3.1. HDFS_v1 (`57,507` test blocks)
| Mô hình | Tổng FP | FP riêng mô hình | FP trùng ≥1 mô hình khác | Tổng FN | FN riêng mô hình | FN trùng ≥1 mô hình khác |
|---|---:|---:|---:|---:|---:|---:|
| LightAD (dt) | 1 | 1 | 0 | 0 | 0 | 0 |
| LogFormer (adapter) | 26 | 26 | 0 | 291 | 2 | 289 |
| LogRAG-TG (Mistral) | 0 | 0 | 0 | 1,310 | 0 | 1,310 |
| LogRAG-TG (GPT-4.1) | 0 | 0 | 0 | 1,310 | 0 | 1,310 |
| ALL_MODELS_CONSENSUS_ERROR | 0 | 0 | 0 | 0 | 0 | 0 |

### 3.2. BGL (`22,791` test windows)
| Mô hình | Tổng FP | FP riêng mô hình | FP trùng ≥1 mô hình khác | Tổng FN | FN riêng mô hình | FN trùng ≥1 mô hình khác |
|---|---:|---:|---:|---:|---:|---:|
| LightAD (semantics_match) | 49 | 0 | 49 | 48 | 0 | 48 |
| LightAD (Drain dt) | 11 | 6 | 5 | 946 | 806 | 140 |
| LogFormer (scratch) | 128 | 26 | 102 | 236 | 105 | 131 |
| LogRAG (GPT-4.1) | 4,903 | 4,821 | 82 | 48 | 22 | 26 |
| LogRAG-TG (Mistral) | 122 | 10 | 112 | 109 | 47 | 62 |
| ALL_MODELS_CONSENSUS_ERROR | 0 | 0 | 0 | 14 | 0 | 14 |

**Nhận xét bổ trợ lỗi:**
- Trên **HDFS**, `ALL_MODELS_CONSENSUS_ERROR` có **0 FP** và **0 FN** chung cho cả 4 họ mô hình — xác nhận các lỗi gần như rời nhau hoàn toàn: `LightAD (dt)` hầu như không lỗi (`1 FP / 0 FN`), `LogFormer` tập trung FN ở chuỗi dài bị cắt cụt (`E3`), còn `LogRAG`/`LogRAG-TG` tập trung FN ở nhóm bất thường chuỗi chỉ gồm template bình thường (`E2`, 100% FN của `LogRAG-TG` nằm trong nhóm này!).
- Trên **BGL**, phần lớn FP của `LogRAG (GPT-4.1)` (`4,903` FP) là **lỗi riêng biệt của nhánh OpenAI** (không bị `LightAD`, `LogFormer`, hay `LogRAG-TG Mistral` mắc phải), xác nhận nguyên nhân nằm ở thiên lệch *over-conservatism* (`E6`) kết hợp retrieval rỗng (`E5`).

---

## 4. Tám (08) Case Studies nguyên văn từ dữ liệu thực nghiệm

### Case 1 (BGL — `E5` được `LogRAG-TG` khắc phục): Cứu template FP số 1 (`22,173` dòng) của `Mistral-7B`
- **Template truy vấn (`22,173` dòng trên BGL test):** `Kernel detected <*> integer alignment exceptions <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*>`
- **Baseline `LogRAG (Mistral)`:** `retrieved = []` (rỗng `[]`) → dự đoán **`Anomaly (FP)`**.
  - *Lý do Baseline:* "The input log template does not match any of the known normal log templates. The log template contains repeated occurrences of 'iar' and 'dear' which could potentially indicate some kind of error or exception in the system. However, without more context or inf"
- **Đề xuất `LogRAG-TG (Mistral)`:** `unseen_ctx_ppmi` truy xuất được `['iar <*> dear <*>', 'ciodb has been restarted.']` → sửa đúng thành **`Normal (TN)`**.
  - *Lý do LogRAG-TG:* "{
  "is_anomaly": 0,
  "reason": "The input log template 'Kernel detected <*> integer alignment exceptions <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> iar <*> dear <*> <*> ia"

### Case 2 (BGL — `E5 + E6`): Thiên lệch quá bảo thủ (*Over-Conservatism*) của flagship `GPT-4.1` trên `134,852` dòng telemetry bình thường
- **Template truy vấn (`134,852` dòng bình thường trên BGL test):** `<*> microseconds spent in the rbs signal handler during <*> calls. <*> microseconds was the maximum time for a single instance of a correctable ddr.`
- **Baseline `LogRAG (GPT-4.1)`:** `retrieved = []` (rỗng) → dự đoán **`Anomaly (FP)`**.
  - *Lý do GPT-4.1:* "There are no known normal log templates provided for comparison, so structural similarity cannot be established. Independently analyzing the log template, it mentions 'correctable ddr' and 'signal handler', along with timing information. The phrase 'correctable ddr' suggests the log is reporting hardware memory errors "
- **Baseline `LogRAG (Mistral-7B 4-bit)`:** cùng `retrieved = []` → tự nhận diện đúng là **`Normal (TN)`**.
  - *Lý do Mistral-7B:* "The input log template does not match any of the known normal log templates. However, based on the given context, the log template appears to be reporting on the time spent in a signal handler during RBS calls, which is a common type of system performance log."

### Case 3 (BGL — `E6`): Hiện tượng cứng nhắc từng chữ (*Hyper-Literalism*) của `GPT-4.1` trên chính ví dụ Type 2 trong `LogRAG.pdf`
- **Template truy vấn (`10,435` dòng bình thường — trùng ví dụ Type 2 Bảng IV của `LogRAG.pdf`):** `<*> ddr error(s) detected and corrected on rank 0, symbol <*> over <*> seconds`
- **Top-2 mẫu KB bình thường truy xuất được:** `['<*> ddr errors(s) detected and corrected on rank 0, symbol <*> bit <*>', '<*> ddr errors(s) detected and corrected on rank 0, symbol 0, bit <*>']`
- **`LogRAG (GPT-4.1)`:** Dù có 5 mẫu KB tương tự vẫn phán **`Anomaly (FP)`** do quá cứng nhắc từng chữ.
  - *Lý do GPT-4.1:* "The input log template '<*> ddr error(s) detected and corrected on rank 0, symbol <*> over <*> seconds' is structurally different from all 5 known normal log templates. The known templates report errors detected and corrected on a specific symbol and bit, or provide a total count of errors, but none mention a time dura"
- **`LogRAG (Mistral-7B 4-bit)`:** Phân loại đúng **`Normal (TN)`**.
  - *Lý do Mistral-7B:* "The input log template is structurally and semantically similar to the known normal log templates. It follows the same format and contains the expected keywords ('ddr errors(s) detected and corrected') and placeholders ('<*>')."

### Case 4 (BGL — Ablation ND4): Tại sao `Hybrid Soft PPMI (v2)` sửa được lỗi cắt nhầm bản sao Drain của `Hard PPMI (v1)`
- **Template bình thường bị Hard PPMI cắt nhầm (`14,481` dòng trên BGL test):** `MACHINE CHECK <*> <*> <*> <*> iar 0x00000000 lr <*>`
- **`Hard PPMI (v1)`:** Lọc cứng theo cửa sổ 20s bỏ sót bản sao ngữ nghĩa (`retrieved = ['ciodb has been restarted.', 'idoproxydb has been started: $Name: <*> $ Input parameters: -enableflush -loguserinfo db.properties BlueGene1']`) → `GPT-4.1` phán **`Anomaly (FP)`**.
- **`Hybrid Soft PPMI (v2, cosine ≥ 0.85)`:** Hợp nhất `S_ppmi ∪ S_sem(≥0.85)` bảo toàn bản sao ngữ nghĩa (`retrieved = ['machine check <*>', 'ciodb has been restarted.']`) → `GPT-4.1` sửa đúng thành **`Normal (TN)`**!

### Case 5 (BGL — `E1`): Drain `unseen template drift` đánh sập `LightAD (dt)` nhưng `semantics_match` vượt qua
- **Cửa sổ BGL (`win_id = 4878`):** nhãn thực `Anomaly (1)`, dài `1` dòng, chứa `1` Drain template **chưa từng thấy trong `train`**: `['idoproxy communication failure: socket closed']`.
- **`LightAD (Drain dt)`** không có trọng số cho cột template mới → bỏ sót **`Normal (FN)`** (chiếm `916`/`946` tổng số FN của `dt`!).
- **`LightAD (semantics_match)`** so khớp tập từ khóa Jaccard trực tiếp trên `Content` (không phụ thuộc ID Drain) → bắt chính xác **`Anomaly (TP)`**.

### Case 6 (HDFS — `E3`): Cắt cụt cửa sổ `window_size = 20` gây FN cho `LogFormer`
- **Block HDFS (`blk_8289670816529110089`):** nhãn thực `Anomaly (1)`, tổng độ dài chuỗi **`29` sự kiện** (vượt ngưỡng cắt `window_size = 20`).
- **`LogFormer (scratch)`** chỉ thấy 20 sự kiện đầu (`y_score = 0.0003`) → bỏ sót **`Normal (FN)`**.
- Các sự kiện bị cắt ở phần đuôi (`[20:25]`): `['<*>Got exception while serving<*>to<*>', '<*>Served block<*>to<*>', '<*>BLOCK* NameSystem<*>delete:<*>is added to invalidSet of<*>', '<*>BLOCK* NameSystem<*>delete:<*>is added to invalidSet of<*>', '<*>BLOCK* NameSystem<*>delete:<*>is added to invalidSet of<*>']`.
- **`LightAD (dt)`** đếm toàn bộ sự kiện trong block không cắt cụt → phát hiện chính xác **`Anomaly (TP)`**.

### Case 7 (HDFS — `E2`): Bất thường chuỗi toàn template bình thường chặn trần Recall của `LogRAG`/`LogRAG-TG`
- **Block HDFS (`blk_8289670816529110089`):** nhãn thực `Anomaly (1)`, dài `29` sự kiện, chứa `10` loại template — **100% đều là template bình thường trong KB** (`['T2: <*>Served block<*>to<*>', 'T3: <*>Got exception while serving<*>to<*>', 'T4: <*>Receiving block<*>src:<*>dest:<*>']`).
- Vì không có template lỗi đơn lẻ nào (bất thường do thiếu bước xác nhận/ghi block trong chu trình HDFS), cả `LogRAG` và `LogRAG-TG` đều bỏ sót (**`FN`** — thuộc nhóm `1,310/1,684 = 77.8%` block bất thường chỉ chứa template bình thường).
- Ngược lại, `LightAD (dt)` bắt ngay qua vector đếm tần suất bất cân xứng (**`TP`**).

### Case 8 (BGL — Lỗi tồn dư FN của `LogRAG-TG Mistral`): *False reassurance* khi mẫu KB gần giống về cấu trúc
- **Template lỗi thực tế bị `LogRAG-TG (Mistral)` bỏ sót (`38` cửa sổ FN):** `rts: kernel terminated for reason <*>`
- **Top-2 KB truy xuất được:** `['ciod: pollControlDescriptors: Detected the debugger died.', 'rts: bad message header: expecting type <*> instead of type <*> <*> <*> 00000001 00000000) <*> PSR1=00000000 <*> PIXF=00000007']`
- **Phán đoán:** `Normal (FN)` — *Lý do Mistral:* "{
  "is_anomaly": 0,
  "reason": "The input log template 'rts: kernel terminated for reason <*>' is structurally similar to the known normal log templates. However, since the reason for the kernel termination is not specified in the log template itself, it cannot be definitively "
- **Phân tích:** Mẫu truy xuất bình thường có cấu trúc gần tương đồng làm LLM đánh giá thấp mức độ nghiêm trọng của từ khóa lỗi (*false reassurance*).
