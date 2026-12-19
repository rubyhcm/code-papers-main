# BỘ MÃ PHÂN LOẠI LỖI & RUBRIC ĐÁNH GIÁ KHẢ NĂNG GIẢI THÍCH (RQ4 CODEBOOK)

> **Áp dụng cho:** Câu hỏi nghiên cứu **RQ4** (*Phân tích lỗi FP/FN có cấu trúc & Đánh giá khả năng giải thích của các mô hình phát hiện bất thường log*) — phục vụ trực tiếp Chương 3, Chương 4 và Chương 5 luận văn Thạc sĩ.  
> **Chuẩn phương pháp:** ACM SIGSOFT Empirical Standards (Qualitative & Mixed-Methods Evaluation) — kiểm soát độ tin cậy bằng **Cohen's $\kappa$** ($\kappa \ge 0.75$ cho mức đồng thuận tốt).  
> **Ngày ban hành:** 2026-12-19

---

## Phần A: Bộ mã phân loại lỗi FP/FN (Error Taxonomy Codebook — 6 mã loại trừ chính)

Mỗi mẫu lỗi (False Positive hoặc False Negative) được gán **1 mã nguyên nhân chính (`primary_error_code`)** và tùy chọn 1 mã phụ nếu đồng thời thỏa nhiều yếu tố:

| Mã lỗi | Tên nhóm lỗi | Định nghĩa vận hành (Operational Definition) | Dấu hiệu nhận diện khách quan | Phương pháp hay gặp |
|---|---|---|---|---|
| **`E1`** | **Unseen / Rare Template Drift** | Đơn vị test chứa ≥ 1 `EventTemplate` **chưa từng xuất hiện trong `train`** (hoặc xuất hiện < 0.1% tần suất) khiến bộ phân loại dựa trên tập template cố định không nhận diện được. | `has_unseen_tpl == True` trong `test_seqs`; trên BGL test chiếm 83.5% cửa sổ bất thường. | LightAD Drain (`dt`/`knn`/`slfn`), LogRAG Stage-1 DeepSVDD |
| **`E2`** | **Sequence / Count Anomaly Missed** | Đơn vị bất thường (`y_true = 1`) nhưng **100% template bên trong đều là template bình thường** đã xuất hiện trong `train`; bất thường chỉ nằm ở **thứ tự thực thi, thiếu bước hoặc lặp bất thường**. | `y_true == 1` và mọi `tid ∈ seq` đều thuộc tập template bình thường (`normal_only_anomaly == True`). Chiếm 77.8% block bất thường HDFS. | LogRAG & LogRAG-TG (đơn-template không dùng chuỗi) |
| **`E3`** | **Window Truncation / Short Context** | Chuỗi sự kiện dài vượt quá cửa sổ cố định (`len(seq) > 20` bị cắt đuôi ở LogFormer `fc1(768*20→2)`), hoặc chuỗi quá ngắn (`len(seq) ≤ 2`) thiếu ngữ cảnh để phân biệt. | `seq_len > 20` (FN ở LogFormer trên HDFS/BGL) hoặc `seq_len <= 2`. | LogFormer (`scratch` & `adapter`) |
| **`E4`** | **Parsing / Lexical Ambiguity** | Drain parser gộp nhầm tham số quan trọng vào `<*>` (hoặc tách 1 sự kiện thành nhiều biến thể Drain khác nhau); hoặc 2 thông điệp bình thường/bất thường có tập từ gần giống nhau làm `semantics_match` nhầm lẫn. | Cùng 1 `EventTemplate` xuất hiện ở cả dòng bình thường lẫn bất thường, hoặc nhiều biến thể Drain cùng ngữ nghĩa (`error(s)` vs `errors(s)`). | LightAD (`semantics_match` & Drain), LogFormer |
| **`E5`** | **Empty / Noisy RAG Retrieval** | *(Riêng LogRAG / LogRAG-TG)* Truy xuất KB trả về rỗng (`retrieved = []`) do độ phủ KB thấp (`13.46%` trên BGL), hoặc trả về các template nhiễu không cùng ngữ cảnh khiến LLM thiếu/lệch bằng chứng. | `n_retrieved == 0` hoặc `max_cosine < 0.80` trong `retrieval_log.jsonl`. | LogRAG baseline (20.1% empty trên BGL); giảm còn 6.8% ở LogRAG-TG |
| **`E6`** | **LLM Over-Conservatism / Hyper-Literalism / Hallucination** | *(Riêng LogRAG / LogRAG-TG)* Ngay cả khi đã có ngữ cảnh đủ rõ (hoặc log lành tính rõ ràng như `errno=0`, `0 critical input interrupts`, `detected and corrected`), LLM vẫn phán nhầm do thiên lệch bảo thủ (*"safer to flag as anomaly"*), soi quá cứng nhắc từng chữ (`errors(s)` vs `error(s)`), hoặc suy diễn sai thực tế (*hallucination*). | Đọc trực tiếp trường `reason` trong `retrieval_log.jsonl`: (a) viện dẫn thiếu bằng chứng để báo bất thường log lành tính; (b) bám vào khác biệt nhỏ vô nghĩa; hoặc (c) bịa mã lỗi không có trong template. | Họ OpenAI (`gpt-4o-mini`, `gpt-4.1-mini`, `gpt-4.1`) dưới `PROMPT5`; một số ca biên ở `Mistral-7B` |

---

## Phần B: Rubric chấm điểm khả năng giải thích (Thang 1–5 — 3 tiêu chí + Cờ Ảo giác)

Áp dụng chấm điểm trên bộ **60 mẫu phân tầng** (`analysis/rq4_explainability_rubric.csv`) rút cố định (`random_state = 42`) từ kết quả chính thức `seed=42` của **LogRAG** và **LogRAG-TG** (cả **Mistral-7B 4-bit** và **GPT-4.1-2025-04-14**, trên **BGL** và **HDFS**), cùng bộ đối chiếu 20 mẫu đồng nhất giữa 3 họ phương pháp (`analysis/rq4_cross_method_20samples.csv`).

### 1. Tiêu chí 1 — **Actionability (Tính hành động cho kỹ sư SRE, 1–5)**
*Câu hỏi cốt lõi:* Kỹ sư vận hành (SRE) đọc lời giải thích này có biết ngay nên kiểm tra thành phần nào / hành động xử lý gì hay bỏ qua cảnh báo được không?
- **1 (Không dùng được):** Không đưa ra thông tin cụ thể nào ngoài lặp lại nhãn *"normal/anomaly"*.
- **2 (Rất mơ hồ):** Chỉ nêu nhận xét chung chung (*"technical log"*, *"unusual terms"*) không chỉ rõ thành phần hay tín hiệu cần kiểm tra.
- **3 (Trung bình):** Chỉ ra được từ khóa/trường liên quan trong log nhưng chưa đủ rõ để quyết định bước chẩn đoán tiếp theo.
- **4 (Hữu ích):** Nêu rõ thành phần hệ thống/mã lỗi hoặc giải thích mạch lạc cơ chế sự kiện giúp SRE định hướng kiểm tra nhanh.
- **5 (Xuất sắc):** Chỉ rõ chính xác thành phần lỗi, ngữ nghĩa trạng thái (`errno`, phần cứng, dịch vụ) và lý do thực tế giúp SRE hành động hoặc đóng cảnh báo ngay lập tức.

### 2. Tiêu chí 2 — **Clarity (Tính rõ ràng & dễ hiểu, 1–5)**
*Câu hỏi cốt lõi:* Một kỹ sư phần mềm không chuyên sâu về ML/NLP đọc lời giải thích có hiểu ngay logic phán đoán hay không?
- **1 (Khó hiểu / Lỗi định dạng):** Câu chữ rời rạc, lặp vô nghĩa, cắt cụt hoặc sai cấu trúc JSON.
- **2 (Mơ hồ / Lủng củng):** Lập luận vòng vo, khó nắm được lý do cốt lõi dẫn đến kết luận.
- **3 (Chấp nhận được):** Đọc hiểu được ý chính nhưng còn dài dòng hoặc lặp lại nguyên văn prompt.
- **4 (Rõ ràng):** Ngắn gọn, cấu trúc mạch lạc, nêu rõ sự đối chiếu giữa template đầu vào và ngữ cảnh KB.
- **5 (Rất rõ ràng & súc tích):** Văn phong chuyên nghiệp, logic chặt chẽ từ đối chiếu ngữ cảnh đến kết luận cuối cùng.

### 3. Tiêu chí 3 — **Faithfulness / Correctness (Độ trung thực & chính xác kỹ thuật, 1–5)**
*Câu hỏi cốt lõi:* Lập luận giải thích có **khớp với nội dung thực sự của template đầu vào, các mẫu KB truy xuất được và bản chất kỹ thuật của hệ thống** (không ảo giác, không xuyên tạc) hay không?
- **1 (Ảo giác nghiêm trọng / Sai sự thật):** Bịa đặt lỗi/từ khóa không có trong log, hoặc tuyên bố *"identical to known normal templates"* khi thực tế hoàn toàn khác / KB rỗng.
- **2 (Sai lệch kỹ thuật rõ rệt):** Hiểu sai nghĩa kỹ thuật cơ bản (ví dụ gọi `errno=0` hoặc `detected and corrected` là lỗi nghiêm trọng do hiểu nhầm từ khóa) hoặc suy diễn thái quá không có cơ sở.
- **3 (Đúng một phần):** Trích đúng từ khóa trong log nhưng lập luận đối chiếu KB còn khiên cưỡng (ví dụ soi lỗi chính tả `errors(s)` vs `error(s)` để kết luận bất thường).
- **4 (Đúng phần lớn):** Trích dẫn chính xác template & KB, lập luận hợp lý về mặt kỹ thuật, chỉ thiếu một sắc thái nhỏ.
- **5 (Chính xác & trung thực hoàn toàn):** Mọi trích dẫn khớp 100% dữ liệu đầu vào & KB, phân tích đúng bản chất kỹ thuật hệ thống HDFS/BGL và nhất quán hoàn toàn với nhãn thực tế.

### 4. Cờ kiểm toán bổ sung
- **`hallucination_flag` (`0` = Không, `1` = Có):** Đánh dấu `1` nếu lời giải thích (a) bịa thông tin/từ khóa không tồn tại trong query/KB, (b) khẳng định sai trạng thái khớp KB (*"matches one of the known normal templates"* khi `retrieved_templates` khác hẳn hoặc rỗng), hoặc (c) mâu thuẫn nội tại giữa `reason` và `llm_pred`.

---

## Phần C: Quy trình đảm bảo độ tin cậy (Reliability Protocol — Cohen's $\kappa$)

1. **Chấm vòng 1 (`rater1_*`):** Người đánh giá đọc kỹ `query_template`, `retrieved_templates`, `llm_pred`, `ground_truth`, và `llm_reason` rồi điền đủ 5 cột (`rater1_actionability`, `rater1_clarity`, `rater1_faithfulness`, `rater1_hallucination`, `rater1_error_code`) cho toàn bộ **60 mẫu**.
2. **Kiểm tra độ tin cậy (`rater2_*`):**
   - **Lựa chọn 1 (Inter-rater — khuyến nghị nếu có 2 người chấm):** Người chấm thứ 2 chấm độc lập ít nhất **20 mẫu (33.3%)** hoặc cả 60 mẫu (che cột `rater1_*`).
   - **Lựa chọn 2 (Intra-rater — đúng Task 5.9 trong `ke_hoach_agent_executable.md`):** Chính người chấm che cột `rater1_*` và chấm lại độc lập **12–20 mẫu (20%–33%)** sau 5–7 ngày vào các cột `rater2_*`.
3. **Tính toán tự động:** Chạy lệnh `./venv/bin/python analysis/compute_kappa.py` để tính **Quadratic Weighted Cohen's $\kappa$** (cho thang thứ bậc 1–5) và **Unweighted Cohen's $\kappa$** (cho nhãn phân loại `hallucination_flag`, `error_code`), kiểm tra ngưỡng chấp nhận **$\kappa \ge 0.75$**, và xuất tự động bảng Markdown/CSV (`thesis/tables/table_rq4_explainability.{md,csv}`) để điền vào ô `[TBD]` cuối cùng của Chương 4 & Chương 5.
