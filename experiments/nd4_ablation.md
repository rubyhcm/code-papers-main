# BÁO CÁO ĐỀ XUẤT & ABLATION ND4: `LogRAG-TG` (TEMPLATE-GUIDED RETRIEVAL)

> **Ngày hoàn thành:** 2026-12-19  
> **Mã nguồn:** [`lograg_tg/cooccurrence.py`](../lograg_tg/cooccurrence.py), [`lograg_tg/template_filter.py`](../lograg_tg/template_filter.py), [`runners/run_lograg_tg.py`](../runners/run_lograg_tg.py), [`tests/test_lograg_tg.py`](../tests/test_lograg_tg.py) (8/8 unit tests PASS)  
> **Bảng & biểu đồ tự động:** [`thesis/tables/table_nd4_lograg_tg.md`](../thesis/tables/table_nd4_lograg_tg.md), [`thesis/tables/table_statistical_tests.md`](../thesis/tables/table_statistical_tests.md), [`thesis/tables/table_llm_scale_sensitivity.md`](../thesis/tables/table_llm_scale_sensitivity.md), [`thesis/figures/fig4_nd4_lograg_tg_comparison.svg`](../thesis/figures/fig4_nd4_lograg_tg_comparison.svg).

---

## 1. Động lực thực nghiệm từ lỗi của `LogRAG` gốc

Phân tích `runs/lograg/bgl/*/test/seed42/retrieval_log.jsonl` trên unified split BGL (`70/15/15` theo thời gian, 20s/10s) phơi bày điểm nghẽn cốt lõi của truy xuất cosine phẳng (`cosine > 0.8` trên toàn bộ `1,291` templates KB):
1. **Độ phủ KB cực thấp do *template drift*:** Chỉ `13.46%` template trên `BGL test` xuất hiện trong KB bình thường (`train + val`), khiến **20.1% (`76/379`)** template bị DeepSVDD gắn cờ nhận về **retrieval rỗng (`context = None`)**.
2. **Hệ quả nghiêm trọng lên False Positives:**
   - Với **Mistral-7B 4-bit**, chỉ riêng **1 template retrieval rỗng** (`Kernel detected <*> integer alignment exceptions <*> iar <*> dear <*>`, `22,173` dòng) chiếm **82.5% tổng số dòng FP**!
   - Với toàn bộ **3 thế hệ/quy mô OpenAI** (`gpt-4o-mini`, `gpt-4.1-mini`, và cả flagship **`gpt-4.1-2025-04-14`**), khi `context = None`, tỷ lệ báo bất thường vẫn lên tới **93.4%–100.0%** (`71–76/76` templates, gồm 2 template đo hiệu năng bình thường `134,852` + `43,798` dòng).
3. **Cơ hội khai thác cấu trúc không giám sát:** **76.4%–85.1%** các template FP có **2–40 template bình thường đã biết trong KB xuất hiện cùng cửa sổ 20s** (`C_q`).

---

## 2. Thiết kế `LogRAG-TG` (Quyết định D9 & D10 — So sánh có kiểm soát tuyệt đối)

Để mọi thay đổi hiệu năng đều quy trực tiếp về cơ chế truy xuất (không prompt-hacking, không rò rỉ dữ liệu):
- **Giữ nguyên 100%** Stage-1 DeepSVDD (cùng hạt giống, cùng embedding, cùng danh sách template bị gắn cờ), **nguyên văn `PROMPT5`**, cùng `BAAI/bge-small-en-v1.5` (D6) và cùng chia KB sạch rò rỉ (D7 — kiểm toán tự động `lograg_tg_kb_audit_{bgl,hdfs}.json`: **`overlap = 0`**).
- **Ma trận đồng xuất hiện PPMI không giám sát (`lograg_tg/cooccurrence.py`):** Xây chỉ từ các dòng/block bình thường (`train` cho `val`, `train+val` cho `test`). Trên BGL, đồ thị PPMI phủ đủ **`1,291 / 1,291`** template KB với **`66,216` cạnh có hướng** (`median_degree = 30.0`).
- **Chọn ứng viên D9 + Contextual Fallback cho Unseen Templates:**
  - Nếu $T_q \in \text{KB}$ (`seen_ppmi`): chọn $\{T_q\} \cup \text{Top-}30$ láng giềng PPMI.
  - Nếu $T_q \notin \text{KB}$ (`unseen_ctx_ppmi`): trích xuất tập template KB đồng xuất hiện cùng cửa sổ đánh giá $C_q$ (không dùng nhãn!), hợp nhất $C_q$ và $\text{Top-}15$ láng giềng PPMI của mỗi $c \in \text{Top-}5(C_q)$.
  - **Hybrid Soft PPMI (`hybrid_sem_threshold = 0.85`):** Hợp nhất tập ứng viên PPMI với mọi bản sao ngữ nghĩa rất gần (`cosine ≥ 0.85`) để tránh cắt nhầm các biến thể Drain bình thường (khắc phục điểm yếu của Hard PPMI v1).
  - Xếp hạng bằng điểm kết hợp $(1 - \lambda)\cdot s_{\text{cos}} + \lambda \cdot s_{\text{ppmi}}$ ($\lambda = 0.25$, `tg_threshold = 0.65` trong tập lọc PPMI; giữ `fallback_threshold = 0.80` khi rơi về `full_kb_fallback`).

---

## 3. Kết quả chính thức 5 seeds — `LogRAG-TG` vs. Baseline `LogRAG` & `LogFormer`

| Dataset | Backbone & Chế độ | Baseline Val / Test F1 | **LogRAG-TG Val / Test F1** | **ΔTest F1** | Test P / R | Giảm KB | Empty % | CtxRel@5 | Mann-Whitney U / $A_{12}$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **BGL** | **`Mistral-7B 4-bit`** (PPMI, \$0) | 0.9034 / 0.8260 | 0.8286 / **0.9205 ± 0.0000** | **+0.0944** | **0.9164 / 0.9246** | **85.3%** | **6.8%** | **0.8986** | $p=0.0040, A_{12}=1.00$ (*large*) ✅ |
| **HDFS** | **`Mistral-7B 4-bit`** (PPMI, \$0) | 0.3351 / 0.3294 | 0.3877 / **0.3635 ± 0.0000** | **+0.0341** | **1.0000 / 0.2221** | **48.5%** | **0.0%** | **1.0000** | $p=0.0040, A_{12}=1.00$ (*large*) ✅ |
| **HDFS** | **`GPT-4.1` (full)** (Hybrid Soft) | 0.3877 / 0.3635 | 0.3877 / **0.3635 ± 0.0000** | +0.0000 *(giữ trần)* | **1.0000 / 0.2221** | **45.4%** | **0.0%** | **0.9772** | $p=1.0000$ (đạt đúng trần `374/1,684`, `0` FP) |
| **BGL** | **`GPT-4.1` (full)** (Hybrid Soft) | 0.8688 / 0.3609 | 0.7944 / **0.3524 ± 0.0000** | -0.0086 | 0.2154 / 0.9668 | **84.7%** | **6.8%** | **0.8747** | Phục hồi **+0.1137** Test / **+0.2214** Val vs Hard PPMI |
| *Đối chiếu* | *`GPT-4.1-mini` (HDFS / BGL)* | *HDFS 0.3020 · BGL Val 0.7432* | *HDFS **0.5602** · BGL Val **0.8272*** | *HDFS **+0.2583*** | *HDFS 0.8254 / 0.4240* | *45.4% / 84.7%* | *0.0% / 6.8%* | *0.977 / 0.875* | *Lưu trữ tại `runs/archive_gpt41_mini/`* |

### Ba đột phá chính của `LogRAG-TG`:
1. **Trên BGL, `LogRAG-TG (Mistral-7B 4-bit, $0 API, 2.26 GB VRAM)` đạt `F1 = 0.9205 ± 0.0000`:**
   - Tăng **`+0.0944` F1** so với Baseline `LogRAG-Mistral` (`0.8260`, $p=0.0040, A_{12}=1.00$).
   - **Vượt luôn `LogFormer scratch` có giám sát (`0.8825`, `+0.0380` F1, $p=0.0075, A_{12}=1.00$)** và **`LogFormer adapter` (`0.8270`, `+0.0934` F1, $p=0.0075, A_{12}=1.00$)** dù **không dùng bất kỳ nhãn bất thường nào**!
   - **Vượt cả mức điểm BGL cao nhất công bố trong bài báo LogRAG gốc ISSRE'24 (`0.898` ở `w=200`, `0.888` ở `0.5h`)** ngay trên tập chia thời gian khắc nghiệt `70/15/15`!
   - *Cơ chế giải thích trực tiếp:* Nhánh `unseen_ctx_ppmi` truy xuất được `iar <*> dear <*>` từ ngữ cảnh cửa sổ bình thường cho template FP số 1 (`Kernel detected <*> integer alignment exceptions...`, `22,173` dòng — vốn bị Baseline trả về `None`), đẩy Precision từ `0.7403 → 0.9164` trong khi chỉ giảm nhẹ Recall `0.9343 → 0.9246` và giảm peak VRAM từ `2,426 MB → 2,258 MB`.
2. **Trên HDFS, `LogRAG-TG` đưa `Mistral` chạm trần tuyệt đối và giữ ổn định trần trên `GPT-4.1`:**
   - **Mistral-7B 4-bit:** `0.3294 → 0.3635` (**`+0.0341`**, $p=0.0040, A_{12}=1.00$, chạm đúng trần lý thuyết `P=1.0000, R=0.2221`, `0` FP).
   - **GPT-4.1 (full):** Giữ vững trần tuyệt đối **`0.3635 ± 0.0000`** (`P=1.0000`, `0` FP trên 55,823 normal blocks) đồng thời giảm `45.4%` không gian tìm kiếm KB. *(Ở cấu hình lưu trữ `gpt-4.1-mini`, `LogRAG-TG` còn tăng vọt `0.3020 → 0.5602`, `+0.2583` và xóa sạch phương sai.)*
3. **Hiệu quả truy xuất D10:** Giảm không gian tìm kiếm KB đạt **84.7%–85.3%** trên BGL (vượt xa tiêu chí `> 50%`), giảm tỷ lệ retrieval rỗng từ **20.1% → 6.8%** (giảm 66% số ca rỗng), đạt `Contextual Relevance@5 = 0.875–0.899` trên BGL và `0.977–1.000` trên HDFS.

---

## 4. Nghiên cứu Ablation ND4: Hard PPMI vs. Hybrid Soft PPMI vs. CondProb (`BGL`, `seed=42`, `gpt-4.1-2025-04-14`)

| Biến thể Ablation | Cơ chế lọc ứng viên | Trọng số PPMI $\lambda$ | BGL Val F1 | BGL Test F1 | Giảm KB | Empty % | CtxRel@5 | DiagP@5 (TG/Flat) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| *Baseline LogRAG* | Flat cosine (`> 0.80`) | — | 0.8688 | 0.3609 | 0.0% | 20.1% | — | — / 0.918 |
| `gpt_hard_ppmi` (v1) | Hard PPMI only (`hybrid=None`) | 0.25 | 0.5730 | 0.2387 | 85.5% | 6.6% | 0.9009 | 0.909 / 0.919 |
| `gpt_ppmi_lam0_hybrid` | Hybrid Soft PPMI (`≥ 0.85`) | 0.00 | 0.7678 | 0.3481 | 85.0% | 9.0% | 0.8529 | 0.909 / 0.919 |
| `gpt_condprob_hybrid` | Hybrid Soft CondProb (`≥ 0.85`) | 0.25 | 0.7678 | 0.3517 | 85.6% | 6.6% | 0.8793 | 0.889 / 0.919 |
| **`gpt` (`Hybrid Soft PPMI` v2)** | **Hybrid Soft PPMI (`≥ 0.85`)** | **0.25** | **0.7944** | **0.3524** | **84.7%** | **6.8%** | **0.8747** | **0.908 / 0.918** |

**Bài học kiến trúc từ Ablation ND4:**
1. **Tại sao Hard PPMI (`v1`) giảm điểm trên GPT (`Val 0.8688 → 0.5730`, `Test 0.3609 → 0.2387`)?** Lọc cứng chỉ giữ các template đồng xuất hiện cùng cửa sổ 20s đã vô tình loại bỏ `33` bản sao Drain gần giống về ngữ nghĩa (`cosine = 0.89–0.98` như `total of <*> ddr error(s)...`, `torus receiver...`, `L3 error(s)...`). Khi `PROMPT5` bước 2 hỏi *"có giống cấu trúc/ngữ nghĩa không"*, các model OpenAI tuân thủ chặt chữ nghĩa đã phán nhầm toàn bộ 33 template này là bất thường.
2. **Hiệu quả nhất quán của Hybrid Soft PPMI (`v2`):** Bảo toàn các bản sao ngữ nghĩa `cosine ≥ 0.85` trong tập hợp nhất `S_ppmi ∪ S_sem(≥0.85)` giúp **`Val F1` phục hồi `+0.2214`** (`0.5730 → 0.7944`) và **`Test F1` phục hồi `+0.1137`** (`0.2387 → 0.3524`) trên `gpt-4.1` — lặp lại chính xác thứ tự xếp hạng trên `gpt-4.1-mini` (`Val 0.5373 → 0.8272`, `Test 0.2304 → 0.3250`)!
3. **Độ nhạy theo 4 LLM Backbones ([`table_llm_scale_sensitivity.md`](../thesis/tables/table_llm_scale_sensitivity.md)):** Thử nghiệm đầy đủ trên **3 tầng OpenAI** (`gpt-4o-mini` `\$0.15/\$0.60`, `gpt-4.1-mini` `\$0.40/\$1.60`, và bản flagship **`gpt-4.1`** `\$2.00/\$8.00`) xác nhận: nâng quy mô giúp cải thiện rõ `BGL Val` (`0.743 → 0.869`) và xóa phương sai trên HDFS (`0.3635 ± 0.0000`), nhưng **không xóa được thiên lệch quá bảo thủ dưới retrieval rỗng** (`93.4%–100%` báo bất thường trên 76 template rỗng ở `BGL test`). Trong khi đó, **Mistral-7B 4-bit cục bộ + `LogRAG-TG`** đạt **`F1 = 0.9205 ± 0.0000`** (`P=0.9164 / R=0.9246`, `\$0` API), vượt flagship `gpt-4.1` tới **`+0.5596` F1**!

---

## 5. Kết luận Gate Tháng 4 (ND4)

- ✅ Toàn bộ 20 runs chính thức `LogRAG-TG` (`gpt-4.1` + `Mistral-7B 4-bit`) + 3 runs ablation BGL + 2 bộ đối chứng lưu trữ (`gpt-4.1-mini`, `gpt-4o-mini`) đã hoàn tất, 0 thiếu file, 0 rò rỉ D7.
- ✅ Đạt vượt mức mọi tiêu chí chấp nhận ND4 với **`LogRAG-TG (Mistral-7B 4-bit)`**: giảm không gian tìm kiếm **85.3%** (> 50%), giảm retrieval rỗng **66%** (`20.1% → 6.8%`), cải thiện **`+0.0944` F1 trên BGL** (`0.9205`, vượt cả `LogFormer scratch` lẫn bài báo gốc) và **`+0.0341` F1 trên HDFS** (`0.3635`, $p = 0.0040, A_{12} = 1.00$).
- Sẵn sàng chuyển sang **Chặng 3 (RQ4 Error Analysis & Chấm rubric khả năng giải thích)**.
