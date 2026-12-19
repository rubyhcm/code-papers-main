# CHƯƠNG 6: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

> **Bản thảo hoàn chỉnh v1.0** — 2026-12-19 (đồng bộ 100% với Chương 1–5, 105 runs chính thức 5 seeds + 3 ablations + 4 LLM backbones, **0 `[TBD]`**)

---

## 6.1. TÓM TẮT NGHIÊN CỨU

Luận văn đã thực hiện một **nghiên cứu thực nghiệm hệ thống, có kiểm soát và không rò rỉ dữ liệu** nhằm đánh giá toàn diện ba thế hệ công nghệ phát hiện bất thường trên dữ liệu log — từ **Học máy cổ điển (LightAD, ICSE 2024)**, **Transformer học chuyển giao (LogFormer, AAAI 2024)** đến **Bán giám sát tăng cường truy xuất với Mô hình Ngôn ngữ Lớn (LogRAG, ISSRE 2024)** — đồng thời đề xuất và kiểm chứng cải tiến **LogRAG-TG (Template-Guided Retrieval — ND4)**.

Toàn bộ thí nghiệm được triển khai theo chuẩn **ACM SIGSOFT Empirical Standards** trên hai tập dữ liệu chuẩn cộng đồng **HDFS_v1** (`575,061` blocks, `80/10/10` phân tầng theo `BlockId`, `29` templates) và **BGL** (`4,713,479` dòng / `86,410` cửa sổ trượt `20s/10s`, `70/15/15` theo trục thời gian, `1,820` EventId với `83.5%` *unseen template drift*), chạy lặp trên **5 hạt giống cố định** `[42, 123, 456, 789, 2024]` với tổng cộng **105 runs chính thức + 3 runs ablation ND4** (216 thư mục `val + test` chuẩn hóa) cùng **2 bộ đối chiếu quy mô LLM lưu trữ** (`gpt-4.1-mini` & `gpt-4o-mini`), kiểm định bằng **Mann-Whitney U + Holm-Bonferroni + Vargha-Delaney $A_{12}$**, và xác minh tự động `0` rò rỉ dữ liệu (`D7`).

---

## 6.2. TỔNG KẾT CÂU TRẢ LỜI CHO CÁC CÂU HỎI NGHIÊN CỨU (RQ1–RQ4) VÀ ND4

### 6.2.1. Trả lời RQ1 — So sánh hiệu năng phân loại

1. **Khi có đầy đủ nhãn bất thường (Supervised), Học máy cổ điển (`LightAD`) với biểu diễn phù hợp vẫn dẫn đầu tuyệt đối:**
   - Trên **HDFS_v1** (tập mẫu ổn định): `LightAD (dt)` đạt **$F_1 = 0.9996 \pm 0.0001$** (PR-AUC `0.9999`), vượt `LogFormer (adapter/scratch)` (`0.8984 / 0.9033`, $p=0.0097, A_{12}=1.00$) và `LogRAG` (`0.3294–0.3635`).
   - Trên **BGL** (*template drift* mạnh `83.5%`): `LightAD (semantics_match)` không dùng Drain đạt **$F_1 = 0.9665 \pm 0.0000$** (PR-AUC `0.9862`) ngay cả khi đã bóc sạch header `FATAL`/`INFO`, vượt `LightAD (Drain dt)` (`0.5075`) tới **`+0.4590` $F_1$** ($p=0.0073, A_{12}=1.00$). Trong nhóm bắt buộc dùng đầu vào Drain, `LogFormer (scratch)` đạt **`0.8825 ± 0.0109`** (`+0.3750` so với Drain `dt`) nhờ biểu diễn ngữ nghĩa Sentence-BERT; ngược lại `LogFormer (adapter)` chuyển từ miền nguồn nhỏ `HDFS → BGL` gặp **chuyển giao âm (*negative transfer*) `-0.0555` $F_1$** (`0.8270`, $p=0.0079$).
2. **Khi không có nhãn bất thường (Semi-Supervised), `LogRAG-TG (Mistral-7B 4-bit)` đạt hiệu năng vượt cả Transformer có giám sát trên BGL:**
   - Baseline `LogRAG (Mistral-7B 4-bit)` đạt **`0.8260 ± 0.0000`** — tương đương thống kê với `LogFormer (adapter)` có giám sát (`0.8270`, $p=0.6558$).
   - Khi áp dụng cải tiến đề xuất **`LogRAG-TG (Mistral-7B 4-bit)`**, hiệu năng BGL nhảy vọt lên **`0.9205 ± 0.0000`** (`P=0.9164, R=0.9246`) — **vượt cả `LogFormer (scratch)` có giám sát (`0.8825`, `+0.0380` $F_1$, $p=0.0075, A_{12}=1.00$)** và vượt mọi mốc BGL trong bài báo gốc `LogRAG.pdf` (`0.898` / `0.888`) với **0 nhãn bất thường**.
   - Trên HDFS, do `77.8%` (`1,310/1,684`) block bất thường chỉ gồm các template bình thường (bất thường chuỗi/tần suất), mọi bộ hậu kiểm đơn-template không FP đều bị chặn ở trần lý thuyết **`R = 0.2221` ($F_1 = 0.3635, P = 1.0000$)** — và cả `LogRAG-TG (Mistral)` lẫn `LogRAG/LogRAG-TG (GPT-4.1)` đều chạm chính xác trần này.

### 6.2.2. Trả lời RQ2 & RQ3 — Hiệu năng tính toán, Chi phí thực tế và Độ nhạy 4 LLM Backbone

- **Hiệu quả phần cứng & độ trễ:** `LightAD` nhanh nhất tuyệt đối (`0.03–0.30 ms/đơn vị`, `~100,000 u/s`, CPU-only `1.0–1.3 GB RAM`, `\$0`); `LogFormer` chạy gọn trên 1× T4 (`1.41–1.51 GB VRAM`, `1.95–2.82 ms`, `adapter` giảm 17.6% thời gian train HDFS với chỉ `2.87%` tham số); `LogRAG/LogRAG-TG (Mistral 4-bit)` chỉ cần **`2.26–2.65 GB VRAM`** và **`\$0` chi phí API**.
- **Chi phí API thực tế & Độ nhạy 4 LLM Backbone:** Nhờ hậu kiểm theo từng `EventTemplate` duy nhất kèm disk cache, tổng chi phí API cho 20 runs `val+test` (HDFS + BGL) cực thấp: **`\$0.0550`** (`gpt-4o-mini`), **`\$0.1495`** (`gpt-4.1-mini`), và **`\$0.7671`** baseline / **`\$0.8829`** `LogRAG-TG` cho flagship **`gpt-4.1-2025-04-14`**.
- **Phát hiện bất ngờ về quy mô LLM thương mại:** Nâng quy mô từ `mini` lên flagship `gpt-4.1` (đắt gấp 5×–13×) nâng rõ `BGL Val F1` từ `0.7432 → 0.8688` (khớp sát `0.888` của bài báo gốc) và xóa phương sai trên HDFS (`0.3635 ± 0.0000`), nhưng **không xóa được cú sụp trên `BGL Test` (`0.3609`)** do thiên lệch quá bảo thủ (*over-conservatism*) khi gặp retrieval rỗng và cứng nhắc từng chữ (*hyper-literalism*) dưới `PROMPT5` vẫn tồn tại xuyên cả 3 tầng OpenAI. Ngược lại, **`LogRAG-TG (Mistral-7B 4-bit)` thống trị hoàn toàn biên Pareto bán giám sát** (`0.9205`, `2.26 GB VRAM`, `\$0 API`, vượt flagship `gpt-4.1` tới `+0.5596` $F_1$).

### 6.2.3. Trả lời ND4 — Hiệu quả cải tiến đề xuất `LogRAG-TG`

Thiết kế **Template-Guided Retrieval** kết hợp **ma trận đồng xuất hiện PPMI không giám sát**, **contextual fallback cho unseen templates** (D9) và **Hybrid Soft PPMI (`cosine ≥ 0.85`)** đã chứng minh hiệu quả định lượng rõ rệt:
- Thu hẹp **84.7%–85.3%** không gian tìm kiếm KB trên BGL (vượt xa mục tiêu `> 50%`), giảm **66%** tỷ lệ retrieval rỗng (`20.1% → 6.8%`), và đạt `Contextual Relevance@5 = 0.875–0.899` trên BGL (`0.977–1.000` trên HDFS).
- Nâng $F_1$ của `Mistral-7B 4-bit` thêm **`+0.0944`** trên BGL (`0.8260 → 0.9205`, $p=0.0040, A_{12}=1.00$) và **`+0.0341`** trên HDFS (`0.3294 → 0.3635`, $p=0.0040, A_{12}=1.00$).
- Nghiên cứu ablation trên cả `gpt-4.1` và `gpt-4.1-mini` chứng minh **Hybrid Soft PPMI ($\lambda = 0.25$)** bảo toàn bản sao ngữ nghĩa bị `Hard PPMI` cắt nhầm, phục hồi **`+0.2214` Val $F_1$ / `+0.1137` Test $F_1$** trên `gpt-4.1` (`+0.2899` Val / `+0.0946` Test trên `gpt-4.1-mini`) và vượt toàn bộ các biến thể `CondProb` và `λ=0`.

### 6.2.4. Trả lời RQ4 — Phân tích lỗi có cấu trúc và Khả năng giải thích khách quan

- **Phân rã lỗi FP/FN (`analysis/rq4_error_report.md`):** Cô lập định lượng 3 cơ chế lỗi chủ đạo: **`99.6%`** FN của `LogFormer` trên HDFS do cắt cụt cửa sổ `window_size = 20` (`E3`); **`96.8%`** FN của `LightAD Drain dt` trên BGL do *unseen template drift* (`E1`); và **`100.0%`** FN của `LogRAG-TG` trên HDFS do bất thường thuần chuỗi (`E2`).
- **Đánh giá giải thích tự động & khách quan trên `2,342` lời giải thích (`analysis/rq4_explainability_auto_report.md`):** Ghi nhận **`0.0%`** mâu thuẫn KB rỗng và **`0.0%`** mâu thuẫn cực tính nhãn–lý do trên toàn bộ 8 cấu hình chính; `LogRAG-TG` **nâng nhất quán `Query-Evidence Grounding`** trên mọi cấu hình (`Mistral` BGL `0.695 → 0.752`, HDFS `0.409 → 0.529`, `gpt-4.1` BGL `0.956 → 0.970`), cắt giảm gần 3 lần tỷ lệ *conservative hedging* trên BGL `gpt-4.1` (`17.9% → 6.3%`) và về `0.0%` trên HDFS, đồng thời đạt độ nhạy phản thực cao (**`83.6%–98.4%`** lời giải thích cập nhật theo ngữ cảnh KB mới).

---

## 6.3. ĐÓNG GÓP CHÍNH CỦA LUẬN VĂN

1. **Khung đối chuẩn thống nhất, không rò rỉ dữ liệu cho 3 thế hệ LogAD:** Tái lập trung thực và sửa các lỗi phương pháp trong mã nguồn gốc (chọn checkpoint trên `test`, trộn embedding thương mại, vòng lặp `eval()` chậm) kèm nhật ký sai lệch minh bạch (`experiments/deviations_log.md`) và 3 báo cáo đối chiếu chi tiết từng bài báo gốc (`experiments/{lightad,logformer,lograg}_paper_comparison.md`).
2. **Đề xuất kỹ thuật `LogRAG-TG` (`lograg_tg/`):** Phương pháp truy xuất tăng cường đồ thị đồng xuất hiện PPMI không giám sát + *contextual fallback* + *Hybrid Soft PPMI* giúp LLM mở 7B 4-bit cục bộ (`\$0 API`, `2.26 GB VRAM`) đạt **`0.9205` $F_1$ trên BGL**, phá vỡ giới hạn của LogRAG gốc dưới *temporal drift* cực đoan.
3. **Bằng chứng thực nghiệm về *Prompt–Model Drift* xuyên quy mô LLM và rủi ro phụ thuộc API đóng:** Tài liệu hóa chính xác việc OpenAI ngừng phục vụ `gpt-3.5-turbo-0125` (23/10/2026) và chứng minh qua 3 tầng OpenAI (`gpt-4o-mini`, `gpt-4.1-mini`, `gpt-4.1`) rằng mở rộng quy mô mô hình không tự động khắc phục thiên lệch bảo thủ dưới `PROMPT5` khi độ phủ KB thấp — củng cố giá trị thực tiễn của LLM mã nguồn mở lượng tử hóa chạy cục bộ.
4. **Hệ thống đánh giá lỗi và giải thích tự động khách quan + Cẩm nang ra quyết định cho SRE:** Bộ công cụ mã nguồn mở tái lập trọn vẹn (`runners/`, `lograg_tg/`, `common/`, `analysis/`, `notebooks/kaggle/`) cùng cây quyết định chọn mô hình theo ràng buộc nhãn, độ trễ, phần cứng và yêu cầu giải thích (Chương 5).

---

## 6.4. HẠN CHẾ CỦA NGHIÊN CỨU

1. **Phạm vi tập dữ liệu:** Thí nghiệm tập trung vào 2 bộ dữ liệu kinh điển HDFS_v1 và BGL (thu thập giai đoạn 2005–2009); chưa đánh giá trên các hệ thống microservice đa luồng hiện đại như GAIA hay OpenStack.
2. **Giới hạn của mã nguồn công khai `LogFormer`:** Kho mã nguồn `HC-Guo/LogFormer` không phát hành mô-đun *Log-Attention* ($\phi_p$), do đó kết quả LogFormer trong luận văn phản ánh kiến trúc Self-Attention chuẩn (khớp sát Table 5 bài báo gốc).
3. **Đánh giá ngoại tuyến & LLM cố định prompt:** Các thí nghiệm thực hiện ngoại tuyến trên tập chia tĩnh (chưa mô phỏng cơ chế *online retraining* theo luồng liên tục), và cố tình giữ nguyên văn `PROMPT5` để cô lập công bằng hiệu ứng truy xuất của `LogRAG-TG` (chưa tối ưu lại prompt riêng cho họ GPT-4.1).
4. **Đánh giá giải thích tự động chưa thay thế khảo sát hiện trường với kỹ sư SRE:** Bộ chỉ số tự động trên `2,342` lời giải thích đảm bảo tính khách quan tuyệt đối và tránh thiên vị tác giả, nhưng chưa đo trực tiếp thời gian khắc phục sự cố (MTTR) trong vận hành thật.

---

## 6.5. HƯỚNG PHÁT TRIỂN TƯƠNG LAI

1. **Kiến trúc lai hai tầng *Sequence-Aware Stage-1 + LogRAG-TG*:** Thay DeepSVDD đơn dòng bằng bộ phát hiện chuỗi bán giám sát (như LogBERT hoặc chuỗi biến đổi đếm tần suất) ở Giai đoạn 1 nhằm phá vỡ trần Recall `22.21%` trên các tập bất thường chuỗi kiểu HDFS trong khi vẫn giữ khả năng lọc FP và giải thích của `LogRAG-TG`.
2. **Thích ứng trực tuyến (*Online / Streaming LogRAG-TG*):** Cập nhật tăng dần ma trận đồng xuất hiện PPMI và Knowledge Base theo cửa sổ trượt thời gian thực khi kỹ sư xác nhận cảnh báo (Human-in-the-Loop), ngăn độ phủ KB sụt giảm dưới *long-term concept drift*.
3. **Hiệu chuẩn Prompt & Suy luận thích ứng (*Calibrated Prompting / Multi-LLM*):** Thiết kế prompt hiệu chuẩn độ tin cậy (cho phép trả về mức độ không chắc chắn thay vì mặc định báo bất thường khi `context = None`) và mở rộng đối chuẩn sang các họ LLM mở thế hệ mới (Qwen2.5/3, Llama-3.x, DeepSeek) cũng như các mô hình suy luận có kiểm soát `reasoning_effort`.
4. **Mở rộng sang log đa phương thức và microservice hiện đại:** Kết hợp `LogRAG-TG` với đồ thị thực thể dịch vụ (như LogEntity-Graph, TSE 2025), số liệu hiệu năng (*metrics*) và dấu vết phân tán (*traces*) trên các tập dữ liệu đám mây mới (GAIA, Thunderbird, Spirit).
5. **Thử nghiệm mù với kỹ sư SRE độc lập:** Sử dụng trực tiếp bộ 60 mẫu phân tầng (`analysis/rq4_explainability_rubric.csv`) và công cụ tính Cohen's $\kappa$ (`analysis/compute_kappa.py`) đã xây dựng sẵn trong luận văn để thực hiện đánh giá mù đa chuyên gia trong môi trường vận hành thực tế.

---

**[END OF CHAPTER 6 DRAFT v1.0 — 100% COMPLETE, 0 TBD]**
