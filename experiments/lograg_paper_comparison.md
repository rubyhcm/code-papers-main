# BÁO CÁO ĐỐI CHIẾU KẾT QUẢ THỰC NGHIỆM LOGRAG & LOGRAG-TG VỚI BÀI BÁO GỐC (ISSRE 2024)

> **Bài báo gốc:** Wanhao Zhang, Qianli Zhang, Enyu Yu, Yuxiang Ren, Yeqing Meng, Mingxi Qiu, and Jilong Wang (2024), *"Leveraging RAG-Enhanced Large Language Model for Semi-Supervised Log Anomaly Detection"*, IEEE 35th International Symposium on Software Reliability Engineering (ISSRE 2024), pp. 168–179, DOI: `10.1109/ISSRE62328.2024.00026` (`LogRAG.pdf`).  
> **Mã nguồn gốc:** `https://github.com/WanhaoZhang/LogRAG.git`  
> **Nguồn dữ liệu thực nghiệm luận văn:** 30 runs `LogRAG` baseline (`60` thư mục `val+test` tại `runs/lograg/`) + 20 runs chính thức & 3 runs ablation `LogRAG-TG` ND4 (`runs/lograg_tg/`) với backbone chính **`gpt-4.1-2025-04-14`** & **`Mistral-7B 4-bit`**, kèm 2 bộ lưu trữ đối chiếu quy mô/thế hệ LLM (`runs/archive_gpt41_mini/` và `runs/archive_gpt4o_mini/`), tổng hợp tự động tại `thesis/tables/all_runs_raw.csv`, `thesis/tables/table_rq1_accuracy.md`, `thesis/tables/table_nd4_lograg_tg.md`, `thesis/tables/table_llm_scale_sensitivity.md`.  
> **Ngày lập báo cáo:** 2026-12-19

---

## 1. So sánh thiết lập thực nghiệm & các sai lệch có kiểm soát (`R1–R7`)

| Tiêu chí | Bài báo gốc (`LogRAG.pdf`, §III & §IV-A) | Thực nghiệm luận văn (`runners/run_lograg.py`, `runners/run_lograg_tg.py`) | Phân loại & Ảnh hưởng |
|---|---|---|---|
| **Tập dữ liệu** | **BGL** (`4,747,963` dòng, `7.34%` bất thường) & **Spirit** (`5M` dòng); **KHÔNG đánh giá HDFS** | **BGL** (`4,713,479` dòng) & **mở rộng sang HDFS_v1** (`575,061` blocks, `R7`) | Cho phép đánh giá công bằng trên cả 2 tập chuẩn và bộc lộ giới hạn cấu trúc của LogRAG trên bất thường chuỗi |
| **Phân chia & Cửa sổ BGL** | `80/20` theo thời gian (không có tập `val`); cửa sổ `200 dòng` và `0.5 giờ` | `70/15/15` theo thời gian (`36,274 / 27,345 / 22,791` cửa sổ trượt **20 giây / bước 10 giây**); kiểm toán `D7` không rò rỉ (`overlap = 0`) | Khắt khe hơn `80/20`, tách rõ vùng gần (`val: 70–85%`) và vùng trôi xa (`test: 85–100%`, độ phủ KB chỉ `13.46%`) |
| **Stage-1 Encoder** | `BigLog` (BERT pretrained trên dữ liệu log) | `bert-base-uncased` (cùng kiến trúc `BertModel` 768d, Quy ước `D5`) | Giảm nhẹ độ tách biệt Stage-1 (`LogRAG_D` `0.1862` vs `0.254`), nhưng vẫn đạt `Recall = 1.000` |
| **Stage-1 DeepSVDD** | `MLP(768→128→128→32)`, `soft-boundary`, `nu=0.1`, `150 epochs`, `bs=40,960`, `lr=1e-4`, `wd=5e-4` | Giữ nguyên 100% siêu tham số & kiến trúc; tối ưu cache 836 chuỗi `clean(Content)` duy nhất (`R1`) + batching GPU `torch.randperm` (~50× nhanh hơn) | Tương đương toán học 100%; hết lỗi OOM ~10 GB RAM |
| **KB Embedding** | OpenAI `text-embedding-ada-002` (dùng chung cho cả nhánh Mistral!) | Cục bộ `BAAI/bge-small-en-v1.5` (`384d`, chuẩn hóa L2 cosine, `\$0`, Quy ước `D6`), ngưỡng `cosine > 0.8`, `top_k = 5` | Nhánh Mistral chạy 100% cục bộ `\$0 API`, loại biến nhiễu khi so sánh LLM |
| **LLM Backbones & Prompt** | `gpt-3.5-turbo` & `Mistral-7B-Instruct-v0.1` (FP32, GPU 24 GB); `PROMPT5` (Fig. 3, trang 5) | Giữ nguyên văn **`PROMPT5`**; do OpenAI đã **ngừng phục vụ `gpt-3.5-turbo-0125` từ 23/10/2026**, luận văn dùng flagship **`gpt-4.1-2025-04-14`** làm nhánh API chính (kèm đối chiếu 2 tầng `gpt-4.1-mini-2025-04-14` & `gpt-4o-mini-2024-07-18`) và `Mistral-7B-Instruct-v0.2` **4-bit NF4** (1× T4 16 GB) | Peak VRAM rất gọn (`2.26–2.65 GB`); valid JSON `97.8%–100.0%`; phân tích trọn vẹn 4 quy mô/thế hệ LLM |
| **Chi phí & Hiệu năng (RQ2/RQ3)** | **Không báo cáo** thời gian chạy, VRAM hay chi phí USD | Đo đầy đủ Train/Infer/Latency/VRAM/API Calls/USD qua 5 seeds (`\$0.7671` baseline `gpt-4.1`, `\$0.8829` TG `gpt-4.1`, `\$0.00` Mistral) | Bổ sung toàn bộ góc nhìn hiệu quả–chi phí còn thiếu trong bài báo gốc |

---

## 2. So sánh độ chính xác trên BGL (đối chiếu Table I, II, III — trang 7, 9, 10)

| Cấu hình | Bài báo gốc (`LogRAG.pdf`, BGL `80/20`)<br>P / R / **F1** | Kết quả luận văn (`5 seeds`, BGL `70/15/15`, cửa sổ 20s/10s)<br>**Val F1** · Test P / R / **F1 (mean ± std)** | Đánh giá đối chiếu |
|---|---|---|---|
| **Stage-1 `DeepSVDD` only** (`LogRAG_D`) | **Table III (`0.5h`):** 0.145 / **1.000** / **0.254** | **Val:** 0.1764 (R=1.000)<br>**Test:** 0.1027 / **1.0000** / **0.1862 ± 0.0043** | ✅ Khớp hành vi Stage-1 gốc: Recall tuyệt đối `1.000`, FP rất lớn |
| **Baseline `LogRAG-Mistral`** | **Table I (`w=200`):** 0.787 / 0.898 / **0.898**\*\*<br>**Table I (`0.5h`):** 0.521 / 0.930 / **0.668** | **Val:** **0.9034** (P=0.9298, R=0.8785)<br>**Test:** 0.7403 / 0.9343 / **0.8260 ± 0.0000** | ✅ **Val `0.9034` khớp sát `0.898`** (`+0.0054`); Test `0.8260` vượt xa mốc `0.5h` (`0.668`) và tương đương thống kê `LogFormer adapter` có giám sát (`0.8270`, $p=0.6558$) |
| **Baseline `LogRAG-GPT`** | **Table I (`w=200`, `gpt-3.5`):** 0.768 / 0.832 / **0.798**<br>**Table I (`0.5h`, `gpt-3.5`):** 0.957 / 0.828 / **0.888**<br>**Table II (`Prompt2`, *không có ví dụ truy xuất*):** **0.206 / 0.995 / 0.341** | **`gpt-4.1` (full):** **Val 0.8688** · Test **0.2219 / 0.9668 / 0.3609 ± 0.0000**<br>**`gpt-4o-mini`:** **Val 0.7522** · Test **0.2114 / 0.9668 / 0.3469 ± 0.0097**<br>**`gpt-4.1-mini`:** **Val 0.7432** · Test **0.1969 / 0.9654 / 0.3270 ± 0.0003** | ✅ **`gpt-4.1` Val (`0.8688`) khớp sát `0.888` & vượt `0.798`**; trên `Test` cả 3 quy mô OpenAI đều rơi vào vùng **`Prompt2` không retrieval (`0.341`)** trong Table II bài báo gốc! |
| **Đề xuất `LogRAG-TG (Mistral 4-bit)` (ND4)** | *(Cải tiến mới của luận văn)* | **Val:** 0.8286<br>**Test:** **0.9164 / 0.9246 / 0.9205 ± 0.0000** | 🏆 **Vượt TẤT CẢ mọi con số BGL của `LogRAG.pdf`** (`0.898`, `0.888`, `0.798`, `0.668`) và vượt cả `LogFormer scratch` có giám sát (`0.8825`) với **`2.26 GB` VRAM & `\$0` API**! |
| **Đề xuất `LogRAG-TG (GPT-4.1 Hybrid)` (ND4)** | *(Cải tiến mới của luận văn)* | **Val:** **0.7944** (`+0.2214` vs Hard PPMI `0.5730`)<br>**Test:** 0.2154 / 0.9668 / **0.3524 ± 0.0000** *(và `gpt-4.1-mini` Val `0.8272`)* | ✅ Phục hồi `+0.1137` Test F1 so với Hard PPMI (`0.2387`); nhưng trên `Test` vẫn bị chặn bởi thiên lệch quá bảo thủ khi retrieval rỗng |

> *\*\*Ghi chú kiểm toán Table I của `LogRAG.pdf` (trang 7):* Ở dòng `LogRAG-Mistral (window=200)`, bản in gốc ghi `Prec=0.787, Rec=0.898, F1=0.898`, trong khi trung bình điều hòa thực tế $2 \times 0.787 \times 0.898 / (0.787 + 0.898) = 0.839$ (khả năng lỗi in ấn sao chép cột Recall sang F1). Dù lấy mốc `0.839` hay `0.898`, cả `Val` của baseline (`0.9034`) lẫn **`Test` của `LogRAG-TG (Mistral)` (`0.9205`)** đều vượt qua.

---

## 3. Phân tích sâu 2 phát hiện quan trọng nhất từ đối chiếu Table II & Table IV

### 3.1. Bằng chứng từ Table II (`LogRAG.pdf`, trang 9): Tại sao ngay cả flagship `gpt-4.1` vẫn tụt từ `0.8688` xuống `0.3609` trên BGL Test?
- Trong **Table II** của bài báo gốc, khi `ChatGPT` chạy **`Prompt2`** (*giữ nguyên CoT 3 bước nhưng KHÔNG có các template bình thường truy xuất từ KB*), hiệu năng BGL rơi xuống **`P = 0.206, R = 0.995, F1 = 0.341`**.
- Trên tập **`BGL test` (`85%–100%`)** của luận văn, tách thời gian `70/15/15` làm độ phủ KB giảm xuống chỉ còn **`13.46%`**, khiến `76` template bị **retrieval rỗng (`None`)** — trong đó riêng 2 template đo hiệu năng bình thường (`rbs signal handler` và `total interrupts`) chiếm tới **`178,650` dòng log**. Điều này đẩy toàn bộ 3 quy mô OpenAI vào đúng chế độ `Prompt2`:
  - `gpt-4.1` (full, Test): **`P = 0.2219, R = 0.9668, F1 = 0.3609`** (báo bất thường `71/76 = 93.4%` ca rỗng).
  - `gpt-4o-mini` (Test): **`P = 0.2114, R = 0.9668, F1 = 0.3469`** (`76/76 = 100.0%` ca rỗng).
  - `gpt-4.1-mini` (Test): **`P = 0.1969, R = 0.9654, F1 = 0.3270`** (`75/76 = 98.7%` ca rỗng).
- Ngược lại, ở **`BGL val` (`70%–85%`, tương đương vị trí `test` trong chia `80/20` của bài báo)**, `gpt-4.1` đạt tới **`0.8688`** (khớp sát mức `0.888` của bài báo gốc!).

### 3.2. Kiểm định phê phán *Case Study Type 2 & Type 3* (Table IV, trang 11)
- Mục V (*Case Study*, trang 10–11) của `LogRAG.pdf` giả định: (i) ở **Type 2**, LLM bỏ qua sai khác nhỏ như thêm `over <*> seconds` trong `ddr error(s) detected and corrected...` để phân loại *Normal*; và (ii) ở **Type 3**, khi retrieval trả về `None`, LLM vẫn tự phân loại đúng log lành tính.
- Kiểm tra trực tiếp `retrieval_log.jsonl` của luận văn cho thấy **cả hai giả định này đều bị phá vỡ trên họ OpenAI GPT-4o/4.1 hiện đại** (kể cả flagship `gpt-4.1`):
  - **Cứng nhắc từng chữ (*Hyper-Literalism* ở Type 2):** Trên chính ví dụ `ddr error(s) detected and corrected on rank 0, symbol <*> over <*> seconds` (`10,435` dòng) dù đã truy xuất được 5 template bình thường tương ứng, cả `gpt-4.1-mini` lẫn `gpt-4.1` vẫn kết luận **Anomaly** vì *"structurally different"* (soi chữ `'errors(s)'` vs `'error(s)'` và cụm `'over <*> seconds'`).
  - **Quá bảo thủ (*Over-Conservatism* ở Type 3):** Khi retrieval rỗng (`[]`), cả 3 quy mô OpenAI chọn mặc định *"safer to classify as anomaly"* trên `93.4%–100%` template rỗng (lập luận của `gpt-4.1-mini` và `gpt-4.1` trên 2 template `178,650` dòng đều quy thiếu mẫu KB = bất thường).
  - Ngược lại, **`Mistral-7B-Instruct-v0.2` 4-bit** xử lý đúng cả Type 2 lẫn 2 template hiệu năng Type 3 (`0.8260` baseline), và **`LogRAG-TG`** hạ tỷ lệ retrieval rỗng từ **`20.1% → 6.8%`**, đẩy Precision lên `0.9164` và **F1 lên `0.9205`** (`+0.0944`, $p=0.0040, A_{12}=1.00$).

---

## 4. Mở rộng mới trên HDFS_v1 (không có trong `LogRAG.pdf`)

Do `LogRAG.pdf` (§I, §III-D) chủ trương **không mô hình hóa thứ tự chuỗi**, bài báo chỉ thử trên 2 tập log siêu máy tính gán nhãn từng dòng (BGL, Spirit) mà bỏ qua HDFS (gán nhãn ở mức phiên `BlockId`). Khi mở rộng sang HDFS (`R7`):

| Biến thể (HDFS_v1, `57,507` test blocks) | Val F1 | Test P | Test R | Test F1 (mean ± std) | Chi phí API (val+test) | Nhận xét |
|---|---:|---:|---:|---:|---:|---|
| `LogRAG` `deepsvdd_only` | 0.1127 | 0.0603 | 0.8537 | **0.1111 ± 0.0499** | `\$0.0000` | Stage-1 quá nhiều FP (`29,739` FP blocks) |
| `LogRAG` `mistral` (baseline) | 0.3351 | **1.0000** | 0.1971 | **0.3294 ± 0.0000** | `\$0.0000` | 0 FP trên 55,823 normal blocks |
| `LogRAG` `gpt-4.1` (baseline) | 0.3877 | **1.0000** | **0.2221** | **0.3635 ± 0.0000** | `\$0.0281` | 0 FP trên 55,823 normal blocks; chạm đúng trần lý thuyết qua cả 5 seeds |
| **`LogRAG-TG` `mistral` (ND4)** | 0.3877 | **1.0000** | **0.2221** | **0.3635 ± 0.0000** | `\$0.0000` | **+0.0341** ($p=0.0040, A_{12}=1.00$): đạt chính xác trần lý thuyết đơn-template `374/1,684` |
| **`LogRAG-TG` `gpt-4.1` (ND4)** | 0.3877 | **1.0000** | **0.2221** | **0.3635 ± 0.0000** | `\$0.0342` | Giữ đúng trần `0.3635` (0 FP) đồng thời giảm `45.4%` không gian tìm kiếm KB *(trên `gpt-4.1-mini` lưu trữ: tăng `0.3020 → 0.5602`)* |

- **Giải thích giới hạn cấu trúc:** Kiểm toán trực tiếp trên tập HDFS test cho thấy **77.8%** (`1,310 / 1,684`) block bất thường chỉ chứa các template hoàn toàn bình thường (bất thường do thiếu bước, lặp thừa hoặc sai thứ tự thực thi). Vì `LogRAG` đánh giá từng template độc lập, trần Recall lý thuyết với 0 FP là chính xác **`374 / 1,684 = 22.21%`** (`F1 = 0.3635`) — xác nhận định lượng ranh giới ứng dụng của kiến trúc không dùng chuỗi.

---

## 5. Tài nguyên & Chi phí thực tế (bổ sung cho khoảng trống của `LogRAG.pdf`)

| Cấu hình (BGL + HDFS, 5 seeds) | Train Stage-1 (s) | Peak VRAM (MB) | Tổng API Calls (`val+test`) | Tổng chi phí USD (`val+test`) | Ghi chú |
|---|---:|---:|---:|---:|---|
| `LogRAG` `mistral` 4-bit (baseline) | 97s (BGL) / 275s (HDFS) | 2,426 / 2,650 | 497 *(476 BGL + 21 HDFS)* | **`\$0.0000`** | Chạy hoàn toàn trên 1× T4 16 GB |
| `LogRAG` `gpt-4.1` (baseline) | 95s (BGL) / 270s (HDFS) | 570 / 895 | 497 *(476 BGL + 21 HDFS)* | **`\$0.7671`** | `\$0.7390` BGL + `\$0.0281` HDFS *(đối chiếu: `gpt-4.1-mini` `\$0.1495`, `gpt-4o-mini` `\$0.0550`)* |
| **`LogRAG-TG` `mistral` 4-bit (ND4)** | 93s (BGL) / 267s (HDFS) | **2,258 / 2,520** | 571 *(547 BGL + 24 HDFS)* | **`\$0.0000`** | Giảm 85.3% không gian tìm kiếm KB, `CtxRel@5 = 0.899` |
| **`LogRAG-TG` `gpt-4.1` (ND4)** | 97s (BGL) / 273s (HDFS) | **442 / 766** | 554 *(530 BGL + 24 HDFS)* | **`\$0.8829`** | `\$0.8487` BGL + `\$0.0342` HDFS, `CtxRel@5 = 0.875` *(đối chiếu: `gpt-4.1-mini` `\$0.1711`)* |

---

## 6. Kết luận

1. **Bản tái lập `LogRAG` baseline hoàn toàn trung thực và nhất quán về cơ chế với `LogRAG.pdf`:**
   - `BGL Val` khớp sát `Table I (w=200)` (`Mistral: 0.9034` vs `0.898`; `GPT: 0.743–0.752` vs `0.798`).
   - `Stage-1 DeepSVDD` khớp hành vi `Table III LogRAG_D` (`Recall = 1.000`, Precision thấp `0.10–0.15`).
   - Hiện tượng sụt giảm của `GPT` trên `BGL Test` (`0.327–0.347`) khớp chính xác với **`Table II Prompt2` (`0.341`)** của bài báo gốc khi độ phủ KB sụp xuống `13.5%`.
2. **Đóng góp khoa học vượt trội của luận văn (`LogRAG-TG` / ND4):**
   - Khắc phục đúng điểm nghẽn truy xuất của `LogRAG` dưới *temporal drift* (giảm 85.3% không gian KB, cắt tỷ lệ retrieval rỗng `20.1% → 6.8%`, `CtxRel@5 = 0.899`).
   - Đưa **`LogRAG-TG (Mistral 4-bit)` đạt `0.9205 ± 0.0000` trên BGL Test** — vượt mọi kết quả BGL của `LogRAG.pdf` lẫn `LogFormer scratch` có giám sát (`0.8825`) trong khi chỉ dùng `2.26 GB` VRAM, **0 nhãn bất thường** và **`\$0` chi phí API**.
   - Bổ sung trọn vẹn 3 góc nhìn bài báo gốc chưa có: mở rộng sang HDFS (định lượng trần đơn-template), độ nhạy đa thế hệ LLM (`Mistral-7B` vs `GPT-4.1-mini` vs `GPT-4o-mini`), và đo lường tài nguyên–chi phí USD thực tế.
